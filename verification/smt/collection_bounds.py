"""Prove non-mutating bulk budget charges, text length bounds, and zero-unit slice checks."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source
from z3 import And, BitVec, BitVecs, BitVecVal, Bool, If, Ints, Not, Or, SignExt, Solver, sat, unsat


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
fn work(s: text, xs: [int]) -> Option<[int]> {
  let t = Text::concat(s, "!");
  let ys = List::push(xs, Text::len(t));
  return List::slice(ys, 0, List::len(ys));
}
"""


def check_lowering():
    js = compile_source(SAMPLE_04)
    for token in (
        'function $text(x) {',
        'if (x.length > 2147483647) throw new RangeError("text out of range");',
        'if (type === "text") return $text(x);',
        'function $ChargeN(b, n) {\n  if (n > b.left) throw new RangeError("budget exhausted");\n  b.left -= n;\n}',
        'function $ListSlice(b, xs, s, e) {',
        'function $TextSlice(b, s, a, e) {',
    ):
        if token not in js:
            raise ValueError('Missing 0.4 collection bounds lowering token: ' + token)
    if 'b.left = 0;' in js:
        raise ValueError('$ChargeN must not mutate b.left on trap')


def prove_charge_n_conservation():
    # Non-mutating $ChargeN(b, n): refuse when n > left without altering left or used.
    left, used, n = Ints('left used n')
    domain = And(left >= 0, left <= 65536, used >= 0, left + used == 65536, n >= 0, n <= 4294967294)

    def step(check_bulk, mutate_on_trap):
        allowed = (n <= left) if check_bulk else (left > 0)
        new_left = If(allowed, left - n, If(mutate_on_trap, 0, left))
        new_used = If(allowed, used + n, used)
        return new_left, new_used

    ok_left, ok_used = step(True, False)
    bad_underflow_left, _ = step(False, False)
    bad_mut_left, bad_mut_used = step(True, True)
    inv_ok = And(ok_left >= 0, ok_used >= 0, ok_left + ok_used == 65536, ok_used <= 65536)
    prove('charge_n_conservation',
          And(domain, Not(inv_ok)),
          And(domain, left == 10, used == 65526, n == 20, ok_left == 10, ok_used == 65526),
          And(domain, left == 10, used == 65526, n == 20, bad_underflow_left < 0))
    prove('charge_n_no_trap_mutation',
          And(domain, n > left, Or(ok_left != left, ok_used != used)),
          And(domain, left == 10, used == 65526, n == 11, ok_left == 10, ok_used == 65526),
          And(domain, left == 10, used == 65526, n == 11, bad_mut_left + bad_mut_used != 65536))


def prove_text_sum_and_slice_bounds():
    # Binary64 exactness: 2147483647 + 2147483647 = 4294967294 < 2^53 - 1.
    a_len, c_len = Ints('a_len c_len')
    max_text = 2147483647
    max_exact = 9007199254740991
    dom = And(a_len >= 0, a_len <= max_text, c_len >= 0, c_len <= max_text)
    prove('text_concat_exact_sum',
          And(dom, a_len + c_len > max_exact),
          And(dom, a_len == max_text, c_len == max_text, a_len + c_len == 4294967294),
          And(a_len >= 0, c_len >= 0, a_len == max_exact, c_len == 1, a_len + c_len > max_exact))
    # Signed 32-bit slice length non-overflow: !(s < 0 || e < s || e > len) => 0 <= e - s <= 2147483647.
    s, e, length = BitVecs('s e length', 32)
    valid_len = And(length >= 0, length <= BitVecVal(max_text, 32))
    in_bounds = Not(Or(s < 0, e < s, e > length))
    exact_diff = SignExt(32, e) - SignExt(32, s)
    prove('slice_length_no_overflow',
          And(valid_len, in_bounds, Or(exact_diff < 0, exact_diff > BitVecVal(max_text, 64))),
          And(valid_len, in_bounds, s == 0, e == BitVecVal(max_text, 32), exact_diff == BitVecVal(max_text, 64)),
          And(valid_len, s == BitVecVal(-1, 32), e == BitVecVal(max_text, 32), exact_diff > BitVecVal(max_text, 64)))
    # Out-of-bounds slice returns None at 0 budget even when left == 0.
    left = Ints('left')[0]
    oob = Bool('oob')
    oob_charge = If(oob, 0, 1)
    mutant_charge = If(oob, 1, 1)
    prove('zero_unit_oob_slice',
          And(left == 0, oob, oob_charge != 0),
          And(left == 0, oob, oob_charge == 0),
          And(left == 0, oob, mutant_charge > left))


if __name__ == '__main__':
    check_lowering()
    prove_charge_n_conservation()
    prove_text_sum_and_slice_bounds()
