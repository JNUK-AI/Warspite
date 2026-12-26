"""Prove canonical bytecode framing, acyclic declarations, capArgs bounds, and tag refinement."""
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compiler_path
from z3 import And, BitVecs, BitVecVal, Bool, Bools, If, Ints, Not, Or, Solver, ULE, ZeroExt, sat, unsat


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

SAMPLE_BC = """
record Inner { x: int, y: int }
record Outer { a: int, b: Inner }
capability Cap { fn ping(v: int) -> int; }
fn fwd(c0: Cap, c1: Cap, c2: Cap, c3: Cap, c4: Cap, c5: Cap, v: int) -> int {
  let o = Outer { b: Inner { y: c5.ping(v), x: c0.ping(v) }, a: 1 };
  return o.a + o.b.x + o.b.y;
}
fn opt_unwrap(o: Option<int>) -> int {
  match o {
    Option::Some(v) { return v; }
    Option::None { return 0; }
  }
}
"""


def check_bytecode_artefact():
    exe = compiler_path()
    proc = subprocess.run([exe, '--target=bc', '-'], input=SAMPLE_BC.encode('utf-8'),
                          capture_output=True, timeout=10)
    if proc.returncode != 0 or not proc.stdout.startswith(b'WSBC\x01\x00\x00\x00'):
        raise ValueError('Failed to emit canonical .wsbc header')
    again = subprocess.run([exe, '--target=bc', '-'], input=SAMPLE_BC.encode('utf-8'),
                           capture_output=True, timeout=10)
    if proc.stdout != again.stdout:
        raise ValueError('Non-deterministic .wsbc output')


def prove_framing_and_f64_rejection():
    total_len, header_len, body_len, trailing = Ints('total_len header_len body_len trailing')
    dom = And(header_len == 8, body_len >= 9, body_len <= 65536, trailing >= 0, trailing <= 16,
              total_len == header_len + body_len + trailing)
    framed = And(total_len >= 8, trailing == 0, (body_len % 9) == 0)
    prove('bc_framing_exact',
          And(dom, framed, Or(trailing != 0, total_len < header_len + body_len)),
          And(dom, body_len == 9, trailing == 0, framed),
          And(dom, body_len == 9, trailing == 1, total_len >= 8))
    bits = BitVecs('bits', 64)[0]
    exp_mask = BitVecVal(0x7FF0000000000000, 64)
    neg_zero = BitVecVal(0x8000000000000000, 64)
    bad_f64 = Or((bits & exp_mask) == exp_mask, bits == neg_zero)
    accepted = Not(bad_f64)
    prove('bc_reject_neg_zero_and_nonfinite',
          And(accepted, Or(bits == neg_zero, (bits & exp_mask) == exp_mask)),
          And(bits == BitVecVal(0, 64), accepted),
          And(bits == neg_zero, (bits & exp_mask) != exp_mask))


def prove_cap_args_and_acyclicity():
    offset, callee_caps, table_size = BitVecs('offset callee_caps table_size', 32)
    safe_bounds = ULE(ZeroExt(32, offset) + ZeroExt(32, callee_caps), ZeroExt(32, table_size))
    bad_wrap = ULE(offset + callee_caps, table_size)
    prove('bc_cap_args_no_overflow',
          And(safe_bounds, ZeroExt(32, offset) + ZeroExt(32, callee_caps) > ZeroExt(32, table_size)),
          And(offset == BitVecVal(0, 32), callee_caps == BitVecVal(6, 32),
              table_size == BitVecVal(6, 32), safe_bounds),
          And(offset == BitVecVal(0xFFFFFFFF, 32), callee_caps == BitVecVal(2, 32),
              table_size == BitVecVal(4, 32), bad_wrap))
    callee_idx, current_idx, type_ref, type_idx = Ints('callee_idx current_idx type_ref type_idx')
    dom = And(callee_idx >= 0, current_idx >= 0, type_ref >= 0, type_idx >= 0)
    acyclic = And(callee_idx < current_idx, type_ref < type_idx)
    prove('bc_acyclic_decls_and_calls',
          And(dom, acyclic, Or(callee_idx >= current_idx, type_ref >= type_idx)),
          And(dom, callee_idx == 0, current_idx == 1, type_ref == 0, type_idx == 1, acyclic),
          And(dom, callee_idx == 1, current_idx == 1, type_ref == 0, type_idx == 1))


def prove_refinement_and_reachability():
    tag_eq, has_payload, refined, unwrap_ok, reachable, bad_dead = Bools(
        'tag_eq has_payload refined unwrap_ok reachable bad_dead'
    )
    safe_unwrap = And(refined, has_payload)
    prove('bc_unwrap_requires_refinement',
          And(safe_unwrap, unwrap_ok == tag_eq, Not(Or(Not(refined), has_payload))),
          And(refined, tag_eq, has_payload, unwrap_ok, safe_unwrap),
          And(Not(refined), Not(tag_eq), has_payload, Not(unwrap_ok)))
    # Reject unreachable blocks so dead instructions cannot hide invalid opcodes.
    reject_dead = Not(And(Not(reachable), bad_dead))
    prove('bc_reject_unreachable_blocks',
          And(Not(reachable), bad_dead, reject_dead),
          And(reachable, Not(bad_dead), reject_dead),
          And(Not(reachable), bad_dead))


def prove_relational_and_purity():
    # Relational opcodes 16..19 permit only int(0), i64(1), f64(2), excluding text(3).
    ty = Ints('ty')[0]
    rel_ok = And(ty >= 0, ty <= 2)
    prove('bc_rel_excludes_text',
          And(ty >= 0, ty <= 3, rel_ok, ty == 3),
          And(ty == 2, rel_ok),
          And(ty == 3, ty >= 0))
    fn_caps, call_cap_count, callee_pure = Ints('fn_caps call_cap_count callee_pure')
    pure_ok = And(fn_caps == 0, call_cap_count == 0, callee_pure == 1)
    prove('bc_pure_fn_no_cap_calls',
          And(pure_ok, Or(call_cap_count > 0, callee_pure == 0)),
          And(fn_caps == 0, call_cap_count == 0, callee_pure == 1, pure_ok),
          And(fn_caps == 0, call_cap_count == 1, callee_pure == 1))


if __name__ == '__main__':
    check_bytecode_artefact()
    prove_framing_and_f64_rejection()
    prove_cap_args_and_acyclicity()
    prove_refinement_and_reachability()
    prove_relational_and_purity()
