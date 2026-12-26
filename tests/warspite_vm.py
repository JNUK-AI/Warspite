"""Binary-mode bytecode and virtual machine differential test helpers."""
import json
import subprocess

from verification.driver import compiler_path


DIFF_SOURCE = r"""
record Inner { x: int, y: int }
record Outer { a: int, b: Inner }
record Pair { a: int, b: bytes }
union Tag { Num(int), Txt(text), Empty }
capability Clock { fn now_ms() -> i64; }
capability Sink { fn send(data: bytes, n: int) -> int; }

fn add_i32(a: int, b: int) -> int { return a + b; }
fn div_i32(a: int, b: int) -> int { return a / b; }
fn add_i64(a: i64, b: i64) -> i64 { return a + b; }
fn f64_near(a: f64, b: f64, tol: f64) -> bool { return F64::near(a, b, tol); }
fn round_int(x: f64) -> int { return Int::round_f64(x); }
fn round_i64(x: f64) -> i64 { return I64::round_f64(x); }
fn nested_rec(v: int) -> Outer {
  return Outer { b: Inner { y: v + 2, x: v + 1 }, a: v };
}
fn empty_loop(xs: [int]) -> int {
  var total = 0;
  for x in xs { total = total + x; }
  return total;
}
fn match_opt(o: Option<int>) -> int {
  match o {
    Option::Some(v) { return v; }
    Option::None { return -1; }
  }
}
fn opt_bytes_none(flag: bool) -> Option<bytes> {
  if flag { return Option<bytes>::Some(Bytes::empty()); }
  return Option<bytes>::None;
}
fn utf8_enc(s: text) -> Option<bytes> { return Bytes::from_utf8(s); }
fn utf8_dec(bs: bytes) -> Option<text> { return Bytes::to_utf8(bs); }
fn map_keys(m: Map<bytes, int>) -> [bytes] { return Map::keys(m); }
fn map_eq(a: Map<bytes, int>, b: Map<bytes, int>) -> bool { return a == b; }
fn forward_six(c0: Clock, c1: Clock, c2: Clock, c3: Clock, c4: Clock, c5: Clock) -> i64 {
  return c0.now_ms() + c5.now_ms();
}
fn send_after_div(s: Sink, bs: bytes, d: int) -> int {
  return s.send(bs, 1 / d);
}
fn rec_order(p: Pair) -> int { return p.a; }
"""


def compile_bc(source):
    """Compile Warspite source text to canonical .wsbc bytes via stdin."""
    proc = subprocess.run([compiler_path(), '--target=bc', '-'],
                          input=source.encode('utf-8'),
                          capture_output=True, timeout=10)
    if proc.returncode != 0:
        raise AssertionError(f'bytecode compile failed: {proc.returncode} {proc.stderr}')
    return proc.stdout


def run_bc_calls(bc_bytes, calls):
    """Run one JSON call batch against verified .wsbc bytes via stdin."""
    envelope = json.dumps({'bc_hex': bc_bytes.hex(), 'calls': calls}).encode('utf-8')
    proc = subprocess.run([compiler_path(), '--run-bc', '-'],
                          input=envelope, capture_output=True, timeout=10)
    if proc.returncode != 0:
        raise AssertionError(f'run-bc failed: {proc.returncode} {proc.stderr}')
    return json.loads(proc.stdout.decode('utf-8'))['outcomes']


def run_raw_bc(envelope_bytes):
    """Invoke --run-bc - with raw bytes and return the CompletedProcess."""
    return subprocess.run([compiler_path(), '--run-bc', '-'],
                          input=envelope_bytes, capture_output=True, timeout=10)


def run_raw_source(envelope_bytes):
    """Invoke --run - with raw bytes and return the CompletedProcess."""
    return subprocess.run([compiler_path(), '--run', '-'],
                          input=envelope_bytes, capture_output=True, timeout=10)


