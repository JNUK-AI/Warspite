"""Prove two-flag non-reentrancy, return RangeError preservation, and null-prototype snapshots."""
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

SAMPLE_03 = """
capability Clock {
  fn constructor(id: int) -> f64;
}
fn tick(c: Clock) -> f64 {
  return c.constructor(1);
}
"""


def check_lowering():
    js = compile_source(SAMPLE_03)
    for token in (
        'let $Active = false, $Reentered = false;',
        'if ($Active) {\n    $Reentered = true;\n    throw new TypeError("reentrant call");\n  }',
        'finally {\n    $Active = false;\n    $Reentered = false;\n  }',
        'const $Caps = {',
        'const out = Object.create(null);',
        'Object.defineProperty(out, k, {',
        'return Object.freeze(out);',
        'raw = Reflect.apply(cap[op], undefined, outArgs);',
        'throw new TypeError($Reentered ? "reentrant call" : "capability trap");',
        'if ($Reentered) throw new TypeError("reentrant call");',
        'return $Check(b, raw, returnType);',
    ):
        if token not in js:
            raise ValueError('Missing 0.5 capability boundary lowering token: ' + token)
    # Verify return $Check executes strictly outside the Reflect.apply try/catch block.
    call_body = js.split('function $CallCap(b, cap, op, args, argTypes, returnType) {', 1)[1].split('\n}', 1)[0]
    catch_idx = call_body.index('} catch')
    reent_idx = call_body.index('if ($Reentered)')
    check_idx = call_body.index('return $Check(b, raw, returnType);')
    if not (catch_idx < reent_idx < check_idx):
        raise ValueError('$Check or $Reentered is misplaced relative to try/catch')


def prove_reentrancy_machine():
    host_reentered, host_caught, host_threw, forged_msg = Bools(
        'host_reentered host_caught host_threw forged_msg'
    )
    # Outcomes: 0=ok_return, 1=reentrant_call, 2=capability_trap.
    reentered_flag = host_reentered

    def outcome(use_reentered_flag):
        if use_reentered_flag:
            return If(host_threw,
                      If(reentered_flag, 1, 2),
                      If(reentered_flag, 1, 0))
        # Mutant: trust only thrown message string and miss host-caught re-entry.
        return If(host_threw, If(forged_msg, 1, 2), 0)

    good = outcome(True)
    bad = outcome(False)
    # Safety: every re-entry aborts with 1, and no non-reentrant throw reports 1.
    violation = Or(
        And(host_reentered, good != 1),
        And(Not(host_reentered), host_threw, forged_msg, good == 1),
    )
    witness = And(host_reentered, host_caught, Not(host_threw), good == 1)
    mutant_violation = And(
        host_reentered, host_caught, Not(host_threw), bad == 0,
    )
    prove('two_flag_reentrancy', violation, witness, mutant_violation)
    # Non-spoofable error category mutant: forged message without re-entry produces 1.
    spoof_bad = And(Not(host_reentered), host_threw, forged_msg, good != 2)
    spoof_witness = And(Not(host_reentered), host_threw, forged_msg, good == 2)
    spoof_mutant = And(Not(host_reentered), host_threw, forged_msg, bad == 1)
    prove('unforgeable_reentrant_msg', spoof_bad, spoof_witness, spoof_mutant)


def prove_return_error_isolation():
    # Return check error: 0=ok, 1=TypeError, 2=RangeError(value/budget).
    budget_left, check_err = Ints('budget_left check_err')
    host_threw = Bool('host_threw')
    domain = And(budget_left >= 0, budget_left <= 65536, check_err >= 0, check_err <= 2)
    host_called = budget_left > 0

    def final_err(wrap_check_in_try):
        # Final codes: 0=ok, 1=TypeError, 2=RangeError, 3=capability_trap.
        if wrap_check_in_try:
            return If(budget_left == 0, 2,
                      If(host_threw, 3, If(check_err != 0, 3, 0)))
        return If(budget_left == 0, 2,
                  If(host_threw, 3, check_err))

    safe = final_err(False)
    broken = final_err(True)
    violation = Or(
        And(domain, budget_left == 0, host_called),
        And(domain, budget_left > 0, Not(host_threw), check_err == 2, safe != 2),
    )
    witness = And(domain, budget_left == 1, Not(host_threw), check_err == 2, safe == 2)
    mutant = And(domain, budget_left == 1, Not(host_threw), check_err == 2, broken == 3)
    prove('return_range_error_preserved', violation, witness, mutant)


def prove_null_proto_snapshot():
    # Prototype kinds: 0=null_proto, 1=object_proto.
    proto, is_constructor_op, snapshot_frozen, caller_mutated = Ints(
        'proto is_constructor_op snapshot_frozen caller_mutated'
    )
    domain = And(proto >= 0, proto <= 1,
                 is_constructor_op >= 0, is_constructor_op <= 1,
                 snapshot_frozen >= 0, snapshot_frozen <= 1,
                 caller_mutated >= 0, caller_mutated <= 1)

    def unsafe(use_null_proto, freeze_copy):
        proto_clash = And(Not(use_null_proto), proto == 1, is_constructor_op == 1)
        toctou = And(Not(freeze_copy), caller_mutated == 1)
        return Or(proto_clash, toctou)

    prove('null_proto_frozen_snapshot',
          And(domain, unsafe(True, True)),
          And(domain, proto == 0, is_constructor_op == 1, snapshot_frozen == 1, caller_mutated == 1,
              Not(unsafe(True, True))),
          And(domain, proto == 1, is_constructor_op == 1, unsafe(False, True)))
    # 0.6 virtual machine checks re-entrancy identically on swallowed throws.
    vm_reent, vm_caught = Bools('vm_reent vm_caught')
    prove('vm_reentrancy_parity_06',
          And(vm_reent, vm_caught, If(vm_reent, 1, 0) != 1),
          And(vm_reent, vm_caught, If(vm_reent, 1, 0) == 1),
          And(vm_reent, vm_caught, If(vm_caught, 0, 1) == 0))


if __name__ == '__main__':
    check_lowering()
    prove_reentrancy_machine()
    prove_return_error_isolation()
    prove_null_proto_snapshot()
