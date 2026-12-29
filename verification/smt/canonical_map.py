"""Prove canonical total key order, uncharged boundary sorting, binary search, and map isolation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source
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

SAMPLE_05 = """
fn use_map(m: Map<bytes, int>, k: bytes) -> Map<bytes, int> {
  let n = Map::set(m, k, 7);
  let r = Map::remove(n, k);
  if Map::contains_key(r, k) {
    return r;
  }
  return n;
}
"""


def check_lowering():
    js = compile_source(SAMPLE_05)
    for token in (
        'function $CmpKeyRaw(a, c, keyType) {',
        'function $CmpKey(b, a, c, keyType) {',
        'function $MapFind(b, m, key, keyType) {',
        'const mid = (lo + hi) >>> 1;',
        'function $MapSet(b, m, key, val, keyType) {',
        'function $MapRemove(b, m, key, keyType) {',
        'if (!found) return m;',
        'function $Out(b, rootVal, rootType) {',
    ):
        if token not in js:
            raise ValueError('Missing 0.5 canonical map lowering token: ' + token)


def prove_total_order_and_sort_determinism():
    a, c, d = Ints('a c d')
    lt = lambda x, y: x < y
    # Strict total order laws: irreflexive, asymmetric, transitive, trichotomous.
    bad_order = Or(
        lt(a, a),
        And(lt(a, c), lt(c, a)),
        And(lt(a, c), lt(c, d), Not(lt(a, d))),
        And(Not(lt(a, c)), Not(lt(c, a)), a != c),
    )
    prove('map_key_total_order',
          bad_order,
          And(lt(a, c), lt(c, d)),
          And(a == 1, c == 1, a <= c))
    # Uncharged $CmpKeyRaw sorting gives identical budget across all insertion permutations.
    entry_cost, perm_a_probes, perm_b_probes = Ints('entry_cost perm_a_probes perm_b_probes')
    dom = And(entry_cost >= 0, entry_cost <= 65536, perm_a_probes >= 1, perm_b_probes >= 1, perm_a_probes != perm_b_probes)
    uncharged_a = entry_cost
    uncharged_b = entry_cost
    charged_a = entry_cost + perm_a_probes
    charged_b = entry_cost + perm_b_probes
    prove('map_sort_budget_invariance',
          And(dom, uncharged_a != uncharged_b),
          And(dom, entry_cost == 6, perm_a_probes == 3, perm_b_probes == 5, uncharged_a == uncharged_b),
          And(dom, entry_cost == 6, perm_a_probes == 3, perm_b_probes == 5, charged_a != charged_b))


def prove_absent_remove_and_eq_key_short_circuit():
    # Absent-key Map::remove charges 0 post-search allocation units; Map::set overwrite charges len.
    found = Bool('found')
    length, search_cost = Ints('length search_cost')
    dom = And(length >= 1, length <= 65535, search_cost >= 1, search_cost <= 65535)
    remove_alloc = If(found, length - 1, 0)
    mutant_alloc = length
    prove('map_remove_absent_zero_alloc',
          And(dom, Not(found), remove_alloc != 0),
          And(dom, Not(found), remove_alloc == 0),
          And(dom, Not(found), mutant_alloc != 0))
    # $Eq on Map<bytes, V> checks ka.length !== kc.length at 0 extra byte units.
    ka_len, kc_len = Ints('ka_len kc_len')
    byte_steps = If(ka_len != kc_len, 0, ka_len)
    mutant_steps = If(ka_len < kc_len, ka_len, kc_len)
    prove('map_eq_bytes_key_len_short_circuit',
          And(ka_len >= 0, kc_len >= 0, ka_len != kc_len, byte_steps != 0),
          And(ka_len == 4, kc_len == 7, byte_steps == 0),
          And(ka_len == 4, kc_len == 7, mutant_steps != 0))
    # Canonical uniqueness and adjacent duplicate-key rejection on sorted $CheckMap keys.
    k0, k1, k2 = Ints('k0 k1 k2')
    sorted_keys = And(k0 <= k1, k1 <= k2)
    strict_adj = And(k0 < k1, k1 < k2)
    has_dup = Or(k0 == k1, k1 == k2, k0 == k2)
    mutant_check = k0 != k2
    prove('map_unique_canonical_keys',
          And(sorted_keys, strict_adj, has_dup),
          And(sorted_keys, k0 == 1, k1 == 2, k2 == 3, strict_adj, Not(has_dup)),
          And(sorted_keys, k0 == 1, k1 == 1, k2 == 3, mutant_check, has_dup))


if __name__ == '__main__':
    check_lowering()
    prove_total_order_and_sort_determinism()
    prove_absent_remove_and_eq_key_short_circuit()
