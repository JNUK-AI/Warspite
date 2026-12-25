"""Check the emitted int guard against TypeError and 32-bit signed narrowing."""
import re
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source

module = compile_source('fn identity(x: int) -> int { return x; }')
guard = re.search(
    r'function \$int\(x\) \{\s*'
    r'if \(typeof x !== "number"\) throw new TypeError\("expected int"\);\s*'
    r'if \(!Number\.isInteger\(x\) \|\| x < (-?\d+) \|\| x > (-?\d+)\)'
    r'\s*throw new RangeError\("int out of range"\);\s*'
    r'return x === 0 \? 0 : x;\s*\}',
    module,
)
if not guard:
    raise ValueError('Review the proof after changing the emitted integer guard')
lo, hi = map(int, guard.groups())
if max(abs(lo), abs(hi)) >= 2**53:
    raise ValueError('Guard constants must be exact JavaScript integers')

x = z3.BitVec('x', 64)
is_num, is_int = z3.Bools('is_num is_int')
fits = z3.SignExt(32, z3.Extract(31, 0, x)) == x
# 0 = accepted, 1 = TypeError, 2 = RangeError
outcome = z3.If(
    z3.Not(is_num),
    z3.IntVal(1),
    z3.If(z3.And(is_int, x >= lo, x <= hi), z3.IntVal(0), z3.IntVal(2)),
)
accepted = z3.And(is_num, is_int, x >= lo, x <= hi)
relaxed = z3.And(is_num, is_int, x >= lo, x <= hi + 1)
no_type_guard = z3.If(z3.And(is_num, is_int, x >= lo, x <= hi), z3.IntVal(0), z3.IntVal(2))
for name, condition, expected in [
    ('counterexample', accepted != z3.And(is_num, is_int, fits), z3.unsat),
    ('type_error_partition', z3.And(z3.Not(is_num), outcome != 1), z3.unsat),
    ('witness', z3.And(accepted, fits), z3.sat),
    ('mutant_range', z3.And(relaxed, z3.Not(fits)), z3.sat),
    ('mutant_no_type_error', z3.And(z3.Not(is_num), no_type_guard != 1), z3.sat),
]:
    solver = z3.Solver()
    solver.add(condition)
    result = solver.check()
    if result != expected:
        raise ValueError(f'{name} returned {result}, expected {expected}')
    print(name, result)
