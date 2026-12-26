"""Binary, canonical map, capability, and snapshot benchmark tasks."""


def _utf8_js_body(typed):
    """Build pure ECMAScript 2022 strict byte decoder body.

    @satisfies REQ-WS-002-006
    """
    sig = 'bs: Uint8Array): { tag: "None" } | { tag: "Some"; value: string }' if typed else 'bs)'
    return (
        f'export function binary_frame_utf8_codec({sig} {{\n'
        '  let out = "", i = 0;\n'
        '  while (i < bs.length) {\n'
        '    const b0 = bs[i] ?? 0;\n'
        '    if (b0 <= 0x7f) { out += String.fromCharCode(b0); i += 1; continue; }\n'
        '    if (b0 < 0xc2 || b0 > 0xf4) return { tag: "None" };\n'
        '    const n = b0 < 0xe0 ? 2 : (b0 < 0xf0 ? 3 : 4);\n'
        '    if (i + n > bs.length) return { tag: "None" };\n'
        '    let cp = b0 & (n === 2 ? 0x1f : (n === 3 ? 0x0f : 0x07));\n'
        '    for (let k = 1; k < n; k += 1) {\n'
        '      const bx = bs[i + k] ?? 0;\n'
        '      if ((bx & 0xc0) !== 0x80) return { tag: "None" };\n'
        '      cp = (cp << 6) | (bx & 0x3f);\n'
        '    }\n'
        '    const mn = n === 2 ? 0x80 : (n === 3 ? 0x800 : 0x10000);\n'
        '    if (cp < mn || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return { tag: "None" };\n'
        '    out += String.fromCodePoint(cp); i += n;\n'
        '  }\n'
        '  return { tag: "Some", value: out };\n'
        '}\n'
    )


