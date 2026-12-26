#pragma once

namespace compiler {

/// Text bounds, collection operations, and iterative index-cursor equality
/// helpers.
/// @par Satisfies
/// REQ-WS-001-101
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
    } else if (t === "bytes") {
      if (a.length !== c.length) return false;
      for (let i = 0; i < a.length; i++) {
        $Charge(b);
        if (a[i] !== c[i]) return false;
      }
      descend = false;
    } else if (t[0] === "[") {
      if (a.length !== c.length) return false;
      if (a.length > 0) {
        stack.push({ a, c, elem: t.slice(1, -1), keyType: null, fields: null, i: 0, len: a.length });
      }
      descend = false;
    } else if (t.startsWith("Map<")) {
      if (a.length !== c.length) return false;
      if (a.length > 0) {
        const [kt, vt] = $SplitPair(t.slice(4, -1));
        stack.push({ a, c, elem: vt, keyType: kt, fields: null, i: 0, len: a.length });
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
      const [okT, errT] = $SplitPair(t.slice(7, -1));
      t = a.tag === "Ok" ? okT : errT;
      a = a.value; c = c.value;
    } else {
      const spec = $Types[t];
      if (spec.kind === "record") {
        stack.push({ a, c, elem: "", keyType: null, fields: spec.fields, i: 0, len: spec.fields.length });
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
      if (f.keyType !== null) {
        const ka = f.a[idx][0], kc = f.c[idx][0];
        if (f.keyType === "bytes") {
          if (ka.length !== kc.length) return false;
          for (let j = 0; j < ka.length; j++) {
            $Charge(b);
            if (ka[j] !== kc[j]) return false;
          }
        } else if (ka !== kc) return false;
        a = f.a[idx][1]; c = f.c[idx][1]; t = f.elem;
      } else if (f.fields === null) {
        a = f.a[idx]; c = f.c[idx]; t = f.elem;
      } else {
        const [k, ft] = f.fields[idx]; a = f.a[k]; c = f.c[k]; t = ft;
      }
      break;
    }
  }
}
)JS";

