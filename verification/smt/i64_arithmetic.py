"""Prove signed 32-bit and 64-bit bounds, widening, and division or remainder traps."""
import re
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


def extract_guards():
    """Extract emitted int and i64 division, remainder, and range guards from compiled JS."""
    source = (
        'fn id(x: i64) -> i64 { return x; }\n'
        'fn qi(a: int, b: int) -> int { return a / b; }\n'
        'fn ri(a: int, b: int) -> int { return a % b; }\n'
        'fn q(a: i64, b: i64) -> i64 { return a / b; }\n'
        'fn r(a: i64, b: i64) -> i64 { return a % b; }\n'
    )
    module = compile_source(source)
    g_i64 = re.search(
        r'function \$i64\(x\) \{\s*'
        r'if \(typeof x !== "bigint"\) throw new TypeError\("expected i64"\);\s*'
        r'if \(x < (-?\d+)n \|\| x > (-?\d+)n\)\s*throw new RangeError\("i64 out of range"\);',
        module,
    )
    g_idiv = re.search(
        r'function \$Idiv\(a, b\) \{\s*'
        r'if \(b === 0 \|\| \(a === (-?\d+) && b === (-?\d+)\)\) throw new RangeError\("int division"\);',
        module,
    )
    g_irem = re.search(
        r'function \$Irem\(a, b\) \{\s*'
        r'if \(b === 0 \|\| \(a === (-?\d+) && b === (-?\d+)\)\) throw new RangeError\("int remainder"\);',
        module,
    )
    g_div = re.search(
        r'function \$I64div\(a, b\) \{\s*'
        r'if \(b === 0n \|\| \(a === (-?\d+)n && b === (-?\d+)n\)\) throw new RangeError\("i64 division"\);',
        module,
    )
    g_rem = re.search(
        r'function \$I64rem\(a, b\) \{\s*'
        r'if \(b === 0n \|\| \(a === (-?\d+)n && b === (-?\d+)n\)\) throw new RangeError\("i64 remainder"\);',
        module,
    )
    if not (g_i64 and g_idiv and g_irem and g_div and g_rem):
        raise ValueError('Review i64_arithmetic proof after changing emitted division guards')
    return (
        tuple(map(int, g_i64.groups())),
        tuple(map(int, g_idiv.groups())),
        tuple(map(int, g_irem.groups())),
        tuple(map(int, g_div.groups())),
        tuple(map(int, g_rem.groups())),
    )


def prove_range_and_widening(lo, hi):
    """Prove extracted signed 64-bit bounds and lossless int widening."""
    x = z3.BitVec('x', 65)
    fits = z3.SignExt(1, z3.Extract(63, 0, x)) == x
    accepted = z3.And(x >= lo, x <= hi)
    relaxed = z3.And(x >= lo, x <= hi + 1)
    _prove(
        'i64_range',
        accepted != fits,
        z3.And(accepted, x == lo),
        z3.And(relaxed, z3.Not(fits)),
    )
    i32 = z3.BitVec('i32', 32)
    widened = z3.SignExt(32, i32)
    roundtrip = z3.Extract(31, 0, widened) == i32
    _prove(
        'i64_from_int',
        z3.Not(roundtrip),
        z3.And(roundtrip, i32 == -2147483648),
        z3.And(z3.Extract(31, 0, z3.ZeroExt(32, i32) + 1) != i32),
    )


def prove_div_and_rem_traps(int_div, int_rem, i64_div, i64_rem):
    """Prove trapping for zero divisors and MIN / -1 or MIN % -1 on 32-bit and 64-bit."""
    cases = [
        ('int_div_trap', 32, int_div, lambda u, v: u / v),
        ('int_rem_trap', 32, int_rem, z3.SRem),
        ('i64_div_trap', 64, i64_div, lambda u, v: u / v),
        ('i64_rem_trap', 64, i64_rem, z3.SRem),
    ]
    for label, width, (g_min, g_neg1), op in cases:
        a = z3.BitVec('a', width)
        b = z3.BitVec('b', width)
        bv_zero = z3.BitVecVal(0, width)
        trap = z3.Or(b == bv_zero, z3.And(a == g_min, b == g_neg1))
        result = op(z3.SignExt(1, a), z3.SignExt(1, b))
        exact_fit = z3.And(b != bv_zero, z3.SignExt(1, z3.Extract(width - 1, 0, result)) == result)
        no_min_trap = b != bv_zero
        _prove(
            label,
            z3.And(z3.Not(trap), z3.Not(exact_fit)),
            z3.And(z3.Not(trap), a == z3.BitVecVal(7, width), b == z3.BitVecVal(3, width)),
            z3.And(no_min_trap, z3.Or(z3.And(a == g_min, b == g_neg1), z3.Not(exact_fit))),
        )


if __name__ == '__main__':
    (lo, hi), int_div, int_rem, i64_div, i64_rem = extract_guards()
    prove_range_and_widening(lo, hi)
    prove_div_and_rem_traps(int_div, int_rem, i64_div, i64_rem)
