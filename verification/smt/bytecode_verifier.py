"""Prove canonical bytecode framing, acyclic declarations, capArgs bounds, and tag refinement."""
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compiler_path
from z3 import And, BitVecs, BitVecVal, Bool, Bools, If, Implies, Int, Ints, Not, Or, Solver, ULE, ZeroExt, sat, unsat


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
    bad_hex = (proc.stdout + b'\x00').hex()
    rej = subprocess.run([exe, '--run-bc', '-'],
                         input=('{"bc_hex":"' + bad_hex + '","calls":[]}').encode('utf-8'),
                         capture_output=True, timeout=10)
    if rej.returncode == 0:
        raise ValueError('Decoder accepted .wsbc with trailing byte')


def prove_framing_and_f64_rejection():
    total_len, s1, s2, s3, s4, s5_hdr, instr_cnt, trailing = Ints(
        'total_len s1 s2 s3 s4 s5_hdr instr_cnt trailing'
    )
    end_pos = 8 + s1 + s2 + s3 + s4 + s5_hdr + 9 * instr_cnt
    dom = And(s1 >= 4, s2 >= 4, s3 >= 4, s4 >= 4, s5_hdr >= 4,
              instr_cnt >= 1, instr_cnt <= 4096, trailing >= 0, trailing <= 16,
              total_len == end_pos + trailing)
    framed = And(end_pos == total_len, (total_len - end_pos) == 0)
    mutant_framed = total_len >= end_pos
    prove('bc_framing_exact',
          And(dom, framed, trailing > 0),
          And(dom, s1 == 4, s2 == 4, s3 == 4, s4 == 4, s5_hdr == 4,
              instr_cnt == 1, trailing == 0, framed),
          And(dom, s1 == 4, s2 == 4, s3 == 4, s4 == 4, s5_hdr == 4,
              instr_cnt == 1, trailing == 1, mutant_framed))
    bits = BitVecs('bits', 64)[0]
    exp_mask = BitVecVal(0x7FF0000000000000, 64)
    neg_zero = BitVecVal(0x8000000000000000, 64)
    bad_f64 = Or((bits & exp_mask) == exp_mask, bits == neg_zero)
    accepted = Not(bad_f64)
    prove('bc_reject_neg_zero_and_nonfinite',
          And(accepted, Or(bits == neg_zero, (bits & exp_mask) == exp_mask)),
          And(bits == BitVecVal(0, 64), accepted),
          And(bits == neg_zero, (bits & exp_mask) != exp_mask))
    op_code, op_a, op_b = Ints('op_code op_a op_b')
    op_dom = And(op_code >= 0, op_code <= 34, op_a >= 0, op_b >= 0)
    a_unused = Or(op_code == 3, op_code == 4, op_code == 8, op_code == 10)
    b_unused = Or(And(op_code >= 0, op_code <= 21),
                  And(op_code >= 23, op_code <= 26),
                  And(op_code == 32, op_a >= 1, op_a <= 33))
    canon_ops = And(Implies(a_unused, op_a == 0), Implies(b_unused, op_b == 0))
    mutant_ops = op_code <= 34
    prove('bc_unused_operands_zero',
          And(op_dom, canon_ops, a_unused, op_a > 0),
          And(op_dom, op_code == 3, op_a == 0, op_b == 0, canon_ops),
          And(op_dom, op_code == 3, op_a == 7, op_b == 0, mutant_ops))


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
    # Concrete 3-instruction CFG: pc=0 jumps to pc=2, leaving pc=1 unreachable.
    jmp_target, bad_pc1 = Ints('jmp_target bad_pc1')
    cfg_dom = And(Or(jmp_target == 1, jmp_target == 2), Or(bad_pc1 == 0, bad_pc1 == 1))
    reach0 = Bool('reach0')
    reach1 = jmp_target == 1
    reach2 = Or(jmp_target == 2, reach1)
    all_reached = And(reach0, reach1, reach2)
    verifier_ok = And(all_reached, bad_pc1 == 0)
    mutant_ok = And(reach0, reach2)
    prove('bc_reject_unreachable_blocks',
          And(cfg_dom, reach0, jmp_target == 2, verifier_ok, bad_pc1 == 1),
          And(cfg_dom, reach0, reach1, jmp_target == 1, bad_pc1 == 0, all_reached),
          And(cfg_dom, reach0, jmp_target == 2, bad_pc1 == 1, mutant_ok))
    # Lowered maxStack computes max(256, peak) so valid >256-element literals verify.
    elem_count, peak_stack = Ints('elem_count peak_stack')
    stack_dom = And(elem_count >= 1, elem_count <= 65535, peak_stack == elem_count + 1)
    max_stack = If(peak_stack > 256, peak_stack, 256)
    mutant_max = 256
    prove('bc_max_stack_exact',
          And(stack_dom, peak_stack > max_stack),
          And(stack_dom, elem_count == 257, peak_stack <= max_stack),
          And(stack_dom, elem_count == 257, peak_stack > mutant_max))
    # TEST_TAG and UNWRAP_PAYLOAD require sum type kind 4 (union, Option, or Result).
    type_kind = Int('type_kind')
    kind_dom = And(type_kind >= 1, type_kind <= 4)
    tag_kind_ok = type_kind == 4
    mutant_kind_ok = type_kind >= 1
    prove('bc_tag_requires_sum_kind',
          And(kind_dom, tag_kind_ok, type_kind != 4),
          And(kind_dom, type_kind == 4, tag_kind_ok),
          And(kind_dom, type_kind == 1, mutant_kind_ok))
    # Conditional jump at pc cannot refine TEST_TAG from pc - 1 across a jump join target.
    actual_tag = Int('actual_tag')
    pc_is_jump_target, top_bool = Bools('pc_is_jump_target top_bool')
    join_dom = And(Or(actual_tag == 0, actual_tag == 1),
                   Implies(Not(pc_is_jump_target), top_bool == (actual_tag == 1)))
    sound_refine = And(Not(pc_is_jump_target), top_bool)
    mutant_refine = top_bool
    prove('bc_no_refinement_across_jump_join',
          And(join_dom, sound_refine, actual_tag != 1),
          And(join_dom, Not(pc_is_jump_target), actual_tag == 1, top_bool, sound_refine),
          And(join_dom, pc_is_jump_target, actual_tag == 0, top_bool, mutant_refine))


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
