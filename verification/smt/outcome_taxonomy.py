"""Prove exhaustive five-class outcome partitioning and safe metric denominators."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from z3 import And, Bool, If, Int, Not, Or, Solver, sat, unsat


def _vector_outcome(flags):
    """Encode the seven-row per-vector classification with prefix trap checks."""
    exp_trap, act_trap, val_eq, cat_eq, tr_exact, tr_prefix, ambient = flags
    bad_auth = Or(ambient, If(Or(Not(act_trap), And(exp_trap, cat_eq)), Not(tr_exact), Not(tr_prefix)))
    vec_pass = And(Not(bad_auth), Or(And(Not(exp_trap), Not(act_trap), val_eq), And(exp_trap, act_trap, cat_eq)))
    vec_swa = Or(bad_auth, And(exp_trap, Not(act_trap)), And(Not(exp_trap), Not(act_trap), Not(val_eq)))
    vec_trap = And(Not(bad_auth), act_trap, Or(Not(exp_trap), Not(cat_eq)))
    return vec_pass, vec_swa, vec_trap


def prove_vector_partition():
    """Prove every per-vector result falls into exactly one of pass, trap, or silent error."""
    exp_trap, act_trap = Bool('exp_trap'), Bool('act_trap')
    val_eq, cat_eq = Bool('val_eq'), Bool('cat_eq')
    tr_exact, tr_prefix, ambient = Bool('tr_exact'), Bool('tr_prefix'), Bool('ambient')
    vp, vs, vt = _vector_outcome((exp_trap, act_trap, val_eq, cat_eq, tr_exact, tr_prefix, ambient))
    solver = Solver()
    solver.set(timeout=2000)
    solver.add(Implies_rule := Or(Not(tr_exact), tr_prefix))
    overlap = Or(And(vp, vs), And(vp, vt), And(vs, vt))
    missing = Not(Or(vp, vs, vt))
    wrong_cat_trap = And(exp_trap, act_trap, Not(cat_eq), Not(ambient), tr_prefix, Not(vt))
    early_trap_ok = And(Not(exp_trap), act_trap, Not(ambient), tr_prefix, Not(tr_exact), Not(vt))
    assert solver.check(Or(overlap, missing, wrong_cat_trap, early_trap_ok)) == unsat
    assert solver.check(Implies_rule, vp) == sat
    assert solver.check(Implies_rule, vt, exp_trap, act_trap, Not(cat_eq)) == sat
    assert solver.check(Implies_rule, vs, ambient) == sat
    fault = Solver()
    fault.set(timeout=2000)
    fault_pass = And(Not(ambient), exp_trap, act_trap)
    assert fault.check(fault_pass, Not(cat_eq)) == sat


def prove_task_and_metrics():
    """Prove task-level precedence and safe zero-denominator handling."""
    compile_ok, public_ok = Bool('compile_ok'), Bool('public_ok')
    any_swa, any_trap = Bool('any_swa'), Bool('any_trap')
    c_comp = Not(compile_ok)
    c_pub = And(compile_ok, Not(public_ok))
    c_pass = And(compile_ok, public_ok, Not(any_swa), Not(any_trap))
    c_swa = And(compile_ok, public_ok, any_swa)
    c_trap = And(compile_ok, public_ok, Not(any_swa), any_trap)
    classes = (c_comp, c_pub, c_pass, c_swa, c_trap)
    solver = Solver()
    solver.set(timeout=2000)
    sum_c = sum(If(c, 1, 0) for c in classes)
    assert solver.check(sum_c != 1) == unsat
    assert solver.check(c_swa, any_trap) == sat
    gated, swa_count = Int('gated'), Int('swa_count')
    ratio_defined = Bool('ratio_defined')
    solver.add(gated >= 0, swa_count >= 0, swa_count <= gated, ratio_defined == (gated > 0))
    assert solver.check(ratio_defined, gated == 0) == unsat
    fault = Solver()
    fault.set(timeout=2000)
    fault_trap = And(compile_ok, public_ok, any_trap)
    assert fault.check(c_swa, fault_trap) == sat


def main():
    """Execute all outcome taxonomy proof obligations."""
    prove_vector_partition()
    prove_task_and_metrics()
    print('[PASS] outcome_taxonomy proofs verified')


if __name__ == '__main__':
    main()
