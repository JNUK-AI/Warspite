"""Inductive conservation of a shared 0.2 invocation budget across all event kinds."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source
from z3 import And, If, Ints, Not, Or

require('''function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}''')
require('const b = {left: 65536};')
require('for (let i = 0; i < n; i++) {\n      $Charge(b);')
require('function $visit(b, _xs) {\n  $Charge(b);')
require('for (const _x of _xs) {\n    $Charge(b);')
require('return $helper(b, _x);')
require('return $visit(b, $Check(b, _xs, "[int]"));')

mod02 = compile_source("""
record Pair { a: int, b: f64 }
fn inspect(p: Pair, o: Option<int>) -> f64 {
  match o {
    Option::Some(v) { return F64::abs(p.b); }
    Option::None { return 0.0; }
  }
}
""")
for token in (
    'for (const [k, ft] of spec.fields) {\n      $Charge(b);',
    'if (!$Plain(x)) throw new TypeError("expected union");\n  $Charge(b);',
    'if ($M0.tag === "Some") {',
    'return $f64(Math.abs((_p.b)));',
):
    if token not in mod02:
        raise ValueError('Missing 0.2 budget lowering assumption: ' + token)
match_block = mod02.split('function $inspect(b, _p, _o) {', 1)[1]
if match_block.count('$Charge(b);') != 1:
    raise ValueError('Match or intrinsic unexpectedly emitted an extra $Charge(b)')

B = 65536
left, used, kind = Ints('left used kind')
# 0=array, 1=record_field, 2=union_tag, 3=entry, 4=loop, 5=match(0), 6=intrinsic(0)
charged = And(kind >= 0, kind <= 4)
free_event = Or(kind == 5, kind == 6)
domain = And(kind >= 0, kind <= 6)


def invariant(free, spent):
    return And(free >= 0, spent >= 0, free + spent == B, spent <= B)


def violation(allow_charge):
    debit = If(charged, If(allow_charge, 1, 0), 0)
    return And(domain, invariant(left, used), Not(invariant(left - debit, used + debit)))


prove('charge_02', Or(Not(invariant(65536, 0)), violation(left != 0)),
      And(domain, invariant(left, used), kind == 1, left == 1, used + 1 == B),
      violation(left >= 0))
prove('zero_cost_02', And(domain, invariant(left, used), free_event, If(free_event, 0, 1) != 0),
      And(domain, invariant(left, used), kind == 5, left == 0),
      And(domain, invariant(left, used), free_event, If(free_event, 1, 0) != 0))
