"""Independent WS-001 outcome model for WP-08 generated differential testing.

Simulates the normative charge, validation, equality, conversion and
capability-dispatch rules of WS-001 sections 13-18, 34-41 and 59-64 so every
generated case carries an independently derived expectation: outcome value or
error category, exact budget_used and capability transcript content. No
expectation in this module is copied from observed backend output.
"""
import math
import re
from fractions import Fraction

BUDGET = 65536
INT_MIN, INT_MAX = -(1 << 31), (1 << 31) - 1
I64_MIN, I64_MAX = -(1 << 63), (1 << 63) - 1

RECORDS = {'Inner': [('x', 'int'), ('y', 'int')], 'Outer': [('a', 'int'), ('b', 'Inner')],
           'Pair': [('a', 'int'), ('b', 'bytes')],
           'EqPair': [('first', '[int]'), ('second', '[int]')]}
UNIONS = {'Option<int>': {'Some': 'int', 'None': None},
          'Option<bytes>': {'Some': 'bytes', 'None': None}}
CAPS = {'Clock': ('now_ms', 'i64'), 'Sink': ('send', 'int')}


class Trap(Exception):
    """A simulated trap carrying its WS-001 section 41 error category."""

    def __init__(self, category):
        super().__init__(category)
        self.category = category


def ch1(b):
    """Charge one per-unit event (section 39); trap when none remain."""
    if b[0] >= BUDGET:
        raise Trap('budget_exhausted')
    b[0] += 1


def chN(b, n):
    """Charge one bulk event of n units; the counter is unchanged on trap."""
    if n > BUDGET - b[0]:
        raise Trap('budget_exhausted')
    b[0] += n


def units(text):
    """Return the UTF-16 code units of a Python string."""
    raw = text.encode('utf-16-be', 'surrogatepass')
    return [int.from_bytes(raw[i:i + 2], 'big') for i in range(0, len(raw), 2)]


def vin(b, d, caps, t):
    """Validate one input value against type t, charging per WS-001 40/62/66."""
    if t in ('int', 'i64', 'f64', 'bool', 'text'):
        return vin_scalar(b, d, t)
    if t == 'bytes':
        return vin_bytes(b, d)
    if t == '[int]':
        return vin_list(b, d, caps)
    if t.startswith('Map<'):
        return vin_map(b, d, caps, t)
    if t.startswith('Option<'):
        return vin_union(b, d, caps, t)
    if t in CAPS:
        return vin_cap(b, d, t)
    return vin_record(b, d, caps, t)


def vin_scalar(b, d, t):
    """Validate one scalar input; scalar checks charge zero units."""
    if d.get('t') != t:
        raise Trap('invalid_data')
    if t == 'int':
        return vin_int(d)
    if t == 'i64':
        return vin_i64(d)
    if t == 'f64':
        return vin_f64(d)
    if t == 'bool':
        return vin_bool(d)
    return vin_text(d)


def vin_int(d):
    """Validate one int input against the signed 32-bit range (section 19)."""
    v = d.get('v')
    if type(v) is not int:
        raise Trap('invalid_data')
    if not INT_MIN <= v <= INT_MAX:
        raise Trap('range_error')
    return {'t': 'int', 'v': v}


def vin_i64(d):
    """Validate one i64 decimal string against the signed 64-bit range."""
    v = d.get('v')
    if type(v) is not str or not re.fullmatch(r'-?[0-9]+', v):
        raise Trap('invalid_data')
    if not I64_MIN <= int(v) <= I64_MAX:
        raise Trap('range_error')
    return {'t': 'i64', 'v': v}


def vin_f64(d):
    """Validate one finite f64 input (section 21)."""
    v = d.get('v')
    if type(v) is bool or not isinstance(v, (int, float)):
        raise Trap('invalid_data')
    if not math.isfinite(v):
        raise Trap('range_error')
    return {'t': 'f64', 'v': float(v)}


def vin_bool(d):
    """Validate one bool input."""
    v = d.get('v')
    if type(v) is not bool:
        raise Trap('invalid_data')
    return {'t': 'bool', 'v': v}


def vin_text(d):
    """Validate one text input given as code units or as a string."""
    if 'u16' in d:
        u = d['u16']
        if any(type(x) is not int or not 0 <= x <= 0xFFFF for x in u):
            raise Trap('invalid_data')
        return {'t': 'text', 'u16': list(u)}
    v = d.get('v')
    if not isinstance(v, str):
        raise Trap('invalid_data')
    return {'t': 'text', 'u16': units(v)}


