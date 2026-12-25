"""Call resolution with an empty host authority set."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source, Invalid
from z3 import And, BitVec, BitVecVal, Ints, Not, Or

require('function $helper(b, _x)')
require('return $helper(b, _x);')
require('if (!d || !Object.hasOwn(d, "value")) throw new TypeError')
try:
    compile_source('fn visit() -> int { return host(); }')
except Invalid as error:
    if 'unknown or forward call' not in str(error):
        raise
else:
    raise ValueError('Unresolved call reached the backend')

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
