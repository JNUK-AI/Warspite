#pragma once

#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Signed 32-bit integer guard rejecting non-numbers and out-of-range values.
/// @par Satisfies
/// REQ-WS-001-027
inline constexpr char kIntRuntime[] = R"JS(// Warspite 0.4
function $int(x) {
  if (typeof x !== "number") throw new TypeError("expected int");
  if (!Number.isInteger(x) || x < -2147483648 || x > 2147483647)
    throw new RangeError("int out of range");
  return x === 0 ? 0 : x;
}
)JS";

/// Signed 64-bit integer guard rejecting non-bigint and out-of-range values.
/// @par Satisfies
/// REQ-WS-001-043
inline constexpr char kI64Runtime[] = R"JS(function $i64(x) {
  if (typeof x !== "bigint") throw new TypeError("expected i64");
  if (x < -9223372036854775808n || x > 9223372036854775807n)
    throw new RangeError("i64 out of range");
  return x;
}
)JS";

/// Finite binary64 guard rejecting non-numbers and non-finite values.
/// @par Satisfies
/// REQ-WS-001-044
inline constexpr char kF64Runtime[] = R"JS(function $f64(x) {
  if (typeof x !== "number") throw new TypeError("expected f64");
  if (!Number.isFinite(x)) throw new RangeError("f64 out of range");
  return Object.is(x, -0) ? 0 : x;
}
)JS";

/// Integer division and remainder helpers trapping zero and minimum overflow.
/// @par Satisfies
/// REQ-WS-001-038
inline constexpr char kDivRemRuntime[] = R"JS(function $Idiv(a, b) {
  if (b === 0 || (a === -2147483648 && b === -1)) throw new RangeError("int division");
  return $int(Math.trunc(a / b));
}
function $Irem(a, b) {
  if (b === 0 || (a === -2147483648 && b === -1)) throw new RangeError("int remainder");
  return $int(a % b);
}
function $I64div(a, b) {
  if (b === 0n || (a === -9223372036854775808n && b === -1n)) throw new RangeError("i64 division");
  return $i64(a / b);
}
function $I64rem(a, b) {
  if (b === 0n || (a === -9223372036854775808n && b === -1n)) throw new RangeError("i64 remainder");
  return $i64(a % b);
}
)JS";

/// Exact real-valued binary64 tolerance helper using magnitude-ordered Dekker
/// addition.
/// @par Satisfies
/// REQ-WS-001-040
inline constexpr char kNearRuntime[] = R"JS(function $Near(a, b, tol) {
  if (tol < 0) throw new RangeError("negative tolerance");
  if (a === b) return true;
  const hi = a > b ? a : b, negLo = -(a > b ? b : a);
  const x = Math.abs(hi) >= Math.abs(negLo) ? hi : negLo;
  const y = Math.abs(hi) >= Math.abs(negLo) ? negLo : hi;
  const s = x + y;
  if (!Number.isFinite(s)) return false;
  const e = y - (s - x);
  return s < tol || (s === tol && e <= 0);
}
)JS";

/// Explicit conversion helpers enforcing ties-to-even rounding and integer
/// bounds.
/// @par Satisfies
/// REQ-WS-001-042
inline constexpr char kConvertRuntime[] = R"JS(function $Rne(x) {
  const ax = Math.abs(x);
  if (ax >= 4503599627370496) return x === 0 ? 0 : x;
  const t = Math.trunc(ax), d = ax - t;
  const u = d < 0.5 ? t : (d > 0.5 ? t + 1 : (t % 2 === 0 ? t : t + 1));
  return u === 0 ? 0 : (x < 0 ? -u : u);
}
function $F2i(r) { return $int(r); }
function $F2i64(r) {
  if (!Number.isFinite(r) || r < -9223372036854775808.0 || r >= 9223372036854775808.0)
    throw new RangeError("i64 out of range");
  return BigInt(r === 0 ? 0 : r);
}
function $I64ToInt(x) {
  if (x < -2147483648n || x > 2147483647n) throw new RangeError("int out of range");
  return $int(Number(x));
}
)JS";

