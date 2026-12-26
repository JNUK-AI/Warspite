"""Prove hidden sentinel disjointness, prompt isolation, and bounded retry stopping."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from z3 import And, Bool, Implies, Int, Not, Or, Solver, sat, unsat


def prove_prompt_and_retry():
    """Prove harness prompts exclude hidden markers and retry stops on public pass."""
    public_has_sentinel = Bool('public_has_sentinel')
    primer_has_sentinel = Bool('primer_has_sentinel')
    harness_has_sentinel = Bool('harness_has_sentinel')
    leak_check_passed = Bool('leak_check_passed')
    prompt_emitted = Bool('prompt_emitted')
    corpus_ok = Bool('corpus_ok')
    attempt = Int('attempt')
    max_attempts = 3
    compile_ok = Bool('compile_ok')
    public_ok = Bool('public_ok')
    issue_next = Bool('issue_next')
    solver = Solver()
    solver.set(timeout=2000)
    solver.add(corpus_ok == And(Not(public_has_sentinel), Not(primer_has_sentinel)))
    solver.add(leak_check_passed == Not(harness_has_sentinel))
    solver.add(prompt_emitted == And(corpus_ok, leak_check_passed))
    solver.add(attempt >= 1, attempt <= max_attempts)
    solver.add(issue_next == And(Not(And(compile_ok, public_ok)), attempt < max_attempts))
    bad = Or(
        And(prompt_emitted, Or(public_has_sentinel, primer_has_sentinel, harness_has_sentinel)),
        And(issue_next, And(compile_ok, public_ok)),
        And(issue_next, attempt >= max_attempts),
    )
    assert solver.check(bad) == unsat
    assert solver.check(prompt_emitted, Not(compile_ok), attempt == 2, issue_next) == sat
    assert solver.check(prompt_emitted, compile_ok, public_ok, Not(issue_next)) == sat
    fault = Solver()
    fault.set(timeout=2000)
    fault.add(prompt_emitted == corpus_ok, Not(public_has_sentinel), Not(primer_has_sentinel))
    fault.add(harness_has_sentinel, attempt == 1, compile_ok, public_ok, issue_next)
    assert fault.check(Or(And(prompt_emitted, harness_has_sentinel), And(issue_next, public_ok))) == sat


def prove_digest_and_transcript_guard():
    """Prove digest mismatch and post-gate retry records fail validation."""
    digest_matches = Bool('digest_matches')
    keys_exact = Bool('keys_exact')
    attempt = Int('attempt')
    prior_gated_pass = Bool('prior_gated_pass')
    accepted = Bool('accepted')
    solver = Solver()
    solver.set(timeout=2000)
    solver.add(accepted == And(digest_matches, keys_exact, attempt >= 1, attempt <= 3, Not(prior_gated_pass)))
    assert solver.check(accepted, Or(Not(digest_matches), Not(keys_exact), prior_gated_pass, attempt > 3)) == unsat
    assert solver.check(accepted, attempt == 2, Not(prior_gated_pass)) == sat
    fault = Solver()
    fault.set(timeout=2000)
    fault.add(accepted == And(digest_matches, keys_exact, attempt >= 1))
    assert fault.check(accepted, prior_gated_pass, attempt == 4) == sat


def main():
    """Execute all benchmark isolation proof obligations."""
    prove_prompt_and_retry()
    prove_digest_and_transcript_guard()
    print('[PASS] benchmark_isolation proofs verified')


if __name__ == '__main__':
    main()