/// Byte sequence, strict UTF-8 codec, and canonical associative map runtime
/// helpers.
/// @par Satisfies
/// REQ-WS-001-104
inline constexpr char kBytesMapRuntime[] = R"JS(function $CmpKeyRaw(a, c, keyType) {
  if (keyType === "bytes") {
    const n = a.length < c.length ? a.length : c.length;
    for (let i = 0; i < n; i++) {
      if (a[i] !== c[i]) return a[i] < c[i] ? -1 : 1;
    }
    return a.length === c.length ? 0 : (a.length < c.length ? -1 : 1);
  }
  if (keyType === "bool") return a === c ? 0 : (a ? 1 : -1);
  return a === c ? 0 : (a < c ? -1 : 1);
}
function $CmpKey(b, a, c, keyType) {
  if (keyType !== "bytes") return $CmpKeyRaw(a, c, keyType);
  const n = a.length < c.length ? a.length : c.length;
  for (let i = 0; i < n; i++) {
    $Charge(b);
    if (a[i] !== c[i]) return a[i] < c[i] ? -1 : 1;
  }
  return a.length === c.length ? 0 : (a.length < c.length ? -1 : 1);
}
function $BytesGet(bs, i) {
  if (i < 0 || i >= bs.length) return Object.freeze({ tag: "None" });
  return Object.freeze({ tag: "Some", value: bs[i] });
}
function $BytesPush(b, bs, v) {
  if (v < 0 || v > 255) return Object.freeze({ tag: "None" });
  $ChargeN(b, bs.length + 1);
  const out = new Uint8Array(bs.length + 1);
  if (bs.length > 0) out.set(bs, 0);
  out[bs.length] = v;
  return Object.freeze({ tag: "Some", value: out });
}
function $BytesFromList(b, xs) {
  const n = xs.length;
  if (n === 0) return Object.freeze({ tag: "Some", value: new Uint8Array(0) });
  $ChargeN(b, n);
  const out = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const v = xs[i];
    if (v < 0 || v > 255) return Object.freeze({ tag: "None" });
    out[i] = v;
  }
  return Object.freeze({ tag: "Some", value: out });
}
function $BytesToList(b, bs) {
  const n = bs.length;
  if (n === 0) return Object.freeze([]);
  $ChargeN(b, n);
  const out = [];
  for (let i = 0; i < n; i++) out.push(bs[i]);
  return Object.freeze(out);
}
function $BytesConcat(b, a, c) {
  const n = a.length + c.length;
  if (n === 0) return new Uint8Array(0);
  $ChargeN(b, n);
  const out = new Uint8Array(n);
  if (a.length > 0) out.set(a, 0);
  if (c.length > 0) out.set(c, a.length);
  return out;
}
function $BytesSlice(b, bs, s, e) {
  if (s < 0 || e < s || e > bs.length) return Object.freeze({ tag: "None" });
  const n = e - s;
  if (n === 0) return Object.freeze({ tag: "Some", value: new Uint8Array(0) });
  $ChargeN(b, n);
  return Object.freeze({ tag: "Some", value: bs.slice(s, e) });
}
function $BytesFromUtf8(b, s) {
  const n = s.length;
  if (n === 0) return Object.freeze({ tag: "Some", value: new Uint8Array(0) });
  if (n > b.left) throw new RangeError("budget exhausted");
  let m = 0;
  for (let i = 0; i < n; i++) {
    const u = s.charCodeAt(i);
    if (u < 0x80) m += 1;
    else if (u < 0x800) m += 2;
    else if (u >= 0xD800 && u <= 0xDBFF) {
      if (i + 1 >= n) { $ChargeN(b, n); return Object.freeze({ tag: "None" }); }
      const lo = s.charCodeAt(i + 1);
      if (lo < 0xDC00 || lo > 0xDFFF) { $ChargeN(b, n); return Object.freeze({ tag: "None" }); }
      m += 4;
      i++;
    } else if (u >= 0xDC00 && u <= 0xDFFF) {
      $ChargeN(b, n);
      return Object.freeze({ tag: "None" });
    } else m += 3;
  }
  $ChargeN(b, m);
  const out = new Uint8Array(m);
  let j = 0;
  for (let i = 0; i < n; i++) {
    const u = s.charCodeAt(i);
    if (u < 0x80) out[j++] = u;
    else if (u < 0x800) {
      out[j++] = 0xC0 | (u >> 6);
      out[j++] = 0x80 | (u & 0x3F);
    } else if (u >= 0xD800 && u <= 0xDBFF) {
      const cp = 0x10000 + ((u - 0xD800) << 10) + (s.charCodeAt(++i) - 0xDC00);
      out[j++] = 0xF0 | (cp >> 18);
      out[j++] = 0x80 | ((cp >> 12) & 0x3F);
      out[j++] = 0x80 | ((cp >> 6) & 0x3F);
      out[j++] = 0x80 | (cp & 0x3F);
    } else {
      out[j++] = 0xE0 | (u >> 12);
      out[j++] = 0x80 | ((u >> 6) & 0x3F);
      out[j++] = 0x80 | (u & 0x3F);
    }
  }
  return Object.freeze({ tag: "Some", value: out });
}
function $BytesToUtf8(b, bs) {
  const n = bs.length;
  if (n === 0) return Object.freeze({ tag: "Some", value: "" });
  $ChargeN(b, n);
  let out = "";
  const chunk = [];
  let i = 0;
  while (i < n) {
    const b0 = bs[i++];
    let cp;
    if (b0 < 0x80) cp = b0;
    else if (b0 >= 0xC2 && b0 <= 0xDF) {
      if (i >= n) return Object.freeze({ tag: "None" });
      const b1 = bs[i++];
      if (b1 < 0x80 || b1 > 0xBF) return Object.freeze({ tag: "None" });
      cp = ((b0 & 0x1F) << 6) | (b1 & 0x3F);
    } else if (b0 >= 0xE0 && b0 <= 0xEF) {
      if (i + 1 >= n) return Object.freeze({ tag: "None" });
      const b1 = bs[i++], b2 = bs[i++];
      if (b1 < 0x80 || b1 > 0xBF || b2 < 0x80 || b2 > 0xBF) return Object.freeze({ tag: "None" });
      if (b0 === 0xE0 && b1 < 0xA0) return Object.freeze({ tag: "None" });
      if (b0 === 0xED && b1 >= 0xA0) return Object.freeze({ tag: "None" });
      cp = ((b0 & 0x0F) << 12) | ((b1 & 0x3F) << 6) | (b2 & 0x3F);
    } else if (b0 >= 0xF0 && b0 <= 0xF4) {
      if (i + 2 >= n) return Object.freeze({ tag: "None" });
      const b1 = bs[i++], b2 = bs[i++], b3 = bs[i++];
      if (b1 < 0x80 || b1 > 0xBF || b2 < 0x80 || b2 > 0xBF || b3 < 0x80 || b3 > 0xBF)
        return Object.freeze({ tag: "None" });
      if (b0 === 0xF0 && b1 < 0x90) return Object.freeze({ tag: "None" });
      if (b0 === 0xF4 && b1 >= 0x90) return Object.freeze({ tag: "None" });
      cp = ((b0 & 0x07) << 18) | ((b1 & 0x3F) << 12) | ((b2 & 0x3F) << 6) | (b3 & 0x3F);
    } else return Object.freeze({ tag: "None" });
    if (cp <= 0xFFFF) chunk.push(cp);
    else {
      const u = cp - 0x10000;
      chunk.push(0xD800 | (u >> 10), 0xDC00 | (u & 0x3FF));
    }
    if (chunk.length >= 2048) {
      out += String.fromCharCode.apply(null, chunk);
      chunk.length = 0;
    }
  }
  if (chunk.length > 0) out += String.fromCharCode.apply(null, chunk);
  return Object.freeze({ tag: "Some", value: out });
}
function $MapFind(b, m, key, keyType) {
  let lo = 0, hi = m.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    $Charge(b);
    const cmp = $CmpKey(b, m[mid][0], key, keyType);
    if (cmp === 0) return [true, mid];
    if (cmp < 0) lo = mid + 1;
    else hi = mid;
  }
  return [false, lo];
}
function $MapHas(b, m, key, keyType) {
  if (m.length === 0) return false;
  return $MapFind(b, m, key, keyType)[0];
}
function $MapGet(b, m, key, keyType) {
  if (m.length === 0) return Object.freeze({ tag: "None" });
  const [found, idx] = $MapFind(b, m, key, keyType);
  if (!found) return Object.freeze({ tag: "None" });
  return Object.freeze({ tag: "Some", value: m[idx][1] });
}
function $MapSet(b, m, key, val, keyType) {
  const [found, idx] = $MapFind(b, m, key, keyType);
  $ChargeN(b, found ? m.length : m.length + 1);
  const out = m.slice();
  const pair = Object.freeze([key, val]);
  if (found) out[idx] = pair;
  else out.splice(idx, 0, pair);
  return Object.freeze(out);
}
function $MapRemove(b, m, key, keyType) {
  if (m.length === 0) return m;
  const [found, idx] = $MapFind(b, m, key, keyType);
  if (!found) return m;
  $ChargeN(b, m.length - 1);
  const out = [];
  for (let i = 0; i < m.length; i++) {
    if (i !== idx) out.push(m[i]);
  }
  return Object.freeze(out);
}
function $MapKeys(b, m) {
  const n = m.length;
  if (n === 0) return Object.freeze([]);
  $ChargeN(b, n);
  const out = [];
  for (let i = 0; i < n; i++) out.push(m[i][0]);
  return Object.freeze(out);
}
function $MapValues(b, m) {
  const n = m.length;
  if (n === 0) return Object.freeze([]);
  $ChargeN(b, n);
  const out = [];
  for (let i = 0; i < n; i++) out.push(m[i][1]);
  return Object.freeze(out);
}
)JS";

} // namespace compiler