/// Shared invocation budget counter check helpers.
/// @par Satisfies
/// REQ-WS-001-076
inline constexpr char kBudgetRuntime[] = R"JS(function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}
function $ChargeN(b, n) {
  if (n > b.left) throw new RangeError("budget exhausted");
  b.left -= n;
}
)JS";

/// Per-module-instance execution and re-entrancy flags.
/// @par Satisfies
/// REQ-WS-001-077
inline constexpr char kStateRuntime[] =
    R"JS(let $Active = false, $Reentered = false;
)JS";

/// Text bounds, collection operations, and iterative index-cursor equality
/// helpers.
/// @par Satisfies
/// REQ-WS-001-086
inline constexpr char kCollectionRuntime[] = R"JS(function $text(x) {
  if (typeof x !== "string") throw new TypeError("expected text");
  if (x.length > 2147483647) throw new RangeError("text out of range");
  return x;
}
function $List(b, items) {
  $ChargeN(b, items.length);
  return Object.freeze(items);
}
function $ListGet(xs, i) {
  if (i < 0 || i >= xs.length) return Object.freeze({ tag: "None" });
  return Object.freeze({ tag: "Some", value: xs[i] });
}
function $ListPush(b, xs, item) {
  $ChargeN(b, xs.length + 1);
  return Object.freeze([...xs, item]);
}
function $ListConcat(b, a, c) {
  $ChargeN(b, a.length + c.length);
  return Object.freeze(a.concat(c));
}
function $ListSlice(b, xs, s, e) {
  if (s < 0 || e < s || e > xs.length) return Object.freeze({ tag: "None" });
  $ChargeN(b, e - s);
  return Object.freeze({ tag: "Some", value: Object.freeze(xs.slice(s, e)) });
}
function $TextCodeAt(s, i) {
  if (i < 0 || i >= s.length) return Object.freeze({ tag: "None" });
  return Object.freeze({ tag: "Some", value: s.charCodeAt(i) });
}
function $TextConcat(b, a, c) {
  $ChargeN(b, a.length + c.length);
  return a + c;
}
function $TextSlice(b, s, a, e) {
  if (a < 0 || e < a || e > s.length) return Object.freeze({ tag: "None" });
  $ChargeN(b, e - a);
  return Object.freeze({ tag: "Some", value: s.slice(a, e) });
}
function $TextStarts(b, s, p) {
  if (p.length === 0) return true;
  if (p.length > s.length) return false;
  $ChargeN(b, p.length);
  return s.startsWith(p);
}
function $TextEnds(b, s, p) {
  if (p.length === 0) return true;
  if (p.length > s.length) return false;
  $ChargeN(b, p.length);
  return s.endsWith(p);
}
function $TextContains(b, s, p) {
  if (p.length === 0) return true;
  if (p.length > s.length) return false;
  $ChargeN(b, s.length);
  return s.includes(p);
}
function $Eq(b, left, right, type) {
  const stack = [];
  let a = left, c = right, t = type;
  for (;;) {
    let descend = true;
    if (t === "int" || t === "i64" || t === "bool" || t === "text") {
      if (a !== c) return false;
      descend = false;
    } else if (t[0] === "[") {
      if (a.length !== c.length) return false;
      if (a.length > 0) {
        stack.push({ a, c, elem: t.slice(1, -1), fields: null, i: 0, len: a.length });
      }
      descend = false;
    } else if (t.startsWith("Option<")) {
      $Charge(b);
      if (a.tag !== c.tag) return false;
      if (a.tag === "Some") { a = a.value; c = c.value; t = t.slice(7, -1); }
      else descend = false;
    } else if (t.startsWith("Result<")) {
      $Charge(b);
      if (a.tag !== c.tag) return false;
      const [okT, errT] = $SplitResult(t.slice(7, -1));
      t = a.tag === "Ok" ? okT : errT;
      a = a.value; c = c.value;
    } else {
      const spec = $Types[t];
      if (spec.kind === "record") {
        stack.push({ a, c, elem: "", fields: spec.fields, i: 0, len: spec.fields.length });
        descend = false;
      } else {
        $Charge(b);
        if (a.tag !== c.tag) return false;
        const pt = spec.variants[a.tag];
        if (pt !== null) { a = a.value; c = c.value; t = pt; }
        else descend = false;
      }
    }
    if (descend) continue;
    for (;;) {
      if (stack.length === 0) return true;
      const f = stack[stack.length - 1];
      if (f.i === f.len) { stack.pop(); continue; }
      $Charge(b);
      const idx = f.i++;
      if (f.fields === null) { a = f.a[idx]; c = f.c[idx]; t = f.elem; }
      else { const [k, ft] = f.fields[idx]; a = f.a[k]; c = f.c[k]; t = ft; }
      break;
    }
  }
}
)JS";

