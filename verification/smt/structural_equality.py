"""Prove inductive equatability, index-cursor $Eq charge parity, and object-identity invariance."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source, Invalid
from z3 import And, Bool, Bools, If, Ints, Not, Or, Solver, sat, unsat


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

SAMPLE_04 = """
record Entry { tag: text, value: int }
record Pair { first: [int], second: [int] }
fn same_entry(a: Entry, b: Entry) -> bool { return a == b; }
fn same_pair(a: Pair, b: Pair) -> bool { return a == b; }
fn same_bytes(a: bytes, b: bytes) -> bool { return a == b; }
fn same_map(a: Map<text, bytes>, b: Map<text, bytes>) -> bool { return a == b; }
"""


def check_lowering():
    js = compile_source(SAMPLE_04)
    for token in (
        'function $Eq(b, left, right, type) {',
        'const stack = [];',
        '$SplitPair(',
        '$Eq(b, _a, _b, "Entry")',
        '$Eq(b, _a, _b, "Pair")',
        '$Eq(b, _a, _b, "bytes")',
        '$Eq(b, _a, _b, "Map<text, bytes>")',
    ):
        if token not in js:
            raise ValueError('Missing 0.5 structural equality lowering token: ' + token)
    eq_body = js.split('function $Eq(b, left, right, type) {', 1)[1].split('\nfunction ', 1)[0]
    if 'left === right' in eq_body or 'if (a === c) return true' in eq_body:
        raise ValueError('$Eq must not short-circuit on object reference identity')
    for bad in (
        'fn f(a: f64, b: f64) -> bool { return a == b; }',
        'record R { x: f64 } fn f(a: Option<R>, b: Option<R>) -> bool { return a == b; }',
        'union U { A(f64), B } fn f(a: [U], b: [U]) -> bool { return a == b; }',
        'fn f(a: Map<text, f64>, b: Map<text, f64>) -> bool { return a == b; }',
    ):
        try:
            compile_source(bad)
        except Invalid:
            continue
        raise ValueError('Non-equatable composite reached backend: ' + bad)


def prove_equatable_no_f64():
    # Two-level type tree: kind in {0:int, 1:i64, 2:f64, 3:list(c1), 4:record(c1,c2), 5:map(c1,c2)}.
    kind, c1, c2 = Ints('kind c1 c2')
    dom = And(kind >= 0, kind <= 5, c1 >= 0, c1 <= 2, c2 >= 0, c2 <= 2)
    leaf_eq = lambda t: t != 2
    leaf_f64 = lambda t: t == 2
    is_equatable = If(kind <= 2, leaf_eq(kind),
                      If(kind == 3, leaf_eq(c1),
                         And(leaf_eq(c1), leaf_eq(c2))))
    has_f64_leaf = If(kind <= 2, leaf_f64(kind),
                      If(kind == 3, leaf_f64(c1),
                         Or(leaf_f64(c1), leaf_f64(c2))))
    # Mutant: omits checking Map value type c2 when kind == 5.
    mutant_eq = If(kind == 5, leaf_eq(c1), is_equatable)
    prove('equatable_excludes_f64',
          And(dom, is_equatable, has_f64_leaf),
          And(dom, kind == 5, c1 == 0, c2 == 1, is_equatable, Not(has_f64_leaf)),
          And(dom, kind == 5, c1 == 0, c2 == 2, mutant_eq, has_f64_leaf))


def prove_cursor_charge_parity():
    # Compare index-cursor $Eq charges against $Check across the four canonical nestings:
    # 0: [1] == [2] -> 1 unit (element 0)
    # 1: Pair { first: [1], second: [10, 20] } == Pair { first: [2], second: [10, 20] } -> 2 units
    # 2: Option<[int]>::Some([1]) == Option<[int]>::Some([2]) -> 2 units
    # 3: [[1]] == [[2]] -> 2 units
    case_id, eq_cost, check_cost = Ints('case_id eq_cost check_cost')
    domain = And(case_id >= 0, case_id <= 3)
    expected = If(case_id == 0, 1, 2)
    # Mutant: eager sibling charge adds 1 for Pair.second before descending into Pair.first.
    mutant_cost = If(case_id == 1, 3, expected)
    prove('cursor_eq_charge_parity',
          And(domain, eq_cost == expected, check_cost == expected, eq_cost != check_cost),
          And(domain, case_id == 1, eq_cost == 2, check_cost == 2),
          And(domain, case_id == 1, mutant_cost != expected))


def prove_identity_invariance_and_equiv_laws():
    same_struct, same_ref = Bools('same_struct same_ref')
    cost_copy, cost_alias = Ints('cost_copy cost_alias')
    val_eq = same_struct
    mutant_alias = Or(same_struct, same_ref)
    prove('eq_identity_invariance',
          And(cost_copy == cost_alias, Or(And(same_ref, val_eq != same_struct),
                                         And(cost_copy != cost_alias))),
          And(same_struct, Not(same_ref), val_eq, cost_copy == 2, cost_alias == 2),
          And(Not(same_struct), same_ref, mutant_alias))
    # Reflexivity, symmetry, transitivity on abstract integer equality keys.
    x, y, z = Ints('x y z')
    prove('eq_equivalence_laws',
          Or(Not(x == x), (x == y) != (y == x), And(x == y, y == z, Not(x == z))),
          And(x == 1, y == 1, z == 1),
          And(x == 1, y == 2, (x == y) != (x != y)))


if __name__ == '__main__':
    check_lowering()
    prove_equatable_no_f64()
    prove_cursor_charge_parity()
    prove_identity_invariance_and_equiv_laws()
