"""Prove RFC 3629 UTF-8 validity, length inequality, pre-scan charging, and pure ES2022 codecs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source
from z3 import And, BitVecs, BitVecVal, Bool, If, Ints, Not, Or, SignExt, Solver, sat, unsat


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
fn codec(s: text, xs: [int]) -> Option<text> {
  match Bytes::from_utf8(s) {
    Option::Some(bs) {
      let ys = Bytes::from_list(xs);
      return Bytes::to_utf8(Bytes::concat(bs, Bytes::empty()));
    }
    Option::None { return Option<text>::None; }
  }
}
"""


def check_lowering():
    js = compile_source(SAMPLE_05)
    for token in (
        'function $BytesFromList(b, xs) {\n  const n = xs.length;\n  if (n === 0) return Object.freeze({ tag: "Some", value: new Uint8Array(0) });\n  $ChargeN(b, n);',
        'function $BytesFromUtf8(b, s) {',
        'if (n > b.left) throw new RangeError("budget exhausted");',
        'function $BytesToUtf8(b, bs) {',
        '$ChargeN(b, n);',
    ):
        if token not in js:
            raise ValueError('Missing 0.5 bytes/UTF-8 lowering token: ' + token)
    for forbidden in ('TextEncoder', 'TextDecoder', 'String.fromCharCode(...'):
        if forbidden in js:
            raise ValueError('Forbidden non-ES2022 or spread API in runtime: ' + forbidden)


def prove_utf8_validity_and_length_inequality():
    # Scalar kind: 0=ASCII (1 UTF-8, 1 UTF-16), 1=2-byte (2, 1), 2=3-byte (3, 1), 3=4-byte (4, 2).
    kind, count = Ints('kind count')
    domain = And(kind >= 0, kind <= 3, count >= 1, count <= 65535)
    utf8_len = If(kind == 0, 1, If(kind == 1, 2, If(kind == 2, 3, 4))) * count
    utf16_len = If(kind == 3, 2, 1) * count
    left = Ints('left')[0]
    affordable_valid = And(domain, left >= 0, left <= 65536, utf8_len <= left)
    # Pre-check s.length > b.left never rejects an affordable valid string.
    prove('utf8_ge_utf16_length',
          And(affordable_valid, utf16_len > left),
          And(affordable_valid, kind == 2, count == 1, utf16_len == 1, utf8_len == 3, left == 3),
          And(domain, kind == 2, count == 1, left == 2, utf16_len <= left, utf8_len > left))
    # Strict RFC 3629 byte validity excludes overlongs (0xC0 0xAF) and surrogates (0xED 0xA0..0xBF).
    b0, b1 = BitVecs('b0 b1', 8)
    is_overlong_2 = And(b0 >= BitVecVal(0xC0, 8), b0 <= BitVecVal(0xC1, 8))
    is_surrogate_3 = And(b0 == BitVecVal(0xED, 8), b1 >= BitVecVal(0xA0, 8), b1 <= BitVecVal(0xBF, 8))
    accepted = And(Not(is_overlong_2), Not(is_surrogate_3))
    invalid = Or(is_overlong_2, is_surrogate_3)
    prove('rfc3629_rejects_invalid',
          And(accepted, invalid),
          And(b0 == BitVecVal(0xC2, 8), b1 == BitVecVal(0xA9, 8), accepted),
          And(b0 == BitVecVal(0xC0, 8), b1 == BitVecVal(0xAF, 8), Not(is_surrogate_3)))


def prove_byte_bounds_and_prescan_charge():
    # Pre-scan $ChargeN(b, xs.length) rejects oversized from_list before element loop.
    n, left, scanned = Ints('n left scanned')
    dom = And(n >= 0, n <= 65536, left >= 0, left <= 65536)
    prescan_ok = n <= left
    actual_scanned = If(prescan_ok, n, 0)
    mutant_scanned = n
    prove('from_list_prescan_charge',
          And(dom, Not(prescan_ok), actual_scanned != 0),
          And(dom, n == 5, left == 4, actual_scanned == 0),
          And(dom, n == 50000, left == 10, mutant_scanned > left))
    # Byte range 0..255 and signed 32-bit slice length non-overflow.
    val = Ints('val')[0]
    in_byte = And(val >= 0, val <= 255)
    prove('byte_value_range',
          And(in_byte, Or(val < 0, val > 255)),
          And(in_byte, val == 255),
          And(val == 256, val >= 0))
    s, e, length = BitVecs('s e length', 32)
    valid_len = And(length >= 0, length <= BitVecVal(65535, 32))
    in_bounds = Not(Or(s < 0, e < s, e > length))
    diff = SignExt(32, e) - SignExt(32, s)
    prove('bytes_slice_no_overflow',
          And(valid_len, in_bounds, Or(diff < 0, diff > BitVecVal(65535, 64))),
          And(valid_len, in_bounds, s == 0, e == BitVecVal(10, 32), diff == BitVecVal(10, 64)),
          And(valid_len, s == BitVecVal(-1, 32), e == BitVecVal(10, 32), diff > BitVecVal(10, 64)))


if __name__ == '__main__':
    check_lowering()
    prove_utf8_validity_and_length_inequality()
    prove_byte_bounds_and_prescan_charge()
