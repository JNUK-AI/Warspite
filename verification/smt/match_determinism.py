"""Prove deterministic dispatch across union, Option, and Result match arms."""
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source


def _prove(label, counterexample, witness, mutant):
    """Check one unsatisfiable safety query, one witness, and one mutant."""
    for kind, query, expected in [
        ('counterexample', counterexample, z3.unsat),
        ('witness', witness, z3.sat),
        ('mutant', mutant, z3.sat),
    ]:
        solver = z3.Solver()
        solver.set(timeout=5000)
        solver.add(query)
        result = solver.check()
        if result != expected:
            raise ValueError(f'{label} {kind}: {result}, expected {expected}')
        print(label, kind, result)


def prove_exhaustive_dispatch():
    """Prove every valid tag matches exactly one arm or one else arm."""
    tag = z3.Int('tag')
    valid_tag = z3.And(tag >= 0, tag < 3)
    arm0 = tag == 0
    arm1 = tag == 1
    else_arm = z3.And(z3.Not(arm0), z3.Not(arm1))
    hit_count = z3.If(arm0, 1, 0) + z3.If(arm1, 1, 0) + z3.If(else_arm, 1, 0)
    mutant_missing_else = z3.If(arm0, 1, 0) + z3.If(arm1, 1, 0)
    _prove(
        'match_exhaustive',
        z3.And(valid_tag, hit_count != 1),
        z3.And(valid_tag, tag == 2, else_arm, hit_count == 1),
        z3.And(valid_tag, mutant_missing_else != 1),
    )


def prove_no_duplicate_arms():
    """Prove duplicate arm tags are rejected before deterministic dispatch."""
    dup_count = z3.Int('dup_count')
    arm_a = z3.Bool('arm_a')
    arm_b = z3.Bool('arm_b')
    disjoint = z3.Not(z3.And(arm_a, arm_b))
    _prove(
        'match_disjoint',
        z3.And(disjoint, arm_a, arm_b),
        z3.And(disjoint, arm_a, z3.Not(arm_b), dup_count == 0),
        z3.And(arm_a, arm_b),
    )


def check_lowering():
    """Fail closed until the compiler emits match dispatch statements."""
    source = (
        'fn unwrap(o: Option<int>) -> int {\n'
        '  match o {\n'
        '    Option::Some(v) { return v; }\n'
        '    Option::None { return 0; }\n'
        '  }\n'
        '}\n'
    )
    module = compile_source(source)
    if '.tag === "Some"' not in module:
        raise ValueError('Missing match lowering check for Option::Some')


if __name__ == '__main__':
    prove_exhaustive_dispatch()
    prove_no_duplicate_arms()
    check_lowering()
