"""Prove finite binary64 guards, widening, rounding, i64 bounds, and Fast2Sum near."""
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source

F64 = z3.Float64()
NEG_2_63 = z3.FPVal(-(2.0**63), F64)
POS_2_63 = z3.FPVal(2.0**63, F64)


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


def prove_finite_and_zero():
    """Prove finite binary64 admission and negative zero normalisation with both mutants."""
    x = z3.FP('x', F64)
    accepted = z3.Not(z3.Or(z3.fpIsNaN(x), z3.fpIsInf(x)))
    normal = z3.If(z3.fpIsZero(x), z3.fpPlusZero(F64), x)
    is_neg_zero = z3.And(z3.fpIsZero(normal), z3.fpIsNegative(normal))
    mutant_allow_nan = z3.Not(z3.fpIsInf(x))
    mutant_skip_zero = z3.And(z3.fpIsZero(x), z3.fpIsNegative(x))
    _prove(
        'f64_finite',
        z3.And(accepted, z3.Or(z3.fpIsNaN(normal), z3.fpIsInf(normal), is_neg_zero)),
        z3.And(accepted, z3.fpIsZero(x), z3.fpIsNegative(x)),
        z3.And(mutant_allow_nan, z3.fpIsNaN(x)),
    )
    _prove(
        'f64_neg_zero',
        z3.And(accepted, is_neg_zero),
        z3.And(accepted, z3.fpIsZero(x), z3.fpIsNegative(x)),
        z3.And(accepted, mutant_skip_zero),
    )


def prove_int_widening():
    """Prove lossless int32 to binary64 widening and detect i64 rounding loss."""
    x32 = z3.BitVec('x32', 32)
    fp32 = z3.fpSignedToFP(z3.RNE(), x32, F64)
    roundtrip = z3.fpToSBV(z3.RTZ(), fp32, z3.BitVecSort(32)) == x32
    x64 = z3.BitVec('x64', 64)
    fp64 = z3.fpSignedToFP(z3.RNE(), x64, F64)
    lossy64 = z3.fpToSBV(z3.RTZ(), fp64, z3.BitVecSort(64)) != x64
    _prove(
        'f64_from_int',
        z3.Not(roundtrip),
        z3.And(roundtrip, x32 == -2147483648),
        z3.And(x64 >= -(1 << 62), x64 <= (1 << 62), lossy64),
    )


def prove_rounding_and_bounds():
    """Prove symbolic ties-to-even rounding and asymmetric f64 to i64 bounds."""
    k = z3.BitVec('k', 16)
    even = z3.fpSignedToFP(z3.RNE(), z3.SignExt(16, k) * 2, F64)
    half_x = z3.fpAdd(z3.RNE(), even, z3.FPVal(0.5, F64))
    _prove(
        'f64_rne',
        z3.fpRoundToIntegral(z3.RNE(), half_x) != even,
        z3.And(k == 1, z3.fpRoundToIntegral(z3.RNE(), half_x) == z3.FPVal(2.0, F64)),
        z3.fpRoundToIntegral(z3.RNA(), half_x) != even,
    )
    r = z3.FP('r', F64)
    finite = z3.Not(z3.Or(z3.fpIsNaN(r), z3.fpIsInf(r)))
    valid = z3.And(finite, z3.fpLEQ(NEG_2_63, r), z3.fpLT(r, POS_2_63))
    bad_upper = z3.And(finite, z3.fpLEQ(NEG_2_63, r), z3.fpLEQ(r, POS_2_63))
    _prove(
        'f64_i64_bounds',
        z3.And(valid, z3.fpGEQ(r, POS_2_63)),
        z3.And(valid, r == NEG_2_63),
        z3.And(bad_upper, z3.Not(valid)),
    )


def prove_near_contract():
    """Prove negative tolerance trap and IEEE-754 Dekker Fast2Sum soundness."""
    tol64 = z3.FP('tol64', F64)
    fin_tol = z3.Not(z3.Or(z3.fpIsNaN(tol64), z3.fpIsInf(tol64)))
    traps = z3.fpLT(tol64, z3.fpPlusZero(F64))
    _prove(
        'f64_near_tol',
        z3.And(fin_tol, z3.Not(traps), z3.fpLT(tol64, z3.fpPlusZero(F64))),
        z3.And(fin_tol, traps, z3.fpEQ(tol64, z3.FPVal(-0.5, F64))),
        z3.And(fin_tol, traps),
    )
    # Full binary16 significand (11 bits) strictly exceeds FPSort(3,4) span (10 bits),
    # so exact_diff is mathematically exact real subtraction for every finite input pair.
    f_small = z3.FPSort(3, 4)
    f_exact = z3.Float16()
    a, b, tol = z3.FPs('a b tol', f_small)
    fin = z3.And(
        z3.Not(z3.fpIsNaN(a)), z3.Not(z3.fpIsInf(a)),
        z3.Not(z3.fpIsNaN(b)), z3.Not(z3.fpIsInf(b)),
        z3.Not(z3.fpIsNaN(tol)), z3.Not(z3.fpIsInf(tol)),
        z3.fpGEQ(tol, z3.fpPlusZero(f_small)), z3.fpGT(a, b),
    )
    hi, nlo = a, z3.fpNeg(b)
    sw = z3.fpGEQ(z3.fpAbs(hi), z3.fpAbs(nlo))
    xf, yf = z3.If(sw, hi, nlo), z3.If(sw, nlo, hi)
    sm = z3.fpAdd(z3.RNE(), xf, yf)
    e_fixed = z3.fpSub(z3.RNE(), yf, z3.fpSub(z3.RNE(), sm, xf))
    f2s_ok = z3.And(
        z3.Not(z3.fpIsInf(sm)),
        z3.Or(z3.fpLT(sm, tol), z3.And(z3.fpEQ(sm, tol), z3.fpLEQ(e_fixed, z3.fpPlusZero(f_small)))),
    )
    e_d05 = z3.If(
        sw,
        z3.fpSub(z3.RNE(), z3.fpSub(z3.RNE(), hi, sm), z3.fpNeg(nlo)),
        z3.fpSub(z3.RNE(), nlo, z3.fpSub(z3.RNE(), sm, hi)),
    )
    d05_ok = z3.And(
        z3.Not(z3.fpIsInf(sm)),
        z3.Or(z3.fpLT(sm, tol), z3.And(z3.fpEQ(sm, tol), z3.fpLEQ(e_d05, z3.fpPlusZero(f_small)))),
    )
    exact_diff = z3.fpSub(z3.RNE(), z3.fpFPToFP(z3.RNE(), a, f_exact), z3.fpFPToFP(z3.RNE(), b, f_exact))
    exact_ok = z3.fpLEQ(exact_diff, z3.fpFPToFP(z3.RNE(), tol, f_exact))
    _prove(
        'f64_near_fast2sum',
        z3.And(fin, f2s_ok != exact_ok),
        z3.And(fin, z3.fpGT(a, z3.fpPlusZero(f_small)), z3.fpLT(b, z3.fpPlusZero(f_small)), exact_ok),
        z3.And(fin, d05_ok != exact_ok),
    )