/// Synchronous capability invocation guard isolating traps and return checks.
/// @par Satisfies
/// REQ-WS-001-070
inline constexpr char kCallCapRuntime[] =
    R"JS(function $CallCap(b, cap, op, args, returnType) {
  $Charge(b);
  let raw;
  try {
    raw = Reflect.apply(cap[op], undefined, args);
  } catch (_) {
    throw new TypeError($Reentered ? "reentrant call" : "capability trap");
  }
  if ($Reentered) throw new TypeError("reentrant call");
  return $Check(b, raw, returnType);
}
)JS";

/// Closed-shape composite and capability snapshot validation helpers.
/// @par Satisfies
/// REQ-WS-001-059
inline constexpr char kBoundaryRuntime[] = R"JS(function $Plain(x) {
  if (typeof x !== "object" || x === null || Array.isArray(x)) return false;
  const p = Object.getPrototypeOf(x);
  return p === Object.prototype || p === null;
}
function $Prop(x, k) {
  const d = Object.getOwnPropertyDescriptor(x, k);
  if (!d || !Object.hasOwn(d, "value") || !d.enumerable)
    throw new TypeError("expected own enumerable data property");
  return d.value;
}
function $CheckCap(b, x, capName) {
  const ops = $Caps[capName];
  if (!ops) throw new TypeError("unknown capability " + capName);
  if (!$Plain(x) || Reflect.ownKeys(x).length !== ops.length)
    throw new TypeError("expected " + capName);
  const out = Object.create(null);
  for (const k of ops) {
    $Charge(b);
    const d = Object.getOwnPropertyDescriptor(x, k);
    if (!d || !Object.hasOwn(d, "value") || !d.enumerable || typeof d.value !== "function")
      throw new TypeError("expected capability operation " + k);
    Object.defineProperty(out, k, {
      value: d.value, enumerable: true, configurable: true, writable: true
    });
  }
  return Object.freeze(out);
}
function $SplitResult(inner) {
  let depth = 0;
  for (let i = 0; i < inner.length; i++) {
    const ch = inner[i];
    if (ch === "<" || ch === "[") depth++;
    else if (ch === ">" || ch === "]") depth--;
    else if (ch === "," && depth === 0)
      return [inner.slice(0, i).trim(), inner.slice(i + 1).trim()];
  }
  throw new TypeError("invalid Result type");
}
function $CheckUnion(b, x, variants) {
  if (!$Plain(x)) throw new TypeError("expected union");
  $Charge(b);
  const tag = $Prop(x, "tag");
  if (typeof tag !== "string" || !Object.hasOwn(variants, tag))
    throw new TypeError("invalid tag");
  const pt = variants[tag];
  if (Reflect.ownKeys(x).length !== (pt === null ? 1 : 2))
    throw new TypeError("unexpected keys");
  if (pt === null) return Object.freeze({ tag });
  const val = $Prop(x, "value");
  return Object.freeze({ tag, value: $Check(b, val, pt) });
}
function $Check(b, x, type) {
  if (type[0] === "[") {
    if (!Array.isArray(x)) throw new TypeError("expected " + type);
    const copy = [], n = x.length;
    for (let i = 0; i < n; i++) {
      $Charge(b);
      const d = Object.getOwnPropertyDescriptor(x, i);
      if (!d || !Object.hasOwn(d, "value")) throw new TypeError("expected data element");
      if (!d.enumerable) throw new TypeError("expected enumerable element");
      copy.push($Check(b, d.value, type.slice(1,-1)));
    }
    return Object.freeze(copy);
  }
  if (type === "int") return $int(x);
  if (type === "i64") return $i64(x);
  if (type === "f64") return $f64(x);
  if (type === "text") return $text(x);
  if (type === "bool") {
    if (typeof x !== "boolean") throw new TypeError("expected bool");
    return x;
  }
  if (type.startsWith("Option<"))
    return $CheckUnion(b, x, { None: null, Some: type.slice(7, -1) });
  if (type.startsWith("Result<")) {
    const [okT, errT] = $SplitResult(type.slice(7, -1));
    return $CheckUnion(b, x, { Ok: okT, Err: errT });
  }
  const spec = $Types[type];
  if (!spec) throw new TypeError("unknown type " + type);
  if (spec.kind === "record") {
    if (!$Plain(x) || Reflect.ownKeys(x).length !== spec.fields.length)
      throw new TypeError("expected " + type);
    const out = {};
    for (const [k, ft] of spec.fields) {
      $Charge(b);
      const v = $Prop(x, k);
      Object.defineProperty(out, k, {
        value: $Check(b, v, ft), enumerable: true, configurable: true, writable: true
      });
    }
    return Object.freeze(out);
  }
  return $CheckUnion(b, x, spec.variants);
}
)JS";

