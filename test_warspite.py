import json
import subprocess
import unittest
from pathlib import Path
from verification.driver import compile_source, compiler_path, Invalid


class Tests(unittest.TestCase):
    def test_interface(self):
        """REQ-WS-001-017"""
        def invoke(*args, data=b''):
            return subprocess.run([compiler_path(), *args], input=data, capture_output=True, timeout=10)

        for result, status in [(invoke(), 2), (invoke('a', 'b'), 2),
                               (invoke('examples/cart.ws/missing'), 1),
                               (invoke('-', data=b'fn'), 1)]:
            self.assertEqual(result.returncode, status)
            self.assertTrue(result.stderr)
            self.assertFalse(result.stdout)
            if status == 2:
                self.assertIn(b'file.ws | -', result.stderr)
        path = Path('examples/cart.ws')
        result = invoke(path)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'export { $$shipping as shipping };', result.stdout)
        self.assertEqual(result.stdout, invoke('-', data=path.read_bytes()).stdout)

    def test_grammar(self):
        """REQ-WS-001-054"""
        for source in ['', 'fn a() -> int { return 1 }', 'fn a(,) -> int { return 1; }']:
            with self.assertRaises(Invalid):
                compile_source(source)

    def test_depth_boundary(self):
        """REQ-WS-001-033 REQ-WS-001-066 REQ-WS-001-052"""
        for n in (127, 128):
            for body in ['(' * n + '1' + ')' * n, '-' * n + '1']:
                source = 'fn f() -> int { return ' + body + '; }'
                if n == 127:
                    compile_source(source)
                else:
                    with self.assertRaisesRegex(Invalid, 'nesting limit'):
                        compile_source(source)
            source = 'fn f() -> int {' + 'if true {' * n + '}' * n + 'return 0; }'
            if n == 127:
                compile_source(source)
            else:
                with self.assertRaisesRegex(Invalid, 'nesting limit'):
                    compile_source(source)
            # D03.2: match scrutinee starts at expression depth 1, matching if conditions.
            match_src = ('fn f(o: Option<int>) -> int { match ' + '(' * n + 'o' + ')' * n
                         + ' { Option::Some(v) { return v; } Option::None { return 0; } } }')
            if n == 127:
                compile_source(match_src)
            else:
                with self.assertRaisesRegex(Invalid, 'nesting limit'):
                    compile_source(match_src)
        # D03.1: binary right operand adds 1 while read (126 parens + 1 + 2 = 128 ok; 127 fails).
        compile_source('fn f() -> int { return ' + '(' * 126 + '1 + 2' + ')' * 126 + '; }')
        with self.assertRaisesRegex(Invalid, 'nesting limit'):
            compile_source('fn f() -> int { return ' + '(' * 127 + '1 + 2' + ')' * 127 + '; }')
        compile_source('fn f() -> int { return ' + '1 + ' * 200 + '1; }')

    def test_source_limits(self):
        """REQ-WS-001-020 REQ-WS-001-035 REQ-WS-001-036 REQ-WS-001-066"""
        for expr in ["("*130+"1"+")"*130, "2147483648", "1 +", "1\""]:
            with self.assertRaises(Invalid):
                compile_source("fn f() -> int { return " + expr + "; }")
        compile_source("// comment\rfn f() -> int { return 0; }")
        # S01: subnormal underflow to 0.0 is valid finite binary64.
        compile_source("fn f() -> f64 { return 1.0e-400; }")

    def test_rejections(self):
        """REQ-WS-001-020 REQ-WS-001-055 REQ-WS-001-024 REQ-WS-001-056 REQ-WS-001-062 REQ-WS-001-036"""
        for body, error in [
            ('return true;', 'expected int'),
            ('return f();', 'forward call'),
            ('if true { return 0; }', 'without returning'),
            ('let x = 1; x = 2; return x;', 'not a var'),
            ('return 0; return 1;', 'unreachable'),
            ('if 1 { return 1; } return 0;', 'expected bool'),
            ('return 01;', 'literal'),
            ('return unknown;', 'unknown variable'),
            ('let x = 1; let x = 2; return x;', 'duplicate'),
            ('if true { let x = 2; } return x;', 'unknown variable'),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(Invalid, error):
                compile_source('fn f() -> int {' + body + '}')

    def test_module(self):
        """REQ-WS-001-026 REQ-WS-001-027 REQ-WS-001-057 REQ-WS-001-063"""
        source = Path(__file__).with_name('examples').joinpath('cart.ws').read_text()
        source += r"""
fn class(x: int) -> int { return 10 - 2 - 3 * x; }
fn square(x: int) -> int { return x * x; }
fn safe(x: int) -> bool { return x == 0 || x > 0 && square(x) > 0; }
fn label(x: text) -> text {
  if x != "hi" { return "😀"; } else { return "hi\n"; }
}
fn copy(xs: [text]) -> [text] { return xs; }
"""
        js = compile_source(source)
        from verification.driver import ASSERTIONS
        from verification import contracts
        result = subprocess.run(['node', '--input-type=module'], input=ASSERTIONS + """
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
assert.equal(m.shipping([4999], false), 495);
assert.equal(m.shipping([5001,-1], false), 0);
assert.equal(m.shipping([1], true), 0);
assert.equal(m.shipping([], false), 0);
assert.equal(m.class(2), 2);
assert.equal(m.safe(-50000), false);
assert.throws(() => m.safe(50000), RangeError);
assert.throws(() => m.subtotal([2147483647,1,-1]), RangeError);
assert.throws(() => m.subtotal([-2147483648,-1]), RangeError);
assert.throws(() => m.shipping([], 0), TypeError);
assert.throws(() => m.shipping([]), TypeError);
for (const badType of [null, '1', undefined, true, 1n, {}])
  assert.throws(() => m.subtotal([badType]), TypeError);
for (const badRange of [NaN, Infinity, -Infinity, 0.5, 2147483648, -2147483649])
  assert.throws(() => m.subtotal([badRange]), RangeError);
assert.equal(m.label('hi'), 'hi\\n');
assert.equal(m.label('bye'), '😀');
const xs = ['a'], ys = m.copy(xs);
xs[0] = 'b';
assert.deepEqual(ys, ['a']);
assert.ok(Object.isFrozen(ys));
""" % json.dumps(js), text=True, check=True, timeout=10, stdout=subprocess.PIPE)
        contracts.module_results(self._testMethodName, result.stdout.splitlines(), contracts.contract())

    def test_source_tokens(self):
        """REQ-WS-001-019 REQ-WS-001-053 REQ-WS-001-004"""
        for data, message in [
            (b'// \xff', b'invalid UTF-8'),
            (b'\xef\xbb\xbffn f() -> int { return 0; }', b'BOM'),
            (b'fn U() -> int { return 1; }', b'lowercase name'),
            (br'fn t() -> text { return "\q"; }', b'invalid escape'),
        ]:
            result = subprocess.run([compiler_path(), '-'], input=data, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertIn(message, result.stderr)
            self.assertFalse(result.stdout)

    def test_02_static_types(self):
        """REQ-WS-001-020 REQ-WS-001-053 REQ-WS-001-054 REQ-WS-001-055 REQ-WS-001-024 REQ-WS-001-056 REQ-WS-001-033 REQ-WS-001-062 REQ-WS-001-036 REQ-WS-001-039 REQ-WS-001-041 REQ-WS-001-045 REQ-WS-001-064 REQ-WS-001-047 REQ-WS-001-048 REQ-WS-001-065 REQ-WS-001-050 REQ-WS-001-052"""
        valid = """
record LineItem { sku: text, cents: i64, weight_kg: f64, }
union Quote { Priced(i64), Free, }
fn div_rem(a: int, b: int) -> int { return (a / b) + (a % b); }
fn near_zero(x: f64) -> bool { return F64::near(F64::abs(x), 0.0, 0.001); }
fn wrap(item: LineItem) -> Result<Quote, text> {
  if item.cents <= 0i64 { return Result<Quote, text>::Ok(Quote::Free); }
  return Result<Quote, text>::Ok(Quote::Priced(item.cents));
}
fn unwrap(r: Result<Quote, text>) -> Option<i64> {
  match r {
    Result::Ok(q) {
      match q {
        Quote::Priced(v) { return Option<i64>::Some(v); }
        else { return Option<i64>::None; }
      }
    }
    Result::Err(msg) { return Option<i64>::None; }
  }
}
"""
        compile_source(valid)
        for bad in [
            'fn i64() -> int { return 0; }',
            'fn f() -> int { return 0; } fn g() -> f64 { return 1.0e; }',
            'fn eq(a: f64, b: f64) -> bool { return a == b; }',
            'fn rem(a: f64, b: f64) -> f64 { return a % b; }',
            'fn mix(a: int, b: i64) -> i64 { return a + b; }',
            'record Bad { then: int } fn f() -> int { return 0; }',
            'record Option { x: int } fn f() -> int { return 0; }',
            'record A { b: B } record B { a: A } fn f() -> int { return 0; }',
            'fn bad(o: Option<int>) -> int { match o { Option::Some(v) { return v; } Option::None { return 0; } else { return 1; } } }',
            'fn bad(o: Option<int>) -> int { match o { Option::Some(v) { return v; } } }',
            'fn deep(x: ' + '[' * 128 + 'int' + ']' * 128 + ') -> int { return 0; }',
        ]:
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                compile_source(bad)

    def test_02_runtime_types(self):
        """REQ-WS-001-038 REQ-WS-001-039 REQ-WS-001-040 REQ-WS-001-041 REQ-WS-001-042 REQ-WS-001-043 REQ-WS-001-044 REQ-WS-001-045 REQ-WS-001-064 REQ-WS-001-047 REQ-WS-001-048 REQ-WS-001-065 REQ-WS-001-050"""
        js = compile_source(RUNTIME_02_SOURCE)
        from verification.driver import ASSERTIONS
        from verification import contracts
        result = subprocess.run(
            ['node', '--input-type=module'],
            input=ASSERTIONS + (RUNTIME_02_CHECKS % json.dumps(js)),
            text=True, check=True, timeout=10, stdout=subprocess.PIPE,
        )
        contracts.module_results(self._testMethodName, result.stdout.splitlines(), contracts.contract())

    def test_03_static_capabilities(self):
        """REQ-WS-001-053 REQ-WS-001-054 REQ-WS-001-055 REQ-WS-001-056 REQ-WS-001-062 REQ-WS-001-063 REQ-WS-001-064 REQ-WS-001-065 REQ-WS-001-066 REQ-WS-001-067 REQ-WS-001-068 REQ-WS-001-069"""
        valid = """
record Snap { unix_ms: i64 }
capability Clock {
  fn now_ms() -> i64;
  fn snapshot(snapshot: int, then: int) -> Snap;
}
capability Store {
  fn ping() -> int;
  fn get(key: text) -> Result<Option<i64>, text>;
}
fn ping() -> int { return 0; }
fn use_pair(a: Store, b: Store) -> int { return a.ping() + b.ping(); }
fn call_alias(s: Store) -> int { return use_pair(s, s); }
fn read_snap(c: Clock) -> i64 { return c.snapshot(1, 2).unix_ms; }
fn zero_arg_ok(c: Clock) -> i64 { return """ + '(' * 127 + 'c.now_ms()' + ')' * 127 + """; }
"""
        compile_source(valid)
        with self.assertRaisesRegex(Invalid, 'nesting limit'):
            compile_source('capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> i64 { return '
                           + '(' * 128 + 'c.now_ms()' + ')' * 128 + '; }')
        for bad in [
            'fn capability() -> int { return 1; }',
            'capability Empty {} fn f() -> int { return 0; }',
            'capability Dup { fn a() -> int; fn a() -> int; } fn f() -> int { return 0; }',
            'capability Bad { fn then() -> int; } fn f() -> int { return 0; }',
            'capability Option { fn x() -> int; } fn f() -> int { return 0; }',
            'capability C { fn x(a: int, a: int) -> int; } fn f() -> int { return 0; }',
            'record R { x: int } capability R { fn a() -> int; } fn f() -> int { return 0; }',
            'capability C { fn a() -> int; } record R { c: C } fn f() -> int { return 0; }',
            'capability C { fn a() -> int; } union U { A(C) } fn f() -> int { return 0; }',
            'capability C { fn a() -> int; } fn f(xs: [C]) -> int { return 0; }',
            'capability C { fn a() -> int; } fn f() -> Option<C> { return Option<C>::None; }',
            'capability C { fn a() -> int; } fn f(c: C) -> C { return c; }',
            'capability C { fn a() -> int; } capability D { fn b(c: C) -> int; } fn f() -> int { return 0; }',
            'capability C { fn a() -> int; } fn f(c: C) -> int { let x = c; return 0; }',
            'capability C { fn a() -> int; } fn f(c: C) -> int { var x = c; return 0; }',
            'capability C { fn a() -> int; } fn g(c: C) -> int { return c.a(); } fn f(c: C) -> int { return g((c)); }',
            'capability C { fn a() -> int; } fn f(c: C) -> int { return c.a; }',
            'record R { a: int } fn f(r: R) -> int { return r.a(); }',
            'capability C { fn a() -> int; } fn f(c: C) -> int { c.a(); return 0; }',
            'capability C { fn a(x: int) -> int; } fn f(c: C) -> int { return c.a(true); }',
            'capability C { fn a() -> int; } fn f(c: C) -> int { return c.missing(); }',
            'capability C { fn a() -> int; } capability D { fn a() -> int; } fn g(c: C) -> int { return c.a(); } fn f(d: D) -> int { return g(d); }',
        ]:
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                compile_source(bad)

    def test_03_runtime_capabilities(self):
        """REQ-WS-001-057 REQ-WS-001-069 REQ-WS-001-070"""
        js = compile_source(RUNTIME_03_SOURCE)
        from verification.driver import ASSERTIONS
        from verification import contracts
        result = subprocess.run(
            ['node', '--input-type=module'],
            input=ASSERTIONS + (RUNTIME_03_CHECKS % (json.dumps(js), json.dumps(js))),
            text=True, check=True, timeout=10, stdout=subprocess.PIPE,
        )
        contracts.module_results(self._testMethodName, result.stdout.splitlines(), contracts.contract())


RUNTIME_02_SOURCE = """
record Pair { a: i64, b: f64 }
union Quote { Priced(i64), Free }
fn near(x: int) -> int { return x + 1; }
fn rne(x: int) -> int { return x + 2; }
fn idiv(x: int) -> int { return x + 3; }
fn irem(x: int) -> int { return x + 4; }
fn f2i(x: int) -> int { return x + 5; }
fn f2i64(x: int) -> int { return x + 6; }
fn m0() -> int { return 42; }
fn i64_id(x: i64) -> i64 { return x; }
fn i64_div(a: i64, b: i64) -> i64 { return a / b; }
fn i64_rem(a: i64, b: i64) -> i64 { return a % b; }
fn int_div(a: int, b: int) -> int { return a / b; }
fn int_rem(a: int, b: int) -> int { return a % b; }
fn f64_mul(a: f64, b: f64) -> f64 { return a * b; }
fn f64_div(a: f64, b: f64) -> f64 { return a / b; }
fn f64_abs(x: f64) -> f64 { return F64::abs(x); }
fn f64_near(a: f64, b: f64, tol: f64) -> bool { return F64::near(a, b, tol); }
fn rne_i64(x: f64) -> i64 { return I64::round_f64(x); }
fn rne_int(x: f64) -> int { return Int::round_f64(x); }
fn pair_id(p: Pair) -> Pair { return p; }
fn make_pair(a: i64, b: f64) -> Pair { return Pair { b: b, a: a }; }
fn make_pair_order(b_div: i64, a_div: i64) -> Pair {
  return Pair { b: 1.0 / F64::from_i64(b_div), a: 1i64 / a_div };
}
fn quote_cents(q: Quote) -> Option<i64> {
  match q {
    Quote::Priced(v) { return Option<i64>::Some(v); }
    Quote::Free { return Option<i64>::None; }
  }
}
fn match_calls_m0(o: Option<int>) -> int {
  match o {
    Option::Some(v) { return m0() + v; }
    Option::None { return near(0) + rne(0) + idiv(0) + irem(0) + f2i(0) + f2i64(0); }
  }
}
fn min_vals(x: bool) -> Pair {
  if !x && true { return Pair { a: -9223372036854775807i64 - 1i64, b: F64::from_int(-2147483647 - 1) }; }
  return Pair { a: 0i64, b: 0.0 };
}
fn nested_id(xs: [[int]]) -> [[int]] { return xs; }
"""

RUNTIME_02_CHECKS = """
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
assert.throws(() => m.i64_id(1), TypeError);
assert.throws(() => m.i64_id(9223372036854775808n), RangeError);
assert.throws(() => m.i64_div(-9223372036854775808n, -1n), RangeError);
assert.throws(() => m.i64_rem(-9223372036854775808n, -1n), RangeError);
assert.throws(() => m.int_div(-2147483648, -1), RangeError);
assert.throws(() => m.int_rem(1, 0), RangeError);
assert.equal(m.int_div(-7, 2), -3);
assert.equal(m.int_rem(-7, 2), -1);
assert.ok(Object.is(m.f64_mul(0.0, -1.0), 0.0));
assert.ok(Object.is(m.f64_div(0.0, -1.0), 0.0));
assert.ok(Object.is(m.f64_abs(-0.0), 0.0));
assert.throws(() => m.f64_div(1.0, 0.0), RangeError);
assert.throws(() => m.f64_near(1.0, 1.0, -0.1), RangeError);
assert.equal(m.f64_near(1e308, -1e308, 1e308), false);
assert.equal(m.f64_near(1.0, 1.0 + Number.EPSILON, Number.EPSILON), true);
assert.equal(m.f64_near(1.0, 1.0 + Number.EPSILON, Number.EPSILON / 2), false);
assert.equal(m.f64_near(1e-20, -1.0, 1.0), false);
assert.equal(m.f64_near(-1.0, 1e-20, 1.0), false);
assert.equal(m.f64_near(1.0, -1e-20, 1.0), false);
assert.equal(m.f64_near(1e-20, -1.0, 1.0 + 2e-16), true);
assert.equal(m.rne_int(2.5), 2);
assert.equal(m.rne_int(-2.5), -2);
assert.equal(String(m.rne_i64(2.5)), '2');
assert.equal(String(m.rne_i64(-2.5)), '-2');
assert.equal(String(m.rne_i64(-9223372036854775808.0)), '-9223372036854775808');
assert.throws(() => m.rne_i64(9223372036854775808.0), RangeError);
const sym = Symbol('extra');
assert.throws(() => m.pair_id({a: 1n, b: 1.0, [sym]: 2}), TypeError);
assert.throws(() => m.pair_id(new Date()), TypeError);
const built = m.make_pair(7n, 2.5);
assert.deepEqual(Reflect.ownKeys(built), ['a', 'b']);
assert.throws(() => m.make_pair_order(0n, 0n), /f64 out of range/);
assert.equal(m.match_calls_m0({tag: 'Some', value: 1}), 43);
assert.equal(m.match_calls_m0({tag: 'None'}), 21);
assert.equal(String(m.min_vals(false).a), '-9223372036854775808');
assert.equal(m.min_vals(false).b, -2147483648);
assert.equal(String(m.min_vals(true).a), '0');
const snap = m.nested_id([[1, 2]]);
assert.ok(Object.isFrozen(snap) && Object.isFrozen(snap[0]));
assert.equal(m.quote_cents({tag: 'Free'}).tag, 'None');
assert.equal(String(m.quote_cents({tag: 'Priced', value: 495n}).value), '495');
assert.throws(() => m.quote_cents({tag: 'Invalid', extra: 1, third: 2}), /invalid tag/);
"""

RUNTIME_03_SOURCE = """
capability Clock {
  fn constructor(id: int) -> f64;
  fn big() -> [int];
}
capability Store {
  fn tag() -> int;
  fn write(v: int) -> int;
}
fn pure_id(x: int) -> int { return x; }
fn call_clock(c: Clock) -> f64 { return c.constructor(1); }
fn read_big(c: Clock, pad: [int]) -> int {
  let out = c.big();
  return 0;
}
fn use_two(a: Store, b: Store) -> int { return a.tag() + b.write(1); }
fn call_alias(s: Store) -> int { return use_two(s, s); }
fn write_then_read(s: Store, c: Clock) -> f64 {
  let committed = s.write(7);
  return c.constructor(committed);
}
fn eval_order(s: Store, a: int, b: int) -> int { return s.write(1 / a) + (1 / b); }
"""

RUNTIME_03_CHECKS = """
const m1 = await import('data:text/javascript,' + encodeURIComponent(%s) + '#m1');
const m2 = await import('data:text/javascript,' + encodeURIComponent(%s) + '#m2');
assert.throws(() => m1.call_clock(null), TypeError);
assert.throws(() => m1.call_clock(new Date()), TypeError);
assert.throws(() => m1.call_clock({ constructor: () => 1.0 }), TypeError);
let getterHits = 0;
assert.throws(() => m1.call_clock({ get constructor() { getterHits++; return () => 1.0; }, big: () => [] }), TypeError);
assert.equal(getterHits, 0);
const sym = Symbol('s');
assert.throws(() => m1.call_clock({ constructor: () => 1.0, big: () => [], [sym]: 1 }), TypeError);
let seenThis = 'unset';
const clk = {
  constructor(...args) { seenThis = this; return -0.0; },
  big: () => [1, 2],
};
assert.ok(Object.is(m1.call_clock(clk), 0.0));
assert.equal(seenThis, undefined);
const mutated = { constructor: () => 4.0, big: () => [] };
let hits = 0;
const storeSnap = { tag: () => { hits++; mutated.constructor = () => 99.0; return 1; }, write: (v) => v };
assert.equal(m1.call_alias(storeSnap), 2);
assert.equal(hits, 1);
assert.throws(() => m1.call_clock({ constructor: () => { throw new TypeError('reentrant call'); }, big: () => [] }), /capability trap/);
assert.throws(() => m1.call_clock({ constructor: () => { throw 'raw'; }, big: () => [] }), /capability trap/);
assert.throws(() => m1.call_clock({ constructor: () => {
  try { m1.pure_id(); } catch (e) { assert.match(e.message, /reentrant call/); }
  return 2.0;
}, big: () => [] }), /reentrant call/);
assert.equal(m1.pure_id(5), 5);
assert.equal(m1.call_clock({ constructor: () => m2.pure_id(9), big: () => [] }), 9.0);
assert.throws(() => m1.call_clock({ constructor: () => NaN, big: () => [] }), RangeError);
assert.throws(() => m1.call_clock({ constructor: () => Promise.resolve(1.0), big: () => [] }), TypeError);
assert.throws(() => m1.call_clock({ constructor: () => null, big: () => [] }), TypeError);
assert.throws(() => m1.read_big({ constructor: () => 0.0, big: () => [1, 2, 3] }, Array(65532).fill(0)), /budget exhausted/);
let sideEffect = 0;
const sideStore = { tag: () => 1, write: (v) => { sideEffect = v; return v; } };
assert.throws(() => m1.write_then_read(sideStore, { constructor: () => { throw new Error('boom'); }, big: () => [] }), /capability trap/);
assert.equal(sideEffect, 7);
const src = { tag: () => 10, write: () => { throw new Error('src write'); } };
const dst = { tag: () => { throw new Error('dst tag'); }, write: (v) => v + 5 };
assert.equal(m1.use_two(src, dst), 16);
assert.throws(() => m1.eval_order(sideStore, 0, 1), RangeError);
"""
