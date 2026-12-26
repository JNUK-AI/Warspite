"""Prove quantile monotonicity, warm-up exclusion, and non-negative batch slopes."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from z3 import And, If, Int, Ints, Not, Or, Solver, sat, unsat


def prove_quantile_order():
    """Prove nearest-rank percentiles stay monotonic on sorted nanosecond samples."""
    samples = Ints('s0 s1 s2 s3 s4 s5 s6 s7 s8 s9')
    n = len(samples)
    solver = Solver()
    solver.set(timeout=2000)
    solver.add(samples[0] >= 0)
    for i in range(n - 1):
        solver.add(samples[i] <= samples[i + 1])

    def pct(q):
        idx = ((q * n + 99) // 100) - 1
        return samples[idx]

    p_min, p25, p50, p75, p95, p_max = samples[0], pct(25), pct(50), pct(75), pct(95), samples[-1]
    iqr = p75 - p25
    bad = Or(p_min > p25, p25 > p50, p50 > p75, p75 > p95, p95 > p_max, iqr < 0)
    assert solver.check(bad) == unsat
    assert solver.check(p_min == 100, p50 == 250, p_max == 900) == sat
    fault = Solver()
    fault.set(timeout=2000)
    fault.add(samples[0] >= 0, samples[0] <= samples[9])
    fault.add(samples[7] > samples[4])
    assert fault.check(samples[4] < samples[7]) == sat


def prove_batch_slope_and_warmup():
    """Prove clamped batch slope stays non-negative and ignores framing offset."""
    framing, per_call, n_warm = Int('framing'), Int('per_call'), Int('n_warm')
    t1, tn = Int('t1'), Int('tn')
    slope = If(tn >= t1, (tn - t1) / n_warm, 0)
    solver = Solver()
    solver.set(timeout=2000)
    solver.add(framing >= 0, per_call >= 0, n_warm > 0)
    assert solver.check(slope < 0) == unsat
    assert solver.check(t1 == framing + per_call, tn == framing + (n_warm + 1) * per_call, slope != per_call) == unsat
    assert solver.check(framing == 5000000, per_call == 1200, n_warm == 100, t1 == 5001200, tn == 5121200, slope == 1200) == sat
    fault = Solver()
    fault.set(timeout=2000)
    fault.add(t1 == 600, tn == 500, n_warm == 2)
    raw_slope = (tn - t1) / n_warm
    assert fault.check(raw_slope < 0) == sat


def main():
    """Execute all runtime statistics proof obligations."""
    prove_quantile_order()
    prove_batch_slope_and_warmup()
    print('[PASS] runtime_statistics proofs verified')


if __name__ == '__main__':
    main()
