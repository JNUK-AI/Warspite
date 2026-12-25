"""Induction over a fresh snapshot with an arbitrary observed element."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from z3 import And, Array, Implies, IntSort, Ints, Not, Or, Store

require('''const copy = [], n = x.length;
    for (let i = 0; i < n; i++) {
      $Charge(b);
      const d = Object.getOwnPropertyDescriptor(x, i);
      if (!d || !Object.hasOwn(d, "value")) throw new TypeError("expected data element");
      if (!d.enumerable) throw new TypeError("expected enumerable element");
      copy.push($Check(b, d.value, type.slice(1,-1)));
    }
    return Object.freeze(copy);''')

# Integers stand for validated scalar values, including canonical zero.
src, dst = [Array(name, IntSort(), IntSort()) for name in ('src', 'dst')]
i, n, k = Ints('i n k')


def valid(cursor, data):
    return And(0 <= cursor, cursor <= n,
               Implies(And(0 <= k, k < cursor), data[k] == src[k]))


def bad_step(guard, corrupt=False):
    updated = Store(dst, i, src[i])
    source_after = Store(src, i, dst[i]) if corrupt else src
    return And(valid(i, dst), guard,
               Or(i < 0, i >= n, source_after != src, Not(valid(i + 1, updated))))


prove('snapshot', Or(And(n >= 0, Not(valid(0, dst))), bad_step(i < n),
                     And(valid(i, dst), i >= n, k >= 0, k < n, dst[k] != src[k])),
      And(valid(i, dst), n == 2, i == 1, k == 0, src[i] != dst[i]),
      bad_step(i <= n))
prove('ownership', bad_step(i < n), And(valid(i, dst), i < n, src != dst),
      bad_step(i < n, corrupt=True))