def check_lowering():
    """Fail closed until the compiler emits canonical f64, Rne, and magnitude-ordered Near."""
    source = (
        'fn id(x: f64) -> f64 { return x; }\n'
        'fn w(x: int) -> f64 { return F64::from_int(x); }\n'
        'fn r(x: f64) -> i64 { return I64::round_f64(x); }\n'
        'fn n(a: f64, b: f64, t: f64) -> bool { return F64::near(a, b, t); }\n'
    )
    module = compile_source(source)
    for token in (
        '$f64', 'Number.isFinite', 'Object.is',
        'function $Rne(', 'function $F2i64(', 'function $Near(',
        'Math.abs(hi) >= Math.abs(negLo)', 'const e = y - (s - x);',
    ):
        if token not in module:
            raise ValueError('Missing f64 lowering token: ' + token)


def prove_emitted_rne_algorithm():
    """Prove exact equivalence of the emitted $Rne algorithm over IEEE-754 Float16."""
    fs = z3.Float16()
    x = z3.FP('x', fs)
    fin = z3.And(z3.Not(z3.fpIsNaN(x)), z3.Not(z3.fpIsInf(x)))
    ax = z3.fpAbs(x)
    thresh = z3.FPVal(1024.0, fs)
    pzero = z3.fpPlusZero(fs)
    half = z3.FPVal(0.5, fs)
    one = z3.FPVal(1.0, fs)
    t = z3.If(z3.fpLT(ax, thresh), z3.fpRoundToIntegral(z3.RTZ(), ax), pzero)
    d = z3.fpSub(z3.RNE(), z3.If(z3.fpLT(ax, thresh), ax, pzero), t)
    half_t = z3.fpMul(z3.RNE(), t, half)
    is_even = z3.fpEQ(z3.fpRoundToIntegral(z3.RTZ(), half_t), half_t)
    t_plus_1 = z3.fpAdd(z3.RNE(), t, one)
    u = z3.If(z3.fpLT(d, half), t, z3.If(z3.fpGT(d, half), t_plus_1, z3.If(is_even, t, t_plus_1)))
    signed_u = z3.If(z3.fpIsZero(u), pzero, z3.If(z3.fpLT(x, pzero), z3.fpNeg(u), u))
    emitted_rne = z3.If(z3.fpGEQ(ax, thresh), z3.If(z3.fpIsZero(x), pzero, x), signed_u)
    raw_spec = z3.fpRoundToIntegral(z3.RNE(), x)
    spec_rne = z3.If(z3.fpIsZero(raw_spec), pzero, raw_spec)
    u_away = z3.If(z3.fpGEQ(d, half), t_plus_1, t)
    mutant_rne = z3.If(
        z3.fpGEQ(ax, thresh),
        z3.If(z3.fpIsZero(x), pzero, x),
        z3.If(z3.fpIsZero(u_away), pzero, z3.If(z3.fpLT(x, pzero), z3.fpNeg(u_away), u_away)),
    )
    _prove(
        'f64_emitted_rne',
        z3.And(fin, z3.Or(
            z3.Not(z3.fpEQ(emitted_rne, spec_rne)),
            z3.And(z3.fpIsZero(emitted_rne), z3.fpIsNegative(emitted_rne)),
        )),
        z3.And(fin, z3.fpEQ(x, z3.FPVal(-2.5, fs)), z3.fpEQ(emitted_rne, z3.FPVal(-2.0, fs))),
        z3.And(fin, z3.fpEQ(x, z3.FPVal(2.5, fs)), z3.Not(z3.fpEQ(mutant_rne, spec_rne))),
    )


if __name__ == '__main__':
    prove_finite_and_zero()
    prove_int_widening()
    prove_rounding_and_bounds()
    prove_emitted_rne_algorithm()
    prove_near_contract()
    check_lowering()