/// Build the complete capability-contained JavaScript runtime preamble for one
/// module.
/// @par Satisfies
/// REQ-WS-001-070
inline std::string runtimePreamble()
{
    std::string text;
    text.reserve(13312);
    text.append(kIntRuntime);
    text.append(kI64Runtime);
    text.append(kF64Runtime);
    text.append(kDivRemRuntime);
    text.append(kNearRuntime);
    text.append(kConvertRuntime);
    text.append(kBudgetRuntime);
    text.append(kStateRuntime);
    text.append(kBoundaryRuntime);
    text.append(kCallCapRuntime);
    text.append(kCollectionRuntime);
    return text;
}

/// Append one quoted name and type pair inside a record descriptor.
/// @par Satisfies
/// REQ-WS-001-059
inline void appendQuotedPair(std::string& out, const std::string& left,
    const std::string& right)
{
    out.append("[\"");
    out.append(left);
    out.append("\", \"");
    out.append(right);
    out.append("\"]");
}

/// Format one record descriptor entry for the module type table.
/// @par Satisfies
/// REQ-WS-001-059
inline void appendRecordSpec(
    std::string& out, const std::string& name,
    const std::vector<std::pair<std::string, std::string>>& fields)
{
    out.append("  ");
    out.append(name);
    out.append(": { kind: \"record\", fields: [");
    for (std::size_t i = 0; i < fields.size(); ++i) {
        if (i != 0) {
            out.append(", ");
        }
        appendQuotedPair(out, fields[i].first, fields[i].second);
    }
    out.append("] }");
}

/// Format one union descriptor entry for the module type table.
/// @par Satisfies
/// REQ-WS-001-059
inline void appendUnionSpec(
    std::string& out, const std::string& name,
    const std::vector<std::pair<std::string, std::string>>& variants)
{
    out.append("  ");
    out.append(name);
    out.append(": { kind: \"union\", variants: { ");
    for (std::size_t i = 0; i < variants.size(); ++i) {
        if (i != 0) {
            out.append(", ");
        }
        out.append(variants[i].first);
        out.append(": ");
        if (variants[i].second.empty()) {
            out.append("null");
        } else {
            out.append("\"");
            out.append(variants[i].second);
            out.append("\"");
        }
    }
    out.append(" } }");
}

/// Format one capability operation-name list for the module capability table.
/// @par Satisfies
/// REQ-WS-001-059
inline void appendCapabilitySpec(
    std::string& out, const std::string& name,
    const std::vector<std::pair<std::string, Signature>>& ops)
{
    out.append("  ");
    out.append(name);
    out.append(": [");
    for (std::size_t i = 0; i < ops.size(); ++i) {
        if (i != 0) {
            out.append(", ");
        }
        out.append("\"");
        out.append(ops[i].first);
        out.append("\"");
    }
    out.append("]");
}

} // namespace compiler
