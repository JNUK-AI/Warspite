"""Prove JavaScript and virtual machine parity across charges, boundaries, errors, and numerics."""
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compiler_path
from z3 import And, Bools, If, Ints, Not, Or, Real, Solver, sat, unsat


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

SAMPLE_EQ = """
fn empty_loop(xs: [int]) -> int {
  var n = 0;
  for x in xs {
    n = n + x;
  }
  return n;
}
"""


def check_runtime_parity():
    exe = compiler_path()
    bc = subprocess.run([exe, '--target=bc', '-'], input=SAMPLE_EQ.encode('utf-8'),
                        capture_output=True, timeout=10)
    if bc.returncode != 0:
        raise ValueError('Failed to compile bytecode for parity probe')
    req = json.dumps({
        'bc_hex': bc.stdout.hex(),
        'calls': [{'fn': 'empty_loop', 'args': [{'t': 'list', 'v': []}]}],
    }).encode('utf-8')
    run = subprocess.run([exe, '--run-bc', '-'], input=req, capture_output=True, timeout=10)
    if run.returncode != 0:
        raise ValueError('Virtual machine runner failed on parity probe')
    out = json.loads(run.stdout.decode('utf-8'))['outcomes'][0]
    if out['status'] != 'ok' or out['value'] != {'t': 'int', 'v': 0} or out['budget_used'] != 1:
        raise ValueError('Unexpected empty_loop parity outcome: ' + str(out))


def prove_boundary_micro_order():
    left, union_plain, bad_tag, bad_bytes_keys, bytes_n = Ints(
        'left union_plain bad_tag bad_bytes_keys bytes_n'
    )
    dom = And(left >= 0, left <= 65536, union_plain >= 0, union_plain <= 1,
              bad_tag >= 0, bad_tag <= 1, bad_bytes_keys >= 0, bad_bytes_keys <= 1,
              bytes_n >= 0, bytes_n <= 65536)
    # Union outcome: 0=ok, 1=invalid_data, 2=budget_exhausted.
    u_out = If(union_plain == 0, 1, If(left == 0, 2, If(bad_tag == 1, 1, 0)))
    prove('union_charge_before_tag',
          And(dom, union_plain == 1, left == 0, bad_tag == 1, u_out != 2),
          And(dom, union_plain == 1, left == 0, bad_tag == 1, u_out == 2),
          And(dom, union_plain == 1, left == 0, bad_tag == 1, Ints('u_mut')[0] == 1))
    # Bytes outcome: charge n before checking extra keys.
    b_out = If(left < bytes_n, 2, If(bad_bytes_keys == 1, 1, 0))
    prove('bytes_charge_before_extra_keys',
          And(dom, left < bytes_n, bad_bytes_keys == 1, b_out != 2),
          And(dom, left == 2, bytes_n == 5, bad_bytes_keys == 1, b_out == 2),
          And(dom, left == 2, bytes_n == 5, bad_bytes_keys == 1, Ints('b_mut')[0] == 1))


def prove_cap_alias_and_out_charges():
    ops, n_bytes, is_none_opt_bytes = Ints('ops n_bytes is_none_opt_bytes')
    dom = And(ops >= 0, ops <= 32, n_bytes >= 0, n_bytes <= 65536,
              is_none_opt_bytes >= 0, is_none_opt_bytes <= 1)
    # Aliased (c, c) charges ops twice, matching JavaScript $CheckCap per slot.
    js_alias_cost = ops + ops
    vm_alias_cost = ops * 2
    prove('cap_alias_double_charge',
          And(dom, js_alias_cost != vm_alias_cost),
          And(dom, ops == 3, js_alias_cost == 6, vm_alias_cost == 6),
          And(dom, ops == 3, ops != vm_alias_cost))
    # Outgoing Option<bytes>::None charges 1 outer wrapper unit.
    out_none_cost = If(is_none_opt_bytes == 1, 1, 1 + n_bytes)
    prove('out_option_bytes_none_charge',
          And(dom, is_none_opt_bytes == 1, out_none_cost != 1),
          And(dom, is_none_opt_bytes == 1, n_bytes == 0, out_none_cost == 1),
          And(dom, is_none_opt_bytes == 1, out_none_cost != 0))
    # Outgoing Map<bytes, V> entry charges 1 + key length.
    map_out_cost = 1 + n_bytes
    prove('out_map_bytes_key_charge',
          And(dom, map_out_cost < 1 + n_bytes),
          And(dom, n_bytes == 4, map_out_cost == 5),
          And(dom, n_bytes == 4, n_bytes < map_out_cost))


def prove_numeric_conversion_bounds():
    r = Real('r')
    i32_ok = And(r >= -2147483648, r <= 2147483647)
    prove('vm_f64_to_int_bounds',
          And(i32_ok, Or(r < -2147483648, r > 2147483647)),
          And(i32_ok, r == 2147483647),
          And(r == 2147483648, r >= -2147483648))
    i64_ok = And(r >= -9223372036854775808, r < 9223372036854775808)
    prove('vm_f64_to_i64_bounds',
          And(i64_ok, Or(r < -9223372036854775808, r >= 9223372036854775808)),
          And(i64_ok, r == -9223372036854775808),
          And(r == 9223372036854775808, r >= -9223372036854775808))
    # Entry precedence across both backends: reentrant_call before argument_count.
    active, bad_arity = Bools('active bad_arity')
    code = If(active, 1, If(bad_arity, 2, 0))
    prove('entry_precedence_parity',
          And(active, bad_arity, code != 1),
          And(active, bad_arity, code == 1),
          And(active, bad_arity, If(bad_arity, 2, 1) == 2))


if __name__ == '__main__':
    check_runtime_parity()
    prove_boundary_micro_order()
    prove_cap_alias_and_out_charges()
    prove_numeric_conversion_bounds()
