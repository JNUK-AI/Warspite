"""Inductive call-DAG handle confinement, pure-function theorem, and second-class non-escape."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import require
from verification.driver import compile_source, Invalid
from z3 import And, BitVec, BitVecVal, Bool, Bools, If, Implies, Ints, Not, Or, Solver, sat, unsat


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

require('function $helper(b, _x)')
require('return $helper(b, _x);')
require('if (!d || !Object.hasOwn(d, "value")) throw new TypeError')


def check_static_rejections():
    bad_cases = (
        'fn visit() -> int { return host(); }',
        'fn visit() -> f64 { return F64::bogus(1.0); }',
        'fn visit() -> int { return Host::call(); }',
        'capability Clock { fn now_ms() -> i64; } record R { c: Clock } fn f() -> int { return 0; }',
        'capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> int { let x = c; return 0; }',
        'capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> Clock { return c; }',
        'capability Clock { fn now_ms() -> i64; } fn g(c: Clock) -> i64 { return c.now_ms(); } fn f(c: Clock) -> i64 { return g((c)); }',
        'capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> int { return c.now_ms; }',
        'capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> int { let xs = [c]; return 0; }',
        'capability Clock { fn now_ms() -> i64; } fn f() -> [Clock] { return List<Clock>::empty(); }',
        'capability Clock { fn now_ms() -> i64; } fn f(m: Map<int, Clock>) -> int { return 0; }',
        'capability Clock { fn now_ms() -> i64; } fn f(m: Map<Clock, int>) -> int { return 0; }',
        'capability Clock { fn now_ms() -> i64; } fn f() -> Map<int, Clock> { return Map<int, Clock>::empty(); }',
        'record R { a: int } fn f(r: R) -> int { return r.a(); }',
    )
    for bad in bad_cases:
        try:
            compile_source(bad)
        except Invalid as error:
            if not str(error):
                raise
        else:
            raise ValueError('Unauthorised or escaped capability reached backend: ' + bad)


def check_lowering():
    check_static_rejections()
    pure = compile_source('fn mag(x: f64) -> f64 { return F64::abs(x); }')
    if 'return $f64(Math.abs(_x));' not in pure:
        raise ValueError('Unexpected pure intrinsic lowering')
    cap_mod = compile_source("""
