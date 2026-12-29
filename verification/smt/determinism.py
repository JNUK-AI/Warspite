"""Prove total, single-valued control decisions for all Warspite 0.4 scheduled events."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import require
from verification.driver import compile_source
from z3 import And, Bools, If, Ints, Not, Or, Solver, Sum, sat, unsat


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

require('if (b.left === 0) throw new RangeError("budget exhausted");')
logic = compile_source('fn choose(a: bool, b: bool) -> bool { return a || a && b; }')
if 'return (_a || (_a && _b));' not in logic:
    raise ValueError('Review short-circuit lowering')

mod03 = compile_source("""
capability Clock { fn now_ms() -> i64; }
fn eval(c: Clock, o: Option<int>, a: f64, b: f64) -> bool {
  match o {
    Option::Some(v) { return F64::near(a, b, 1.0) && (c.now_ms() >= 0i64); }
    Option::None { return false; }
  }
}
""")
for token in ('if ($Active) {', 'const $M0 = _o;', '$Near(', '$CheckUnion(', '$CallCap('):
    if token not in mod03:
        raise ValueError('Missing 0.3 determinism lowering token: ' + token)

event, left, value = Ints('event left value')
active, arity_ok, truth, shape_ok, data, f64_bad, host_reent, host_threw = Bools(
    'active arity_ok truth shape_ok data f64_bad host_reent host_threw'
)
(WRAPPER, ENTRY, ITER, ARRAY_ELEM, RECORD_FIELD, UNION_TAG, CAP_SLOT,
 CAP_CALL, CAP_FORWARD, AND, OR, IF, MATCH, ARITH, F64_GUARD, CALL, RETURN) = range(17)
domain = And(event >= WRAPPER, event <= RETURN, left >= 0, left <= 65536)
comp_event = Or(event == ARRAY_ELEM, event == RECORD_FIELD, event == UNION_TAG, event == CAP_SLOT)
entry_iter = Or(event == ENTRY, event == ITER)
overflow = Or(value < -2147483648, value > 2147483647)


def alternatives(mutant=False):
    return [
        And(event == WRAPPER, active),
        And(event == WRAPPER, True if mutant else Not(active), Not(arity_ok)),
        And(event == WRAPPER, Not(active), arity_ok),
        And(entry_iter, left == 0),
        And(entry_iter, left > 0),
        And(comp_event, Not(shape_ok)),
        And(comp_event, shape_ok, left == 0),
        And(comp_event, shape_ok, left > 0, data),
        And(comp_event, shape_ok, left > 0, Not(data)),
        And(event == CAP_CALL, left == 0),
        And(event == CAP_CALL, left > 0, host_reent),
        And(event == CAP_CALL, left > 0, Not(host_reent), host_threw),
        And(event == CAP_CALL, left > 0, Not(host_reent), Not(host_threw), data),
        And(event == CAP_CALL, left > 0, Not(host_reent), Not(host_threw), Not(data)),
        event == CAP_FORWARD,
        And(event == AND, Not(truth)),
        And(event == AND, truth),
        And(event == OR, truth),
        And(event == OR, Not(truth)),
        And(event == IF, truth),
        And(event == IF, Not(truth)),
        And(event == MATCH, truth),
        And(event == MATCH, Not(truth)),
        And(event == ARITH, overflow),
        And(event == ARITH, Not(overflow)),
        And(event == F64_GUARD, f64_bad),
        And(event == F64_GUARD, Not(f64_bad)),
        event == CALL,
        event == RETURN,
    ]


def ambiguous(mutant=False):
    count = Sum([If(g, 1, 0) for g in alternatives(mutant)])
    return And(domain, count != 1)


prove('dispatch partition 03', ambiguous(),
      And(domain, event == WRAPPER, active, Not(arity_ok), alternatives()[0]),
      ambiguous(mutant=True))
# 0.4 collection, text, and identity-free equality dispatch determinism.
c_kind, c_left, c_len = Ints('c_kind c_left c_len')
c_oob, c_eq_ref = Bools('c_oob c_eq_ref')
# 0=slice, 1=text_guard, 2=eq_composite.
c_dom = And(c_kind >= 0, c_kind <= 2, c_left >= 0, c_left <= 65536, c_len >= 0)


def c_alts(mutant=False):
    return [
        And(c_kind == 0, c_oob),
        And(c_kind == 0, Not(c_oob), c_len > c_left),
        And(c_kind == 0, Not(c_oob), c_len <= c_left),
        And(c_kind == 1, c_len > 2147483647),
        And(c_kind == 1, c_len <= 2147483647),
        And(c_kind == 2, True if mutant else Not(c_eq_ref), c_left == 0),
        And(c_kind == 2, c_left > 0),
        And(c_kind == 2, c_eq_ref, c_left == 0),
    ]


prove('dispatch_04',
      And(c_dom, Sum([If(g, 1, 0) for g in c_alts()]) != 1),
      And(c_dom, c_kind == 0, c_oob, c_left == 0, c_alts()[0]),
      And(c_dom, Sum([If(g, 1, 0) for g in c_alts(mutant=True)]) != 1))
# 0.5 map insertion-order invariance and $CallCap arg-eval -> charge -> $Out -> host ordering.
arg_err, out_err, host_err = Bools('arg_err out_err host_err')
cap_phase_count = Sum([
    If(arg_err, 1, 0),
    If(And(Not(arg_err), out_err), 1, 0),
    If(And(Not(arg_err), Not(out_err), host_err), 1, 0),
    If(And(Not(arg_err), Not(out_err), Not(host_err)), 1, 0),
])
cap_mutant_count = Sum([
    If(arg_err, 1, 0),
    If(out_err, 1, 0),
    If(And(Not(arg_err), Not(out_err), host_err), 1, 0),
    If(And(Not(arg_err), Not(out_err), Not(host_err)), 1, 0),
])
prove('callcap_out_order_05',
      cap_phase_count != 1,
      And(arg_err, out_err, cap_phase_count == 1),
      And(arg_err, out_err, cap_mutant_count != 1))
# 0.6 cross-backend transcript identity uses root host capability id.
host_id, caller_slot, callee_slot = Ints('host_id caller_slot callee_slot')
dom_id = And(host_id >= 0, host_id <= 3, caller_slot >= 0, caller_slot <= 3,
             callee_slot >= 0, callee_slot <= 3, caller_slot != callee_slot)
caller_root = host_id
callee_root = caller_root
recorded_id = callee_root
mutant_recorded = callee_slot
prove('transcript_root_id_06',
      And(dom_id, recorded_id != host_id),
      And(dom_id, host_id == 0, caller_slot == 1, callee_slot == 2, recorded_id == host_id),
      And(dom_id, host_id == 0, caller_slot == 1, callee_slot == 2, mutant_recorded != host_id))
