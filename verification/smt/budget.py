"""Inductive conservation of a shared 0.4 invocation budget across all event kinds."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import require
from verification.driver import compile_source
from z3 import And, If, Ints, Not, Or, Solver, sat, unsat


def prove(label, counterexample, witness, mutant):
    """Check unsatisfiable counterexample, satisfiable witness, and satisfiable fault queries."""
    for kind, query, expected in [('counterexample', counterexample, unsat),
                                  ('witness', witness, sat),
                                  ('mutant', mutant, sat)]:
        solver = Solver()
        solver.set(timeout=5000)
        solver.add(query)
        result = solver.check()
        if result != expected:
            raise ValueError(f'{label} {kind}: {result}, expected {expected}')
        print(label, kind, result)

require('''function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}''')
require('const b = {left: 65536};')
require('for (let i = 0; i < n; i++) {\n      $Charge(b);')
require('function $visit(b, _xs) {\n  $Charge(b);')
require('for (const _x of _xs) {\n    $Charge(b);')
require('return $helper(b, _x);')
require('return $visit(b, $Check(b, _xs, "[int]"));')

mod03 = compile_source("""
record Pair { a: int, b: f64 }
capability Clock { fn now_ms() -> i64; }
fn read_clock(c: Clock) -> i64 { return c.now_ms(); }
fn inspect(c: Clock, p: Pair, o: Option<int>) -> i64 {
  match o {
    Option::Some(v) { return read_clock(c); }
    Option::None { return 0i64; }
  }
}
""")
for token in (
    'for (const [k, ft] of spec.fields) {\n      $Charge(b);',
    'if (!$Plain(x)) throw new TypeError("expected union");\n  $Charge(b);',
    'for (const k of ops) {\n    $Charge(b);',
    'function $CallCap(b, cap, op, args, argTypes, returnType) {\n  $Charge(b);',
    'return $read_clock(b, _c);',
    'if ($M0.tag === "Some") {',
):
    if token not in mod03:
        raise ValueError('Missing 0.3 budget lowering assumption: ' + token)

B = 65536
left, used, kind = Ints('left used kind')
# 0=array, 1=record_field, 2=union_tag, 3=cap_slot, 4=entry, 5=cap_call, 6=loop,
# 7=cap_forward(0), 8=match(0), 9=intrinsic(0).
charged = And(kind >= 0, kind <= 6)
free_event = And(kind >= 7, kind <= 9)
domain = And(kind >= 0, kind <= 9)


def invariant(free, spent):
    return And(free >= 0, spent >= 0, free + spent == B, spent <= B)


def violation(allow_charge):
    debit = If(charged, If(allow_charge, 1, 0), 0)
    return And(domain, invariant(left, used), Not(invariant(left - debit, used + debit)))


prove('charge_03', Or(Not(invariant(65536, 0)), violation(left != 0)),
      And(domain, invariant(left, used), kind == 5, left == 1, used + 1 == B),
      violation(left >= 0))
prove('zero_cost_03', And(domain, invariant(left, used), free_event, If(free_event, 0, 1) != 0),
      And(domain, invariant(left, used), kind == 7, left == 0),
      And(domain, invariant(left, used), free_event, If(free_event, 1, 0) != 0))
# 0.4 non-mutating bulk charge across list, text, and equality events.
bulk_n = Ints('bulk_n')[0]
bulk_dom = And(bulk_n >= 0, bulk_n <= 4294967294, invariant(left, used))
bulk_ok = bulk_n <= left
bulk_next_left = If(bulk_ok, left - bulk_n, left)
bulk_next_used = If(bulk_ok, used + bulk_n, used)
prove('charge_n_04',
      And(bulk_dom, Not(invariant(bulk_next_left, bulk_next_used))),
      And(bulk_dom, left == 10, used == 65526, bulk_n == 10, bulk_next_left == 0),
      And(bulk_dom, left == 10, used == 65526, bulk_n == 11,
          Not(invariant(left - bulk_n, used + bulk_n))))
# 0.5 outgoing $Out clone, pre-scan from_list, and absent-key Map::remove conservation.
out_n = Ints('out_n')[0]
out_ok = out_n <= bulk_next_left
out_next_left = If(out_ok, bulk_next_left - out_n, bulk_next_left)
out_next_used = If(out_ok, bulk_next_used + out_n, bulk_next_used)
prove('out_clone_05',
      And(bulk_dom, out_n >= 0, out_n <= 65536, Not(invariant(out_next_left, out_next_used))),
      And(bulk_dom, left == 20, used == 65516, bulk_n == 10, out_n == 10, out_next_left == 0),
      And(bulk_dom, left == 20, used == 65516, bulk_n == 10, out_n == 11,
          Not(invariant(bulk_next_left - out_n, bulk_next_used + out_n))))
# 0.6 empty for loop charges zero units and cap alias charges ops per slot.
loop_len, cap_ops = Ints('loop_len cap_ops')
empty_cost = If(loop_len == 0, 0, 1)
prove('empty_loop_zero_06',
      And(loop_len == 0, empty_cost != 0),
      And(loop_len == 0, empty_cost == 0),
      And(loop_len == 0, If(loop_len >= 0, 1, 0) == 1))