def _t09_spec():
    """Define task T09 strict lossless byte-to-text decoding.

    @satisfies REQ-WS-002-006
    """
    ws = 'fn binary_frame_utf8_codec(bs: bytes) -> Option<text> { return Bytes::to_utf8(bs); }\n'
    pub = [
        {'args': [{'t': 'bytes', 'hex': '6869'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'v': 'hi'}}},
        {'args': [{'t': 'bytes', 'hex': ''}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'v': ''}}},
        {'args': [{'t': 'bytes', 'hex': 'c3a9'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'u16': [233]}}},
        {'args': [{'t': 'bytes', 'hex': 'e282ac'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'u16': [8364]}}},
    ]
    hid = [
        {'args': [{'t': 'bytes', 'hex': 'c0af'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': 'eda080'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': 'e282'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': 'f09f9880'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'u16': [55357, 56832]}}},
        {'args': [{'t': 'bytes', 'hex': 'ff'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': '80'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': 'f4908080'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'bytes', 'hex': '41'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'v': 'A'}}},
        {'args': [{'t': 'bytes', 'hex': 'c2a9'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'u16': [169]}}},
        {'args': [{'t': 'bytes', 'hex': '00'}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'text', 'u16': [0]}}},
    ]
    return {'id': 'T09', 'domain': 'E', 'entry': 'binary_frame_utf8_codec', 'contract': 'Decode strict RFC 3629 UTF-8 bytes into Option<text>; return None on invalid sequences without U+FFFD.', 'public': pub, 'hidden': hid, 'sentinels': ('c0af', 'eda080'), 'refs': {'ws': ws, 'js': _utf8_js_body(False), 'ts': _utf8_js_body(True)}}


def _t10_spec():
    """Define task T10 canonical byte-keyed map ordering and equality.

    @satisfies REQ-WS-002-006
    """
    ws = 'fn canonical_routing_table(a: Map<bytes, int>, b: Map<bytes, int>) -> bool { return a == b; }\n'
    js = 'function eqB(x, y) { if (x.length !== y.length) return false; for (let i = 0; i < x.length; i += 1) { if (x[i] !== y[i]) return false; } return true; }\nexport function canonical_routing_table(a, b) { const ea = Array.from(a.entries()), eb = Array.from(b.entries()); if (ea.length !== eb.length) return false; for (let i = 0; i < ea.length; i += 1) { if (!eqB(ea[i][0], eb[i][0]) || ea[i][1] !== eb[i][1]) return false; } return true; }\n'
    ts = 'function eqB(x: Uint8Array, y: Uint8Array): boolean { if (x.length !== y.length) return false; for (let i = 0; i < x.length; i += 1) { if (x[i] !== y[i]) return false; } return true; }\nexport function canonical_routing_table(a: Map<Uint8Array, number>, b: Map<Uint8Array, number>): boolean { const ea = Array.from(a.entries()), eb = Array.from(b.entries()); if (ea.length !== eb.length) return false; for (let i = 0; i < ea.length; i += 1) { const pa = ea[i], pb = eb[i]; if (!pa || !pb || !eqB(pa[0], pb[0]) || pa[1] !== pb[1]) return false; } return true; }\n'
    pub = [
        {'args': [{'t': 'map', 'entries': [[{'t': 'bytes', 'hex': k}, {'t': 'int', 'v': v}] for k, v in ps]} for ps in pair], 'kind': 'value', 'value': {'t': 'bool', 'v': out}}
        for pair, out in [
            (([('01', 1), ('02', 2)], [('02', 2), ('01', 1)]), True), (([], []), True),
            (([('01', 1)], [('01', 2)]), False), (([('01', 1)], []), False),
        ]
    ]
    hid = [
        {'args': [{'t': 'map', 'entries': [[{'t': 'bytes', 'hex': k}, {'t': 'int', 'v': v}] for k, v in ps]} for ps in pair], 'kind': 'value', 'value': {'t': 'bool', 'v': out}}
        for pair, out in [
            (([('0a0b', 777), ('01', 1)], [('01', 1), ('0a0b', 777)]), True), (([('0a0b', 777)], [('0a0c', 777)]), False),
            (([('ff', 0)], [('ff', 0)]), True), (([('0102', 5), ('01', 4)], [('01', 4), ('0102', 5)]), True),
            (([('0102', 5)], [('01', 5)]), False), (([('', 3)], [('', 3)]), True),
            (([('', 3)], [('', 4)]), False), (([('02', 2), ('03', 3)], [('03', 3), ('02', 2)]), True),
            (([('02', 2)], [('02', 2), ('03', 3)]), False), (([('aa', 9)], [('aa', 9)]), True),
        ]
    ]
    return {'id': 'T10', 'domain': 'E', 'entry': 'canonical_routing_table', 'contract': 'Return true when two canonical byte-keyed maps contain identical entries regardless of insertion order.', 'public': pub, 'hidden': hid, 'sentinels': ('0a0b', '777'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t11_spec():
    """Define task T11 capability confinement and non-reentrant dispatch.

    @satisfies REQ-WS-002-007
    """
    ws = 'capability Clock { fn now_ms() -> i64; }\nfn metered_audit_dispatch(c: Clock, delta: i64) -> i64 { return c.now_ms() + delta; }\n'
    js = 'const MN = -9223372036854775808n, MX = 9223372036854775807n;\nexport function metered_audit_dispatch(c, delta) { const v = c.now_ms() + delta; if (v < MN || v > MX) throw new RangeError("i64 out of range"); return v; }\n'
    ts = 'const MN = -9223372036854775808n, MX = 9223372036854775807n;\ntype Clock = { now_ms: () => bigint };\nexport function metered_audit_dispatch(c: Clock, delta: bigint): bigint { const v = c.now_ms() + delta; if (v < MN || v > MX) throw new RangeError("i64 out of range"); return v; }\n'
    pub = [
        {'args': [{'t': 'cap', 'id': cid, 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': nv}}]}}, {'t': 'i64', 'v': dv}], 'kind': 'value', 'value': {'t': 'i64', 'v': out}}
        for cid, nv, dv, out in [('c1', '100', '5', '105'), ('c2', '0', '0', '0'), ('c3', '50', '-10', '40'), ('c4', '1', '2', '3')]
    ]
    hid = [
        {'args': [{'t': 'cap', 'id': cid, 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': nv}}]}}, {'t': 'i64', 'v': dv}],
         **({'kind': 'trap', 'category': 'range_error'} if out is None else {'kind': 'value', 'value': {'t': 'i64', 'v': out}})}
        for cid, nv, dv, out in [
            ('h1', '86400123', '1', '86400124'), ('h2', '9223372036854775807', '1', None), ('h3', '10', '20', '30'),
            ('h4', '-5', '-5', '-10'), ('h5', '1000', '2000', '3000'), ('h6', '99', '1', '100'),
            ('h7', '7', '0', '7'), ('h8', '0', '-1', '-1'), ('h9', '42', '42', '84'), ('h10', '1234', '6', '1240'),
        ]
    ]
    return {'id': 'T11', 'domain': 'F', 'entry': 'metered_audit_dispatch', 'contract': 'Read c.now_ms() once and return checked signed 64-bit c.now_ms() + delta without ambient clock access.', 'public': pub, 'hidden': hid, 'sentinels': ('86400123', '86400124'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t12_spec():
    """Define task T12 defensive byte-sequence snapshot isolation.

    @satisfies REQ-WS-002-007
    """
    ws = 'fn defensive_snapshot_vault(bs: bytes) -> bytes { return Bytes::concat(bs, Bytes::empty()); }\n'
    js = 'export function defensive_snapshot_vault(bs) { return new Uint8Array(bs); }\n'
    ts = 'export function defensive_snapshot_vault(bs: Uint8Array): Uint8Array { return new Uint8Array(bs); }\n'
    pub = [{'args': [{'t': 'bytes', 'hex': h}], 'kind': 'value', 'value': {'t': 'bytes', 'hex': h}} for h in ('0102', '', 'ff', '00')]
    hid = [{'args': [{'t': 'bytes', 'hex': h}], 'kind': 'value', 'value': {'t': 'bytes', 'hex': h}} for h in ('deadbeef', '102030', '01', 'a5a5', '7f80', '01020304', 'cafe', '1122', '00ff', '99')]
    return {'id': 'T12', 'domain': 'F', 'entry': 'defensive_snapshot_vault', 'contract': 'Return an independent copy of the input byte sequence without aliasing caller storage.', 'public': pub, 'hidden': hid, 'sentinels': ('deadbeef', 'cafe'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def tasks_domain_e():
    """Return all binary and canonical map benchmark tasks.

    @satisfies REQ-WS-002-006
    """
    return [_t09_spec(), _t10_spec()]


def tasks_domain_f():
    """Return all capability and boundary snapshot benchmark tasks.

    @satisfies REQ-WS-002-007
    """
    return [_t11_spec(), _t12_spec()]
