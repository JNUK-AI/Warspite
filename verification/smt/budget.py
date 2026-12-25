"""Inductive conservation of a shared invocation budget."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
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

B = 65536
left, used = Ints('left used')


def invariant(free, spent):
    return And(free >= 0, spent >= 0, free + spent == B, spent <= B)


def violation(allow):
    debit = If(allow, 1, 0)
    return And(invariant(left, used), Not(invariant(left - debit, used + debit)))


prove('charge', Or(Not(invariant(65536, 0)), violation(left != 0)),
      And(invariant(left, used), left == 1, used + 1 == B),
      violation(left >= 0))
