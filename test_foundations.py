"""Exercise the foundation contracts through compiled public exports."""
import json
import subprocess
import unittest

from verification.driver import compile_source, Invalid


SOURCE = """
record Rec { a: int, b: int }
union Choice { One(int), None }
fn check(x: int) -> int { return x; }
fn tick() -> int { return check(1); }
fn copy(xs: [int]) -> [int] { return xs; }
fn copy_recs(xs: [Rec]) -> [Rec] { return xs; }
fn pair_after(xs: [int], r: Rec) -> int { return r.a; }
fn choice_after(xs: [int], c: Choice) -> int {
  match c {
    Choice::One(v) { return v; }
    Choice::None { return 0; }
  }
}
fn visit(xs: [int]) -> int {
  var n = 0;
  for x in xs {
    for y in xs { n = n + tick(); }
  }
  return n;
}
fn decide(x: int, skip: bool) -> bool { return skip || x + 1 > 0; }
"""


class Foundations(unittest.TestCase):
    def run_js(self, body):
        module = compile_source(SOURCE)
        from verification.driver import ASSERTIONS
        script = ASSERTIONS + """
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
""" % json.dumps(module)
        result = subprocess.run(['node', '--input-type=module'], input=script + body,
                                text=True, check=True, timeout=10, stdout=subprocess.PIPE)
        from verification import contracts
        contracts.module_results(self._testMethodName, result.stdout.splitlines(), contracts.contract())

    def test_budget(self):
        """REQ-WS-001-106"""
        self.run_js("""
assert.equal(m.copy(Array(65535).fill(1)).length, 65535);
assert.throws(() => m.copy(Array(65536).fill(1)), /budget exhausted/);
assert.equal(m.copy_recs(Array(21845).fill({a: 1, b: 2})).length, 21845);
assert.throws(() => m.copy_recs(Array(21846).fill({a: 1, b: 2})), /budget exhausted/);
assert.equal(m.visit(Array(147).fill(0)), 147**2);
assert.throws(() => m.visit(Array(148).fill(0)), /budget exhausted/);
assert.equal(m.visit([]), 0);
""")

    def test_storage(self):
        """REQ-WS-001-107"""
        self.run_js("""
const input = [1, 2], snapshot = m.copy(input);
assert.notEqual(snapshot, input);
assert.deepEqual(input, [1, 2]);
input[0] = 3;
assert.deepEqual(snapshot, [1, 2]);
assert.throws(() => { snapshot[0] = 0; }, TypeError);
assert.throws(() => m.copy(Array(1)), TypeError);
assert.throws(() => m.copy(Object.defineProperty([], 0, {value: 1, enumerable: false})), TypeError);
assert.throws(() => m.pair_after(Array(65536).fill(1), new Date()), TypeError);
assert.throws(() => m.pair_after(Array(65536).fill(1), {a: 1}), TypeError);
assert.throws(() => m.pair_after(Array(65536).fill(1), {a: 'bad', b: 2}), /budget exhausted/);
assert.throws(() => m.choice_after(Array(65536).fill(1), new Date()), TypeError);
assert.throws(() => m.choice_after(Array(65536).fill(1), {tag: 'Invalid'}), /budget exhausted/);
""")

    def test_repeatability(self):
        """REQ-WS-001-108"""
        self.assertEqual(compile_source(SOURCE), compile_source(SOURCE))
        self.run_js("""
for (let i = 0; i < 3; i++) {
  assert.equal(m.decide(2147483647, true), true);
  assert.throws(() => m.decide(2147483647, false), /int out of range/);
  assert.equal(m.visit([1, 2]), 4);
}
""")

    def test_authority(self):
        """REQ-WS-001-096"""
        for expr in ['fetch()', 'eval("1")', 'globalThis', 'process.exit()', 'import("fs")']:
            with self.subTest(expr=expr), self.assertRaises(Invalid):
                compile_source('fn f() -> int { return ' + expr + '; }')
        self.run_js("""
let reads = 0;
const xs = Object.defineProperty([], '0', {get() { reads++; return 1; }});
assert.throws(() => m.copy(xs), TypeError);
assert.equal(reads, 0);
assert.equal(m.tick(), 1);
""")

    def test_06_bytecode_vm(self):
        """REQ-WS-001-111 REQ-WS-001-112 REQ-WS-001-113 REQ-WS-001-114 REQ-WS-001-115 REQ-WS-001-116 REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119 REQ-WS-001-120 REQ-WS-001-121 REQ-WS-001-122 REQ-WS-001-123 REQ-WS-001-124 REQ-WS-001-125 REQ-WS-001-126 REQ-WS-001-127 REQ-WS-001-128 REQ-WS-001-129 REQ-WS-001-130 REQ-WS-001-131 REQ-WS-001-132 REQ-WS-001-133"""
        from tests.warspite_vm import (
            DIFF_SOURCE, NODE_PARITY_BODY, check_parity_outcomes,
            compile_bc, run_bc_calls, run_raw_bc, run_raw_source, sample_calls,
        )
        from tests.warspite_gen import run_generated
        from tests.warspite_boundary import check_boundary_regressions
        bc = compile_bc(DIFF_SOURCE)
        self.assertEqual(bc, compile_bc(DIFF_SOURCE))
        check_parity_outcomes(self, run_bc_calls(bc, sample_calls()))
        check_boundary_regressions(self)
        gen_body, gen_timeout = run_generated(self, bc)
        self.assertEqual(run_raw_bc(b'{bad').returncode, 1)
        self.assertEqual(run_raw_bc(json.dumps({'bc_hex': '00', 'calls': []}).encode('utf-8')).returncode, 1)
        self.assertEqual(run_raw_bc(json.dumps({'bc_hex': bc.hex() + '00', 'calls': []}).encode('utf-8')).returncode, 1)
        src_env = json.dumps({'source': 'fn f() -> int { return 7; }',
                              'calls': [{'fn': 'f', 'args': []}]}).encode('utf-8')
        src_run = run_raw_source(src_env)
        self.assertEqual(src_run.returncode, 0)
        self.assertEqual(json.loads(src_run.stdout.decode('utf-8'))['outcomes'][0]['value'], {'t': 'int', 'v': 7})
        module = compile_source(DIFF_SOURCE)
        wrapper = 'const b = {left: 65536};'
        exports = module.count('export { $$')
        self.assertGreater(exports, 0)
        self.assertEqual(module.count(wrapper), exports)
        module = module.replace(wrapper, wrapper + ' globalThis.__warspiteLeft = () => b.left;')
        self.assertEqual(module.count('globalThis.__warspiteLeft'), exports)
        from verification.driver import ASSERTIONS
        script = ASSERTIONS + """
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
""" % json.dumps(module) + NODE_PARITY_BODY + gen_body
        result = subprocess.run(['node', '--input-type=module'], input=script,
                                text=True, check=True, timeout=gen_timeout, stdout=subprocess.PIPE)
        from verification import contracts
        contracts.module_results(self._testMethodName, result.stdout.splitlines(), contracts.contract())