def vin_bytes(b, d):
    """Validate one bytes input: tag, bulk copy charge, then extra keys."""
    if d.get('t') != 'bytes':
        raise Trap('invalid_data')
    chN(b, len(d['hex']) // 2)
    if set(d) - {'t', 'hex'}:
        raise Trap('invalid_data')
    return {'t': 'bytes', 'hex': d['hex']}


def vin_list(b, d, caps):
    """Validate one [int] input, charging one unit before each element."""
    if d.get('t') != 'list':
        raise Trap('invalid_data')
    out = []
    for e in d['v']:
        ch1(b)
        out.append(vin(b, e, caps, 'int'))
    return {'t': 'list', 'v': out}


def vin_record(b, d, caps, t):
    """Validate one record input: shape at zero, then declared field order."""
    if d.get('t') != 'record':
        raise Trap('invalid_data')
    fields = RECORDS[t]
    given = dict(d['fields'])
    if len(d['fields']) != len(fields) or set(given) != {n for n, _ in fields}:
        raise Trap('invalid_data')
    out = {}
    for n, ft in fields:
        ch1(b)
        out[n] = vin(b, given[n], caps, ft)
    return out


def vin_union(b, d, caps, t):
    """Validate one union input: charge one unit before inspecting the tag."""
    if d.get('t') != 'union':
        raise Trap('invalid_data')
    variants = UNIONS[t]
    ch1(b)
    tag = d.get('tag')
    if tag not in variants:
        raise Trap('invalid_data')
    pt = variants[tag]
    if pt is None:
        if set(d) != {'t', 'tag'}:
            raise Trap('invalid_data')
        return {'t': 'union', 'tag': tag}
    if set(d) != {'t', 'tag', 'value'}:
        raise Trap('invalid_data')
    return {'t': 'union', 'tag': tag, 'value': vin(b, d['value'], caps, pt)}


def skey(canon, kt):
    """Canonical sort key for map keys (WS-001 section 36 total order)."""
    return bytes.fromhex(canon['hex']) if kt == 'bytes' else canon['v']


def vin_map(b, d, caps, t):
    """Validate one map input; sort uncharged, then reject duplicate keys."""
    if d.get('t') != 'map':
        raise Trap('invalid_data')
    kt, vt = t[4:-1].split(', ')
    entries = []
    for k, v in d['entries']:
        ch1(b)
        entries.append((vin(b, k, caps, kt), vin(b, v, caps, vt)))
    entries.sort(key=lambda e: skey(e[0], kt))
    for i in range(1, len(entries)):
        if skey(entries[i - 1][0], kt) == skey(entries[i][0], kt):
            raise Trap('invalid_data')
    return {'kt': kt, 'e': entries}


def vin_cap(b, d, t):
    """Validate one capability input: shape at zero, then one unit per slot."""
    if d.get('t') != 'cap':
        raise Trap('invalid_data')
    op, _ = CAPS[t]
    ops = d.get('ops')
    if not isinstance(ops, dict) or set(ops) != {op}:
        raise Trap('invalid_data')
    ch1(b)
    if not isinstance(ops[op], list):
        raise Trap('invalid_data')


def vcmp(b, a, c, kt):
    """Charged key comparison for binary-search probes (section 61)."""
    if kt != 'bytes':
        return (a['v'] > c['v']) - (a['v'] < c['v'])
    ba, bc = bytes.fromhex(a['hex']), bytes.fromhex(c['hex'])
    for x, y in zip(ba, bc):
        ch1(b)
        if x != y:
            return -1 if x < y else 1
    return (len(ba) > len(bc)) - (len(ba) < len(bc))


def vfind(b, entries, key, kt):
    """Binary search with one charged probe per midpoint; index or -1."""
    lo, hi = 0, len(entries)
    while lo < hi:
        mid = lo + ((hi - lo) >> 1)
        ch1(b)
        c = vcmp(b, entries[mid][0], key, kt)
        if c == 0:
            return mid
        if c < 0:
            lo = mid + 1
        else:
            hi = mid
    return -1


def needs(t):
    """Whether outgoing cloning charges apply to type t (section 63)."""
    if t == 'bytes' or t.startswith('Map<') or t == '[bytes]':
        return True
    if t.startswith('Option<'):
        return needs(t[7:-1])
    return t == 'Pair'


def vout(b, val, t):
    """Charge outgoing boundary cloning per WS-001 sections 39/40/63."""
    if not needs(t):
        return
    if t == 'bytes':
        chN(b, len(val['hex']) // 2)
    elif t == '[bytes]':
        vout_list(b, val)
    elif t.startswith('Option<'):
        vout_option(b, val, t)
    elif t.startswith('Map<'):
        vout_map(b, val, t)
    else:
        vout_record(b, val, t)


def vout_list(b, val):
    """Clone one [bytes] output, charging one unit per element."""
    for e in val['v']:
        ch1(b)
        vout(b, e, 'bytes')


def vout_option(b, val, t):
    """Clone one Option output, charging one unit on the outer variant."""
    ch1(b)
    if val['tag'] == 'Some':
        vout(b, val['value'], t[7:-1])


def vout_map(b, val, t):
    """Clone one Map output, charging per entry plus non-empty bytes keys."""
    kt, vt = t[4:-1].split(', ')
    for k, v in val['e']:
        ch1(b)
        if kt == 'bytes' and k['hex']:
            chN(b, len(k['hex']) // 2)
        vout(b, v, vt)


def vout_record(b, val, t):
    """Clone one record output, charging one unit per declared field."""
    for n, ft in RECORDS[t]:
        ch1(b)
        vout(b, val[n], ft)


def veq(b, a, c, t):
    """Simulate structural equality charges (WS-001 sections 34 and 61)."""
    if t in ('int', 'i64', 'bool', 'text'):
        return a == c
    if t == 'bytes':
        return veq_bytes(b, a, c)
    if t == '[int]':
        return veq_list(b, a, c)
    if t.startswith('Option<'):
        return veq_union(b, a, c, t)
    if t.startswith('Map<'):
        return veq_map(b, a, c, t)
    return veq_record(b, a, c, t)


def veq_bytes(b, a, c):
    """Bytes equality: length check at zero, then one unit per byte."""
    ba, bc = bytes.fromhex(a['hex']), bytes.fromhex(c['hex'])
    if len(ba) != len(bc):
        return False
    for x, y in zip(ba, bc):
        ch1(b)
        if x != y:
            return False
    return True


def veq_list(b, a, c):
    """List equality: length check at zero, then one cursor step per element."""
    if len(a['v']) != len(c['v']):
        return False
    for x, y in zip(a['v'], c['v']):
        ch1(b)
        if not veq(b, x, y, 'int'):
            return False
    return True


def veq_union(b, a, c, t):
    """Union equality: one unit on the variant, tag check, then payload."""
    ch1(b)
    if a['tag'] != c['tag']:
        return False
    if a['tag'] == 'None':
        return True
    return veq(b, a['value'], c['value'], t[7:-1])


def veq_map(b, a, c, t):
    """Map equality: length check at zero, then one cursor step per entry."""
    kt, vt = t[4:-1].split(', ')
    if len(a['e']) != len(c['e']):
        return False
    for (ka, va), (kc, vc) in zip(a['e'], c['e']):
        ch1(b)
        if kt == 'bytes':
            if len(ka['hex']) != len(kc['hex']):
                return False
            if not veq_bytes(b, ka, kc):
                return False
        elif ka != kc:
            return False
        if not veq(b, va, vc, vt):
            return False
    return True


def veq_record(b, a, c, t):
    """Record equality: one cursor step per declared field, no node charge."""
    for n, ft in RECORDS[t]:
        ch1(b)
        if not veq(b, a[n], c[n], ft):
            return False
    return True


def utf8_encode(u16):
    """Encode UTF-16 units to RFC 3629 bytes; None on unpaired surrogates."""
    out = bytearray()
    i = 0
    while i < len(u16):
        u = u16[i]
        if 0xD800 <= u <= 0xDBFF:
            if i + 1 >= len(u16) or not 0xDC00 <= u16[i + 1] <= 0xDFFF:
                return None
            cp = 0x10000 + ((u - 0xD800) << 10) + (u16[i + 1] - 0xDC00)
            i += 2
        elif 0xDC00 <= u <= 0xDFFF:
            return None
        else:
            cp = u
            i += 1
        if cp < 0x80:
            out.append(cp)
        elif cp < 0x800:
            out += bytes([0xC0 | (cp >> 6), 0x80 | (cp & 0x3F)])
        elif cp < 0x10000:
            out += bytes([0xE0 | (cp >> 12), 0x80 | ((cp >> 6) & 0x3F), 0x80 | (cp & 0x3F)])
        else:
            out += bytes([0xF0 | (cp >> 18), 0x80 | ((cp >> 12) & 0x3F),
                          0x80 | ((cp >> 6) & 0x3F), 0x80 | (cp & 0x3F)])
    return bytes(out)


def utf8_decode(bs):
    """Decode strict RFC 3629 bytes to UTF-16 units; None when invalid."""
    u16 = []
    i = 0
    while i < len(bs):
        b0 = bs[i]
        if b0 < 0x80:
            u16.append(b0)
            i += 1
            continue
        seq = utf8_seq(bs, i)
        if seq is None:
            return None
        cp, step = seq
        i += step
        if cp < 0x10000:
            u16.append(cp)
        else:
            v = cp - 0x10000
            u16 += [0xD800 | (v >> 10), 0xDC00 | (v & 0x3FF)]
    return u16


def utf8_seq(bs, i):
    """Decode one multi-byte sequence at i; return (code point, length) or None."""
    b0 = bs[i]
    if 0xC2 <= b0 <= 0xDF:
        need, cp, lo = 1, b0 & 0x1F, 0x80
    elif 0xE0 <= b0 <= 0xEF:
        need, cp, lo = 2, b0 & 0x0F, 0x800
    elif 0xF0 <= b0 <= 0xF4:
        need, cp, lo = 3, b0 & 0x07, 0x10000
    else:
        return None
    if i + need >= len(bs):
        return None
    for j in range(1, need + 1):
        byte = bs[i + j]
        if not 0x80 <= byte <= 0xBF:
            return None
        cp = (cp << 6) | (byte & 0x3F)
    if cp < lo or 0xD800 <= cp <= 0xDFFF or cp > 0x10FFFF:
        return None
    return cp, need + 1


def contains_units(s, p):
    """Substring search over UTF-16 code unit sequences."""
    return any(s[i:i + len(p)] == p for i in range(len(s) - len(p) + 1))


def text_pred(b, s, p, kind):
    """Charged text predicate per WS-001 sections 34, 39 and 59."""
    if not p:
        return True
    if len(p) > len(s):
        return False
    if kind == 'contains':
        chN(b, len(s))
        return contains_units(s, p)
    chN(b, len(p))
    return s[:len(p)] == p if kind == 'starts' else s[len(s) - len(p):] == p


def dispatch(b, cs, args, tr, to_vm):
    """Simulate one capability call; args are (canon, type) pairs."""
    ch1(b)
    for canon, t in args:
        vout(b, canon, t)
    st = cs['script'][cs['pos']]
    cs['pos'] += 1
    if st['k'] == 'trap':
        raise Trap('capability_trap')
    if st['k'] == 're':
        raise Trap('reentrant_call')
    ret = vin(b, to_vm(st['v']), None, CAPS[cs['cap']][1])
    tr.append({'cap': cs['id'], 'op': CAPS[cs['cap']][0],
               'args': [c for c, _ in args], 'outcome': 'ok', 'value': ret})
    return ret


def body_add(b, vals, tr):
    """Checked integer addition for int or i64 operands (section 13)."""
    tag = vals[0]['t']
    lo, hi = (INT_MIN, INT_MAX) if tag == 'int' else (I64_MIN, I64_MAX)
    nums = [v['v'] if tag == 'int' else int(v['v']) for v in vals]
    s = nums[0] + nums[1]
    if not lo <= s <= hi:
        raise Trap('range_error')
    return {'t': tag, 'v': s if tag == 'int' else str(s)}


def body_div_i32(b, vals, tr):
    """Truncating int division with zero and minimum traps (section 14)."""
    x, y = vals[0]['v'], vals[1]['v']
    if y == 0 or (x == INT_MIN and y == -1):
        raise Trap('range_error')
    q = abs(x) // abs(y)
    return {'t': 'int', 'v': -q if (x < 0) != (y < 0) else q}


def body_f64_near(b, vals, tr):
    """Exact real tolerance comparison (section 16)."""
    a, c, tol = (Fraction(v['v']) for v in vals)
    if tol < 0:
        raise Trap('range_error')
    return {'t': 'bool', 'v': abs(a - c) <= tol}


def body_round(b, vals, tr, tag):
    """Ties-to-even rounding with target range guard (sections 17 and 18)."""
    lo, hi = (INT_MIN, INT_MAX) if tag == 'int' else (I64_MIN, I64_MAX)
    r = round(vals[0]['v'])
    if not lo <= r <= hi:
        raise Trap('range_error')
    return {'t': tag, 'v': r if tag == 'int' else str(r)}


def body_empty_loop(b, vals, tr):
    """Loop summation charging one unit per executed iteration."""
    total = 0
    for e in vals[0]['v']:
        ch1(b)
        total += e['v']
        if not INT_MIN <= total <= INT_MAX:
            raise Trap('range_error')
    return {'t': 'int', 'v': total}


def body_list_lit(b, vals, tr):
    chN(b, 3)
    return {'t': 'list', 'v': [{'t': 'int', 'v': v} for v in (1, 2, 3)]}


def body_list_push(b, vals, tr):
    xs = vals[0]['v']
    chN(b, len(xs) + 1)
    return {'t': 'list', 'v': xs + [{'t': 'int', 'v': 9}]}


def body_list_concat(b, vals, tr):
    a, c = vals[0]['v'], vals[1]['v']
    chN(b, len(a) + len(c))
    return {'t': 'list', 'v': a + c}


def body_list_slice_len(b, vals, tr):
    xs, s, e = vals[0]['v'], vals[1]['v'], vals[2]['v']
    if s < 0 or e < s or e > len(xs):
        return {'t': 'int', 'v': -1}
    chN(b, e - s)
    return {'t': 'int', 'v': e - s}


def body_list_get_or(b, vals, tr):
    xs, i = vals[0]['v'], vals[1]['v']
    return {'t': 'int', 'v': xs[i]['v'] if 0 <= i < len(xs) else -1}


def body_eq(b, vals, tr, t):
    """Structural equality call over the given type."""
    return {'t': 'bool', 'v': veq(b, vals[0], vals[1], t)}


def body_text_concat(b, vals, tr):
    a, c = vals[0]['u16'], vals[1]['u16']
    chN(b, len(a) + len(c))
    return {'t': 'text', 'u16': a + c}


def body_text_slice_len(b, vals, tr):
    u, s, e = vals[0]['u16'], vals[1]['v'], vals[2]['v']
    if s < 0 or e < s or e > len(u):
        return {'t': 'int', 'v': -1}
    chN(b, e - s)
    return {'t': 'int', 'v': e - s}


def body_text_pred(b, vals, tr, kind):
    return {'t': 'bool', 'v': text_pred(b, vals[0]['u16'], vals[1]['u16'], kind)}


def body_bytes_len(b, vals, tr):
    return {'t': 'int', 'v': len(vals[0]['hex']) // 2}


def body_bytes_id(b, vals, tr):
    return vals[0]


def body_bytes_from_list_len(b, vals, tr):
    xs = vals[0]['v']
    if not xs:
        return {'t': 'int', 'v': 0}
    chN(b, len(xs))
    bad = any(not 0 <= e['v'] <= 255 for e in xs)
    return {'t': 'int', 'v': -1 if bad else len(xs)}


def body_bytes_push_len(b, vals, tr):
    n, v = len(vals[0]['hex']) // 2, vals[1]['v']
    if not 0 <= v <= 255:
        return {'t': 'int', 'v': -1}
    chN(b, n + 1)
    return {'t': 'int', 'v': n + 1}


def body_bytes_concat_len(b, vals, tr):
    n = (len(vals[0]['hex']) + len(vals[1]['hex'])) // 2
    chN(b, n)
    return {'t': 'int', 'v': n}


def body_bytes_slice_len(b, vals, tr):
    n, s, e = len(vals[0]['hex']) // 2, vals[1]['v'], vals[2]['v']
    if s < 0 or e < s or e > n:
        return {'t': 'int', 'v': -1}
    chN(b, e - s)
    return {'t': 'int', 'v': e - s}


def body_bytes_enc_len(b, vals, tr):
    """UTF-8 encoding length with pre-check and lone-surrogate charge."""
    u = vals[0]['u16']
    if not u:
        return {'t': 'int', 'v': 0}
    if len(u) > BUDGET - b[0]:
        raise Trap('budget_exhausted')
    enc = utf8_encode(u)
    if enc is None:
        chN(b, len(u))
        return {'t': 'int', 'v': -1}
    chN(b, len(enc))
    return {'t': 'int', 'v': len(enc)}


def body_bytes_dec_len(b, vals, tr):
    bs = bytes.fromhex(vals[0]['hex'])
    if not bs:
        return {'t': 'int', 'v': 0}
    chN(b, len(bs))
    dec = utf8_decode(bs)
    return {'t': 'int', 'v': len(dec) if dec is not None else -1}


def body_map_find(b, vals, tr, kt):
    """Map contains_key call with the given key type."""
    return {'t': 'bool', 'v': vfind(b, vals[0]['e'], vals[1], kt) >= 0}


def body_map_set_len(b, vals, tr):
    m, k = vals[0], vals[1]
    idx = vfind(b, m['e'], k, 'int')
    n = len(m['e'])
    chN(b, n if idx >= 0 else n + 1)
    return {'t': 'int', 'v': n if idx >= 0 else n + 1}


def body_map_remove_len(b, vals, tr):
    m, k = vals[0], vals[1]
    if not m['e']:
        return {'t': 'int', 'v': 0}
    idx = vfind(b, m['e'], k, 'int')
    if idx < 0:
        return {'t': 'int', 'v': len(m['e'])}
    chN(b, len(m['e']) - 1)
    return {'t': 'int', 'v': len(m['e']) - 1}


def body_map_keys_len(b, vals, tr):
    n = len(vals[0]['e'])
    chN(b, n)
    return {'t': 'int', 'v': n}


def body_map_keys(b, vals, tr):
    entries = vals[0]['e']
    chN(b, len(entries))
    return {'t': 'list', 'v': [k for k, _ in entries]}


def body_map_id(b, vals, tr):
    return vals[0]


def body_match_opt(b, vals, tr):
    o = vals[0]
    return {'t': 'int', 'v': o['value']['v'] if o['tag'] == 'Some' else -1}


def body_opt_bytes_none(b, vals, tr):
    if vals[0]['v']:
        return {'t': 'union', 'tag': 'Some', 'value': {'t': 'bytes', 'hex': ''}}
    return {'t': 'union', 'tag': 'None'}


def body_rec_order(b, vals, tr):
    return {'t': 'int', 'v': vals[0]['a']['v']}


def body_pair_id(b, vals, tr):
    return vals[0]


def body_nested_rec(b, vals, tr):
    v = vals[0]['v']
    if v > INT_MAX - 2:
        raise Trap('range_error')
    return {'a': {'t': 'int', 'v': v},
            'b': {'x': {'t': 'int', 'v': v + 1}, 'y': {'t': 'int', 'v': v + 2}}}


def body_eq_pair_zero(b, vals, tr):
    return {'t': 'bool', 'v': veq(b, vals[1], vals[2], 'EqPair')}


def body_forward_six(b, caps, tr, to_vm):
    x = dispatch(b, caps[0], [], tr, to_vm)
    y = dispatch(b, caps[5], [], tr, to_vm)
    s = int(x['v']) + int(y['v'])
    if not I64_MIN <= s <= I64_MAX:
        raise Trap('range_error')
    return {'t': 'i64', 'v': str(s)}


def body_send_after_div(b, caps, tr, vals, to_vm):
    d = vals[2]['v']
    if d == 0:
        raise Trap('range_error')
    q = 1 if d == 1 else (-1 if d == -1 else 0)
    args = [(vals[1], 'bytes'), ({'t': 'int', 'v': q}, 'int')]
    return dispatch(b, caps[0], args, tr, to_vm)


def body_z_text_zero(b, vals, tr):
    s, p = vals[1]['u16'], vals[2]['u16']
    hit = (text_pred(b, s, p, 'starts') and text_pred(b, s, p, 'ends')
           and text_pred(b, s, p, 'contains'))
    return {'t': 'int', 'v': 0 if hit else 1}


def body_z_eq_zero(b, vals, tr):
    r = (veq(b, vals[1], vals[2], '[int]') and veq(b, vals[3], vals[4], 'bytes')
         and veq(b, vals[5], vals[6], 'Map<int, int>'))
    return {'t': 'bool', 'v': r}
