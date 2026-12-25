"""Check the emitted interval against signed narrowing and extension."""
import re
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source

module = compile_source('fn identity(x: int) -> int { return x; }')
guard = re.search(
    r'function \$int\(x\) \{\s*if \(!Number\.isInteger\(x\) \|\| x < (-?\d+) \|\| x > (-?\d+)\)'
    r'\s*throw new RangeError\("int out of range"\);\s*return x === 0 \? 0 : x;\s*\}',
    module,
)
if not guard:
    raise ValueError('Review the proof after changing the emitted integer guard')
lo, hi = map(int, guard.groups())
if max(abs(lo), abs(hi)) >= 2**53:
    raise ValueError('Guard constants must be exact JavaScript integers')

x = z3.BitVec('x', 64)
fits = z3.SignExt(32, z3.Extract(31, 0, x)) == x
accepted = z3.And(x >= lo, x <= hi)
relaxed = z3.And(x >= lo, x <= hi + 1)
for name, condition, expected in [
    ('counterexample', accepted != fits, z3.unsat),
    ('witness', z3.And(accepted, fits), z3.sat),
    ('mutant', z3.And(relaxed, z3.Not(fits)), z3.sat),
]:
    solver = z3.Solver()
    solver.add(condition)
    result = solver.check()
    if result != expected:
        raise ValueError(f'{name} returned {result}, expected {expected}')
    print(name, result)
