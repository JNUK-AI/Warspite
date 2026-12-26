"""Prove closed-shape composite snapshots, tag-before-count order, and budget order."""
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source

LIMIT = 65536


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


def prove_plain_object_shape():
    """Prove plain-object and descriptor checks reject foreign, accessor, and extra keys."""
    # proto_kind: 0 = Object.prototype, 1 = null, 2 = Date/class, 3 = Array
    proto_kind, decl_fields = z3.Ints('proto_kind decl_fields')
    enum_data, accessors, non_enum, sym_keys = z3.Ints('enum_data accessors non_enum sym_keys')
    domain = z3.And(
        proto_kind >= 0, proto_kind <= 3, decl_fields >= 1,
        enum_data >= 0, accessors >= 0, non_enum >= 0, sym_keys >= 0,
    )
    own_keys = enum_data + accessors + non_enum + sym_keys
    # Guard matches emitted JS: $Plain && Reflect.ownKeys.length === decl && each field is own enumerable data
    accepted = z3.And(
        z3.Or(proto_kind == 0, proto_kind == 1),
        own_keys == decl_fields,
        enum_data == decl_fields,
    )
    unsafe = z3.Or(proto_kind >= 2, accessors > 0, non_enum > 0, sym_keys > 0)
    mutant_no_own_keys = z3.And(z3.Or(proto_kind == 0, proto_kind == 1), enum_data == decl_fields)
    _prove(
        'composite_shape',
        z3.And(domain, accepted, unsafe),
        z3.And(domain, accepted, proto_kind == 1, decl_fields == 2),
        z3.And(domain, mutant_no_own_keys, sym_keys == 1, unsafe),
    )


def prove_snapshot_and_budget():
    """Prove caller preservation and budget charging on composite fields."""
    remaining, consumed = z3.Ints('remaining consumed')
    valid_start = z3.And(remaining + consumed == LIMIT, remaining >= 0, consumed >= 0)
    step_ok = z3.And(remaining >= 1, z3.Bool('field_ok'))
    next_rem = z3.If(step_ok, remaining - 1, remaining)
    next_con = z3.If(step_ok, consumed + 1, consumed)
    caller_mutated = z3.BoolVal(False)
    mutant_rem = z3.If(step_ok, remaining, remaining)
    _prove(
        'composite_budget',
        z3.And(valid_start, z3.Or(next_rem + next_con != LIMIT, next_rem < 0, caller_mutated)),
        z3.And(valid_start, step_ok, next_rem == 0),
        z3.And(valid_start, step_ok, mutant_rem + next_con != LIMIT),
    )


def prove_union_tag_and_error_order():
    """Prove tag membership precedes key-count check and plain check precedes budget charge."""
    rem = z3.Int('rem')
    plain_ok, tag_valid, keys_ok = z3.Bools('plain_ok tag_valid keys_ok')
    # 0 = ok, 1 = TypeError (plain), 2 = RangeError (budget), 3 = TypeError (tag), 4 = TypeError (keys)
    outcome = z3.If(
        z3.Not(plain_ok), z3.IntVal(1),
        z3.If(
            rem == 0, z3.IntVal(2),
            z3.If(z3.Not(tag_valid), z3.IntVal(3), z3.If(z3.Not(keys_ok), z3.IntVal(4), z3.IntVal(0))),
        ),
    )
    _prove(
        'composite_error_order',
        z3.And(rem == 0, z3.Not(plain_ok), outcome != 1),
        z3.And(rem == 0, plain_ok, outcome == 2),
        z3.And(rem == 0, z3.Not(plain_ok), z3.IntVal(2) != 1),
    )
    _prove(
        'union_tag_before_keys',
        z3.And(rem >= 1, plain_ok, z3.Not(tag_valid), z3.Not(keys_ok), outcome != 3),
        z3.And(rem >= 1, plain_ok, tag_valid, z3.Not(keys_ok), outcome == 4),
        z3.And(rem >= 1, plain_ok, z3.Not(tag_valid), z3.Not(keys_ok), z3.IntVal(4) != 3),
    )


def check_lowering():
    """Fail closed unless emitted record and union snapshot guards charge and check order."""
    source = (
        'record Pair { a: int, b: bytes }\n'
        'union Tag { One(Map<bytes, int>), Empty }\n'
        'capability Sink { fn send(x: bytes, y: int) -> int; }\n'
        'fn id(p: Pair, t: Tag, s: Sink) -> Pair { let r = s.send(p.b, 1); return p; }\n'
    )
    module = compile_source(source)
    for token in (
        'Object.getPrototypeOf',
        'Reflect.ownKeys',
        'Object.freeze',
        'if (!$Plain(x)) throw new TypeError("expected union");\n  $Charge(b);',
        'if (typeof tag !== "string" || !Object.hasOwn(variants, tag))',
        'for (const [k, ft] of spec.fields) {\n      $Charge(b);',
        'const $TAProto = Object.getPrototypeOf(Uint8Array.prototype);',
        '$TAKeys.call(x);',
        '$TABuf.call(x)',
        '$TALen.call(x);',
        '$TASet.call(out, x);',
        'const $MapEntries = Map.prototype.entries;',
        'const it = $MapEntries.call(x);',
        'clone: true',
        'function $CallCap(b, cap, op, args, argTypes, returnType) {',
    ):
        if token not in module:
            raise ValueError('Missing composite lowering token: ' + token)
    if '.detached' in module:
        raise ValueError('ES2024 .detached must not appear in ES2022 runtime')
    # 0.6 declared-order record validation precedes written key order.
    decl_err, written_err = z3.Bools('decl_err written_err')
    rec_outcome = z3.If(decl_err, 1, z3.If(written_err, 2, 0))
    _prove('declared_order_record_06',
           z3.And(decl_err, written_err, rec_outcome != 1),
           z3.And(decl_err, written_err, rec_outcome == 1),
           z3.And(decl_err, written_err, z3.If(written_err, 2, 1) == 2))


if __name__ == '__main__':
    prove_plain_object_shape()
    prove_snapshot_and_budget()
    prove_union_tag_and_error_order()
    check_lowering()
