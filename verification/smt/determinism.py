"""Prove total, single-valued control decisions for a scheduled event."""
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

event, left, value = Ints('event left value')
truth, data = Bools('truth data')
ENTRY, ITER, COPY, AND, OR, IF, ARITH, CALL, RETURN = range(9)
domain = And(event >= ENTRY, event <= RETURN, left >= 0, left <= 65536)
charged = Or(event == ENTRY, event == ITER, event == COPY)
overflow = Or(value < -2147483648, value > 2147483647)


def alternatives(mutant=False):
    # Each guard denotes a distinct control action with fixed state updates.
    return [
        And(charged, left == 0),                         # budget trap
        And(Or(event == ENTRY, event == ITER), left > 0),
        And(event == COPY, left > 0, data),              # append
        And(event == COPY, left > 0, Not(data)),         # input error
        And(event == AND, Not(truth)),                   # skip right
        And(event == AND, truth),
        And(event == OR, truth),
        And(event == OR, True if mutant else Not(truth)),
        And(event == IF, truth),
        And(event == IF, Not(truth)),
        And(event == ARITH, overflow),
        And(event == ARITH, Not(overflow)),
        event == CALL,                                   # enter resolved callee
        event == RETURN,
    ]


def ambiguous(mutant=False):
    count = Sum([If(g, 1, 0) for g in alternatives(mutant)])
    return And(domain, count != 1)


prove('dispatch partition', ambiguous(),
      And(domain, event == COPY, data, left == 1, alternatives()[2]),
      ambiguous(mutant=True))
