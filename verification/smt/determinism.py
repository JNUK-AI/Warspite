"""Prove total, single-valued control decisions for all Warspite 0.2 scheduled events."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source
from z3 import And, Bools, If, Ints, Not, Or, Sum

require('if (b.left === 0) throw new RangeError("budget exhausted");')
logic = compile_source('fn choose(a: bool, b: bool) -> bool { return a || a && b; }')
if 'return (_a || (_a && _b));' not in logic:
    raise ValueError('Review short-circuit lowering')

mod02 = compile_source("""
fn eval(o: Option<int>, a: f64, b: f64) -> bool {
  match o {
    Option::Some(v) { return F64::near(a, b, 1.0); }
    Option::None { return false; }
  }
}
""")
for token in ('const $M0 = _o;', 'if ($M0.tag === "Some") {', '$Near(', '$CheckUnion('):
    if token not in mod02:
        raise ValueError('Missing 0.2 determinism lowering token: ' + token)

event, left, value = Ints('event left value')
truth, shape_ok, data, f64_bad = Bools('truth shape_ok data f64_bad')
(ENTRY, ITER, ARRAY_ELEM, RECORD_FIELD, UNION_TAG,
 AND, OR, IF, MATCH, ARITH, F64_GUARD, CALL, RETURN) = range(13)
domain = And(event >= ENTRY, event <= RETURN, left >= 0, left <= 65536)
comp_event = Or(event == ARRAY_ELEM, event == RECORD_FIELD, event == UNION_TAG)
entry_iter = Or(event == ENTRY, event == ITER)
overflow = Or(value < -2147483648, value > 2147483647)


def alternatives(mutant=False):
    # Each guard denotes one distinct control action with fixed state updates.
    return [
        And(entry_iter, left == 0),                      # budget trap on entry/loop
        And(entry_iter, left > 0),                       # proceed with entry/loop
        And(comp_event, Not(shape_ok)),                  # pre-charge TypeError even at budget 0
        And(comp_event, shape_ok, left == 0),            # budget trap after shape check
        And(comp_event, shape_ok, left > 0, data),       # copy validated node/element/field
        And(comp_event, shape_ok, left > 0, Not(data)),  # post-charge boundary error
        And(event == AND, Not(truth)),                   # skip right
        And(event == AND, truth),
        And(event == OR, truth),
        And(event == OR, True if mutant else Not(truth)),
        And(event == IF, truth),
        And(event == IF, Not(truth)),
        And(event == MATCH, truth),                      # explicit variant arm
        And(event == MATCH, Not(truth)),                 # remaining arm or else
        And(event == ARITH, overflow),
        And(event == ARITH, Not(overflow)),
        And(event == F64_GUARD, f64_bad),                # NaN/Inf/negative tolerance trap
        And(event == F64_GUARD, Not(f64_bad)),           # canonical finite result
        event == CALL,                                   # enter resolved callee
        event == RETURN,
    ]


def ambiguous(mutant=False):
    count = Sum([If(g, 1, 0) for g in alternatives(mutant)])
    return And(domain, count != 1)


prove('dispatch partition 02', ambiguous(),
      And(domain, event == RECORD_FIELD, Not(shape_ok), left == 0, alternatives()[2]),
      ambiguous(mutant=True))
