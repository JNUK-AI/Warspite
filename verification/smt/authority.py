"""Call resolution for module functions and pure intrinsics with empty host authority."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source, Invalid
from z3 import And, BitVec, BitVecVal, Ints, Not, Or

require('function $helper(b, _x)')
require('return $helper(b, _x);')
require('if (!d || !Object.hasOwn(d, "value")) throw new TypeError')
for bad in (
    'fn visit() -> int { return host(); }',
    'fn visit() -> f64 { return F64::bogus(1.0); }',
    'fn visit() -> int { return Host::call(); }',
):
    try:
        compile_source(bad)
    except Invalid as error:
        if not str(error):
            raise
    else:
        raise ValueError('Unresolved call reached the backend: ' + bad)

pure = compile_source('fn mag(x: f64) -> f64 { return F64::abs(x); }')
if 'return $f64(Math.abs(_x));' not in pure:
    raise ValueError('Unexpected pure intrinsic lowering')

# -1 denotes a missing entry. Non-negative indices name module functions.
target, caller = Ints('target caller')
request = BitVec('request', 32)
grants = BitVecVal(0, 32)
local = And(target >= 0, target < caller)
permitted = And(request != 0, request & ~grants == 0)
host = And(target == -1, permitted)
domain = And(caller >= 0, target >= -1)
unsafe = Or(host, And(local, Or(target < 0, target >= caller)))
prove('closed dispatch', And(domain, unsafe),
      And(domain, local, request != 0, Not(host)),
      And(domain, target == -1, request != 0, request & ~grants != 0))