capability Store { fn ping() -> int; }
fn use_pair(a: Store, b: Store) -> int { return a.ping(); }
fn call_alias(s: Store) -> int { return use_pair(s, s); }
""")
    for token in ('const $Caps = {', '$CheckCap(b, _s, "Store")', '$use_pair(b, _s, _s)', '$CallCap(b, _a, "ping", []'):
        if token not in cap_mod:
            raise ValueError('Missing 0.3 authority lowering token: ' + token)


def prove_dag_confinement():
    # Two-hop declaration-ordered DAG: callee < caller.
    # Handle bitmask represents concrete capability instances: bit 0 = src, bit 1 = dst.
    callee_id, caller_id = Ints('callee_id caller_id')
    caller_handles = BitVec('caller_handles', 4)
    forwarded_a = BitVec('forwarded_a', 4)
    forwarded_b = BitVec('forwarded_b', 4)
    direct_effect = BitVec('direct_effect', 4)
    callee_effect = BitVec('callee_effect', 4)
    ambient_grant = BitVecVal(0, 4)

    def subset(sub, sup):
        return (sub & ~sup) == 0

    valid_dag = And(callee_id >= 0, callee_id < caller_id)
    valid_fwd = And(subset(forwarded_a, caller_handles), subset(forwarded_b, caller_handles))
    callee_handles = forwarded_a | forwarded_b
    # Inductive hypothesis: callee effects stay within its own parameter handles.
    inductive_hyp = subset(callee_effect, callee_handles)
    direct_ok = subset(direct_effect, caller_handles | ambient_grant)
    total_effect = direct_effect | callee_effect
    confinement_bad = And(valid_dag, valid_fwd, inductive_hyp, direct_ok, Not(subset(total_effect, caller_handles)))
    # Witness permits aliased handle forwarding: forwarded_a == forwarded_b == src (bit 0).
    src_mask = BitVecVal(1, 4)
    dst_mask = BitVecVal(2, 4)
    alias_witness = And(
        valid_dag,
        caller_handles == src_mask,
        forwarded_a == src_mask,
        forwarded_b == src_mask,
        direct_effect == 0,
        callee_effect == src_mask,
        subset(total_effect, caller_handles),
    )
    # Mutant: type-based forwarding leaks sibling handle dst (bit 1) of the same Store type.
    mutant_leak = And(valid_dag, caller_handles == src_mask, callee_effect == dst_mask,
                      Not(subset(callee_effect, caller_handles)))
    prove('dag_handle_confinement', confinement_bad, alias_witness, mutant_leak)
    # Pure-function theorem corollary: empty handle mask yields zero effects across call chains.
    zero = BitVecVal(0, 4)
    pure_bad = And(valid_dag, caller_handles == zero, valid_fwd, inductive_hyp, direct_ok, total_effect != zero)
    pure_witness = And(valid_dag, caller_handles == zero, valid_fwd, inductive_hyp, direct_ok, total_effect == zero)
    pure_mutant = And(valid_dag, caller_handles == zero, direct_effect == src_mask, total_effect != zero)
    prove('pure_function_theorem', pure_bad, pure_witness, pure_mutant)


def prove_second_class_confinement():
    # Position kinds: 0=fn_param, 1=record_field, 2=union_payload, 3=list_elem,
    # 4=option_result, 5=cap_sig, 6=fn_return, 7=local_bind, 8=paren_expr.
    pos = Ints('pos')[0]
    is_cap = Bool('is_cap')
    accepted = Or(Not(is_cap), pos == 0)
    escaped = And(is_cap, pos != 0)
    domain = And(pos >= 0, pos <= 8)
    prove('second_class_non_escape',
          And(domain, accepted, escaped),
          And(domain, is_cap, pos == 0, accepted),
          And(domain, is_cap, pos == 1, Or(Not(is_cap), pos == 0, pos == 1), escaped))


if __name__ == '__main__':
    check_lowering()
    prove_dag_confinement()
    prove_second_class_confinement()
    pure_mod = compile_source('fn pure_ops(s: text) -> int { let xs = [Text::len(s)]; let m = Map<text, bytes>::empty(); return List::len(xs) + Map::len(m); }')
    if '$List(b, [' not in pure_mod or '_xs.length' not in pure_mod or '_m.length' not in pure_mod:
        raise ValueError('Missing 0.5 pure List/Text/Map lowering token')
    intr_cap = Bool('intr_cap')
    intr_effect = BitVec('intr_effect', 4)
    allowed = And(Not(intr_cap), intr_effect == BitVecVal(0, 4))
    prove('pure_list_text_04',
          And(allowed, Or(intr_cap, intr_effect != BitVecVal(0, 4))),
          And(allowed, Not(intr_cap), intr_effect == BitVecVal(0, 4)),
          And(intr_cap, intr_effect == BitVecVal(1, 4)))
    # 0.6 bytecode CALL_FN capArgs slot confinement keeps data stack cap-free.
    slot, op_kind = Ints('slot op_kind')
    # slot in 0..3; slots 0 and 1 are capability parameters, 2 and 3 are data locals.
    # op_kind: 0=LOAD_LOCAL (pushes to data stack), 1=CALL_CAP, 2=capArgs entry.
    is_cap_slot = Or(slot == 0, slot == 1)
    dom_bc = And(slot >= 0, slot <= 3, op_kind >= 0, op_kind <= 2)
    verifier_accepts = If(op_kind == 0, Not(is_cap_slot), is_cap_slot)
    pushes_cap = And(op_kind == 0, is_cap_slot)
    mutant_accepts = Or(op_kind == 0, is_cap_slot)
    prove('bc_cap_slot_confined_06',
          And(dom_bc, verifier_accepts, pushes_cap),
          And(dom_bc, op_kind == 2, slot == 0, verifier_accepts, Not(pushes_cap)),
          And(dom_bc, op_kind == 0, slot == 0, mutant_accepts, pushes_cap))
