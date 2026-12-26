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
        """REQ-WS-001-094"""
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
        """REQ-WS-001-087"""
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
        """REQ-WS-001-095"""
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
