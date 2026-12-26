#pragma once

#include "runtime_collections.hpp"

#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Signed 32-bit integer guard rejecting non-numbers and out-of-range values.
/// @par Satisfies
/// REQ-WS-001-027
inline constexpr char kIntRuntime[] = R"JS(// Warspite 0.5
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
/// REQ-WS-001-106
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
/// REQ-WS-001-108
inline constexpr char kStateRuntime[] =
    R"JS(let $Active = false, $Reentered = false;
)JS";

/// Synchronous capability invocation guard isolating traps and return checks.
/// @par Satisfies
/// REQ-WS-001-109
inline constexpr char kCallCapRuntime[] =
    R"JS(function $CallCap(b, cap, op, args, argTypes, returnType) {
  $Charge(b);
  const outArgs = argTypes ? args.map((v, i) => argTypes[i] ? $Out(b, v, argTypes[i]) : v) : args;
  let raw;
  try {
    raw = Reflect.apply(cap[op], undefined, outArgs);
  } catch (_) {
    throw new TypeError($Reentered ? "reentrant call" : "capability trap");
  }
  if ($Reentered) throw new TypeError("reentrant call");
  return $Check(b, raw, returnType);
}
)JS";

/// Closed-shape composite, bytes, map, and capability boundary helpers.
/// @par Satisfies
/// REQ-WS-001-107
inline constexpr char kBoundaryRuntime[] = R"JS(const $TAProto = Object.getPrototypeOf(Uint8Array.prototype);
const $TABuf = Object.getOwnPropertyDescriptor($TAProto, "buffer").get;
const $TALen = Object.getOwnPropertyDescriptor($TAProto, "length").get;
const $TAKeys = $TAProto.keys;
const $TASet = $TAProto.set;
const $MapEntries = Map.prototype.entries;
function $Plain(x) {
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
function $SplitPair(inner) {
  let depth = 0;
  for (let i = 0; i < inner.length; i++) {
    const ch = inner[i];
    if (ch === "<" || ch === "[") depth++;
    else if (ch === ">" || ch === "]") depth--;
    else if (ch === "," && depth === 0)
      return [inner.slice(0, i).trim(), inner.slice(i + 1).trim()];
  }
  throw new TypeError("invalid binary type");
}
function $CheckBytes(b, x) {
  if (typeof x !== "object" || x === null || Object.getPrototypeOf(x) !== Uint8Array.prototype)
    throw new TypeError("expected Uint8Array");
  $TAKeys.call(x);
  const buf = $TABuf.call(x);
  if (Object.getPrototypeOf(buf) !== ArrayBuffer.prototype)
    throw new TypeError("expected ArrayBuffer");
  const n = $TALen.call(x);
  $ChargeN(b, n);
  if (Reflect.ownKeys(x).length !== n)
    throw new TypeError("unexpected keys");
  const out = new Uint8Array(n);
  if (n > 0) $TASet.call(out, x);
  return out;
}
function $CheckMap(b, x, keyType, valType) {
  if (typeof x !== "object" || x === null || Object.getPrototypeOf(x) !== Map.prototype)
    throw new TypeError("expected Map");
  const it = $MapEntries.call(x);
  if (Reflect.ownKeys(x).length !== 0)
    throw new TypeError("unexpected keys");
  const pairs = [];
  for (const [rk, rv] of it) {
    $Charge(b);
    pairs.push([$Check(b, rk, keyType), $Check(b, rv, valType)]);
  }
  pairs.sort((p, q) => $CmpKeyRaw(p[0], q[0], keyType));
  for (let i = 1; i < pairs.length; i++) {
    if ($CmpKeyRaw(pairs[i - 1][0], pairs[i][0], keyType) === 0)
      throw new TypeError("duplicate map key");
  }
  for (let i = 0; i < pairs.length; i++) Object.freeze(pairs[i]);
  return Object.freeze(pairs);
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
    if (Reflect.ownKeys(x).length !== n + 1) throw new TypeError("unexpected keys");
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
  if (type === "bytes") return $CheckBytes(b, x);
  if (type === "bool") {
    if (typeof x !== "boolean") throw new TypeError("expected bool");
    return x;
  }
  if (type.startsWith("Option<"))
    return $CheckUnion(b, x, { None: null, Some: type.slice(7, -1) });
  if (type.startsWith("Result<")) {
    const [okT, errT] = $SplitPair(type.slice(7, -1));
    return $CheckUnion(b, x, { Ok: okT, Err: errT });
  }
  if (type.startsWith("Map<")) {
    const [kt, vt] = $SplitPair(type.slice(4, -1));
    return $CheckMap(b, x, kt, vt);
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
function $NeedsOut(type) {
  if (type === "bytes" || type.startsWith("Map<")) return true;
  if (type[0] === "[") return $NeedsOut(type.slice(1, -1));
  if (type.startsWith("Option<")) return $NeedsOut(type.slice(7, -1));
  if (type.startsWith("Result<")) {
    const [okT, errT] = $SplitPair(type.slice(7, -1));
    return $NeedsOut(okT) || $NeedsOut(errT);
  }
  const spec = $Types[type];
  return spec ? spec.clone : false;
}
function $Out(b, rootVal, rootType) {
  const stack = [];
  let val = rootVal, t = rootType, done = false;
  for (;;) {
    if (!done) {
      if (!$NeedsOut(t)) { done = true; continue; }
      if (t === "bytes") {
        const n = val.length;
        if (n > 0) $ChargeN(b, n);
        const copy = new Uint8Array(n);
        if (n > 0) copy.set(val, 0);
        val = copy;
        done = true;
        continue;
      }
      if (t[0] === "[") {
        stack.push({ kind: "list", src: val, dst: [], elem: t.slice(1, -1), i: 0 });
        done = true;
        val = null;
      } else if (t.startsWith("Map<")) {
        const [kt, vt] = $SplitPair(t.slice(4, -1));
        stack.push({ kind: "map", src: val, dst: new Map(), kt, vt, i: 0, pendingKey: null });
        done = true;
        val = null;
      } else if (t.startsWith("Option<")) {
        $Charge(b);
        if (val.tag === "None") { val = Object.freeze({ tag: "None" }); done = true; continue; }
        stack.push({ kind: "union", tag: "Some" });
        val = val.value;
        t = t.slice(7, -1);
        continue;
      } else if (t.startsWith("Result<")) {
        $Charge(b);
        const [okT, errT] = $SplitPair(t.slice(7, -1));
        const tag = val.tag;
        stack.push({ kind: "union", tag });
        val = val.value;
        t = tag === "Ok" ? okT : errT;
        continue;
      } else {
        const spec = $Types[t];
        if (spec.kind === "record") {
          stack.push({ kind: "record", src: val, dst: {}, fields: spec.fields, i: 0 });
          done = true;
          val = null;
        } else {
          $Charge(b);
          const tag = val.tag;
          const pt = spec.variants[tag];
          if (pt === null) { val = Object.freeze({ tag }); done = true; continue; }
          stack.push({ kind: "union", tag });
          val = val.value;
          t = pt;
          continue;
        }
      }
    }
    if (stack.length === 0) return val;
    const f = stack[stack.length - 1];
    if (f.kind === "union") {
      val = Object.freeze({ tag: f.tag, value: val });
      stack.pop();
      done = true;
      continue;
    }
    if (f.kind === "list") {
      if (f.i > 0 && val !== null) f.dst.push(val);
      if (f.i === f.src.length) {
        val = Object.freeze(f.dst);
        stack.pop();
        done = true;
        continue;
      }
      $Charge(b);
      val = f.src[f.i++];
      t = f.elem;
      done = false;
      continue;
    }
    if (f.kind === "map") {
      if (f.pendingKey !== null) {
        f.dst.set(f.pendingKey, val);
        f.pendingKey = null;
      }
      if (f.i === f.src.length) {
        val = f.dst;
        stack.pop();
        done = true;
        continue;
      }
      $Charge(b);
      const pair = f.src[f.i++];
      const rk = pair[0];
      if (f.kt === "bytes") {
        if (rk.length > 0) $ChargeN(b, rk.length);
        const kc = new Uint8Array(rk.length);
        if (rk.length > 0) kc.set(rk, 0);
        f.pendingKey = kc;
      } else {
        f.pendingKey = rk;
      }
      val = pair[1];
      t = f.vt;
      done = false;
      continue;
    }
    if (f.i > 0 && val !== null) {
      const prevName = f.fields[f.i - 1][0];
      Object.defineProperty(f.dst, prevName, {
        value: val, enumerable: true, configurable: true, writable: true
      });
    }
    if (f.i === f.fields.length) {
      val = Object.freeze(f.dst);
      stack.pop();
      done = true;
      continue;
    }
    $Charge(b);
    const [fn, ft] = f.fields[f.i++];
    val = f.src[fn];
    t = ft;
    done = false;
  }
}
)JS";

/// Build the complete capability-contained JavaScript runtime preamble for one
/// module.
/// @par Satisfies
/// REQ-WS-001-109
inline std::string runtimePreamble()
{
    std::string text;
    text.reserve(24576);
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
    text.append(kBytesMapRuntime);
    return text;
}

/// Append one quoted name and type pair inside a record descriptor.
/// @par Satisfies
/// REQ-WS-001-107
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
/// REQ-WS-001-107
inline void appendRecordSpec(
    std::string& out, const std::string& name,
    const std::vector<std::pair<std::string, std::string>>& fields,
    bool boundaryClone)
{
    out.append("  ");
    out.append(name);
    out.append(": { kind: \"record\", clone: ");
    out.append(boundaryClone ? "true" : "false");
    out.append(", fields: [");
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
/// REQ-WS-001-107
inline void appendUnionSpec(
    std::string& out, const std::string& name,
    const std::vector<std::pair<std::string, std::string>>& variants,
    bool boundaryClone)
{
    out.append("  ");
    out.append(name);
    out.append(": { kind: \"union\", clone: ");
    out.append(boundaryClone ? "true" : "false");
    out.append(", variants: { ");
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
/// REQ-WS-001-107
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