def sample_calls():
    """Build differential parity calls covering 0.1 through 0.6 semantics."""
    cap0 = {'t': 'cap', 'id': 'c0', 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': '10'}}]}}
    cap5 = {'t': 'cap', 'id': 'c5', 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': '32'}}]}}
    reent_cap = {
        't': 'cap', 'id': 'cr',
        'ops': {'now_ms': [{'reenter': {'fn': 'add_i32', 'args': [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}],
                                        'swallow': True, 'fallback': {'t': 'i64', 'v': '0'}}}]},
    }
    trap_cap = {'t': 'cap', 'id': 'ct', 'ops': {'now_ms': [{'trap': 'boom'}]}}
    m1 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}],
    ]}
    m2 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}],
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
    ]}
    return [
        {'fn': 'add_i32', 'args': [{'t': 'int', 'v': 20}, {'t': 'int', 'v': 22}]},
        {'fn': 'div_i32', 'args': [{'t': 'int', 'v': -2147483648}, {'t': 'int', 'v': -1}]},
        {'fn': 'add_i64', 'args': [{'t': 'i64', 'v': '9223372036854775807'}, {'t': 'i64', 'v': '1'}]},
        {'fn': 'f64_near', 'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.25}, {'t': 'f64', 'v': 0.5}]},
        {'fn': 'round_int', 'args': [{'t': 'f64', 'v': 2.5}]},
        {'fn': 'round_i64', 'args': [{'t': 'f64', 'v': '9223372036854775808'}]},
        {'fn': 'nested_rec', 'args': [{'t': 'int', 'v': 5}]},
        {'fn': 'empty_loop', 'args': [{'t': 'list', 'v': []}]},
        {'fn': 'match_opt', 'args': [{'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 9}}]},
        {'fn': 'opt_bytes_none', 'args': [{'t': 'bool', 'v': False}]},
        {'fn': 'utf8_enc', 'args': [{'t': 'text', 'u16': [55296]}]},
        {'fn': 'utf8_dec', 'args': [{'t': 'bytes', 'hex': 'c0af'}]},
        {'fn': 'map_keys', 'args': [m1]},
        {'fn': 'map_eq', 'args': [m1, m2]},
        {'fn': 'forward_six', 'args': [cap0, cap0, cap0, cap0, cap0, cap5]},
        {'fn': 'forward_six', 'args': [reent_cap, reent_cap, reent_cap, reent_cap, reent_cap, reent_cap]},
        {'fn': 'forward_six', 'args': [trap_cap, trap_cap, trap_cap, trap_cap, trap_cap, trap_cap]},
        {'fn': 'send_after_div', 'args': [{'t': 'cap', 'id': 'cs', 'ops': {'send': []}}, {'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 0}]},
        {'fn': 'add_i64', 'args': [{'t': 'i64', 'v': '99999999999999999999999'}, {'t': 'i64', 'v': '0'}]},
        {'fn': 'add_i64', 'args': [{'t': 'int', 'v': 1}, {'t': 'i64', 'v': '0'}]},
        {'fn': 'rec_order', 'args': [{'t': 'record', 'fields': [['b', {'t': 'bytes', 'hex': '01'}], ['a', {'t': 'text', 'v': 'bad'}]]}]},
    ]


def _assert_one_outcome(tc, got, tag, want):
    """Assert one virtual machine outcome entry against its expected tag."""
    if tag == 'value':
        tc.assertEqual(got['value'], want)
        return
    if tag == 'category':
        tc.assertEqual(got['category'], want)
        return
    if tag == 'kind':
        tc.assertEqual(got['value']['t'], want)
        return
    if tag == 'budget':
        tc.assertEqual(got['budget_used'], want)
        return
    if tag == 'opt_none':
        tc.assertEqual(got['value'], {'t': 'union', 'tag': 'None'})
        tc.assertEqual(got['budget_used'], want)
        return
    if tag == 'list_v':
        tc.assertEqual(got['value']['v'], want)
        return
    tc.assertEqual(got['value'], {'t': 'i64', 'v': '42'})
    tc.assertEqual([t['cap'] for t in got['transcript']], want)


def check_parity_outcomes(tc, outcomes):
    """Assert expected virtual machine outcomes and transcripts."""
    expected = [
        ('value', {'t': 'int', 'v': 42}),
        ('category', 'range_error'),
        ('category', 'range_error'),
        ('value', {'t': 'bool', 'v': True}),
        ('value', {'t': 'int', 'v': 2}),
        ('category', 'range_error'),
        ('kind', 'record'),
        ('budget', 1),
        ('value', {'t': 'int', 'v': 9}),
        ('opt_none', 2),
        ('value', {'t': 'union', 'tag': 'None'}),
        ('value', {'t': 'union', 'tag': 'None'}),
        ('list_v', [{'t': 'bytes', 'hex': '01'}, {'t': 'bytes', 'hex': '02'}]),
        ('value', {'t': 'bool', 'v': True}),
        ('cap_ok', ['c0', 'c5']),
        ('category', 'reentrant_call'),
        ('category', 'capability_trap'),
        ('category', 'range_error'),
        ('category', 'range_error'),
        ('category', 'invalid_data'),
        ('category', 'invalid_data'),
    ]
    tc.assertEqual(len(outcomes), len(expected))
    for got, (tag, want) in zip(outcomes, expected, strict=True):
        _assert_one_outcome(tc, got, tag, want)


NODE_PARITY_BODY = """
assert.equal(m.add_i32(20, 22), 42);
assert.throws(() => m.div_i32(-2147483648, -1), RangeError);
assert.throws(() => m.add_i64(9223372036854775807n, 1n), RangeError);
assert.equal(m.f64_near(1.0, 1.25, 0.5), true);
assert.equal(m.round_int(2.5), 2);
assert.throws(() => m.round_i64(9223372036854775808.0), RangeError);
assert.deepEqual(m.nested_rec(5), { a: 5, b: { x: 6, y: 7 } });
assert.equal(m.empty_loop([]), 0);
assert.equal(m.match_opt({ tag: 'Some', value: 9 }), 9);
assert.deepEqual(m.opt_bytes_none(false), { tag: 'None' });
assert.deepEqual(m.utf8_enc('\\uD800'), { tag: 'None' });
assert.deepEqual(m.utf8_dec(new Uint8Array([0xC0, 0xAF])), { tag: 'None' });
const m1 = new Map([[new Uint8Array([2]), 20], [new Uint8Array([1]), 10]]);
const m2 = new Map([[new Uint8Array([1]), 10], [new Uint8Array([2]), 20]]);
assert.deepEqual(m.map_keys(m1).map(b => [...b]), [[1], [2]]);
assert.equal(m.map_eq(m1, m2), true);
const c0 = { now_ms: () => 10n }, c5 = { now_ms: () => 32n };
assert.equal(String(m.forward_six(c0, c0, c0, c0, c0, c5)), '42');
assert.throws(() => m.send_after_div({ send: () => 0 }, new Uint8Array([1]), 0), RangeError);
"""
