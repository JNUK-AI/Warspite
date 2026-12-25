"""Require a sound invariant, a reachable example and a detectable fault."""
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.driver import compile_source

# Fail closed on changes to the representative lowering used by these models.
sample = compile_source("""
fn helper(x: int) -> int { return x; }
fn visit(xs: [int]) -> int {
  for x in xs { return helper(x); }
  return 0;
}
""")


def require(fragment):
    if fragment not in sample:
        raise ValueError('Revisit lowering assumption: ' + fragment)


def prove(label, counterexample, witness, mutant):
    for kind, query, expected in [('counterexample', counterexample, z3.unsat),
                                  ('witness', witness, z3.sat),
                                  ('mutant', mutant, z3.sat)]:
        solver = z3.Solver()
        solver.set(timeout=5000)
        solver.add(query)
        result = solver.check()
        if result != expected:
            raise ValueError(f'{label} {kind}: {result}, expected {expected}')
        print(label, kind, result)
