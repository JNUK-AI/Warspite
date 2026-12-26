"""Numeric benchmark tasks covering checked integers, 64-bit math, and finite floats."""


def _t01_spec():
    """Define task T01 tiered invoice minor-unit arithmetic.

    @satisfies REQ-WS-002-004
    """
    ws = 'fn tiered_invoice_minor_units(a: int, b: int, c: int) -> int {\n  let sub = (a + b) - c;\n  if sub < 0 { return 0; }\n  if sub >= 5000 { return sub - 500; }\n  return sub;\n}\n'
    js = (
        'const I32_MIN = -2147483648, I32_MAX = 2147483647;\n'
        'function chk(x) { if (typeof x !== "number" || !Number.isInteger(x) || x < I32_MIN || x > I32_MAX) throw new RangeError("int out of range"); return x === 0 ? 0 : x; }\n'
        'export function tiered_invoice_minor_units(a, b, c) { const sub = chk(chk(chk(a) + chk(b)) - chk(c)); if (sub < 0) return 0; if (sub >= 5000) return chk(sub - 500); return sub; }\n'
    )
    ts = (
        'const I32_MIN = -2147483648, I32_MAX = 2147483647;\n'
        'function chk(x: number): number { if (!Number.isInteger(x) || x < I32_MIN || x > I32_MAX) throw new RangeError("int out of range"); return x === 0 ? 0 : x; }\n'
        'export function tiered_invoice_minor_units(a: number, b: number, c: number): number { const sub = chk(chk(chk(a) + chk(b)) - chk(c)); if (sub < 0) return 0; if (sub >= 5000) return chk(sub - 500); return sub; }\n'
    )
    pub = [
        {'args': [{'t': 'int', 'v': 1000}, {'t': 'int', 'v': 500}, {'t': 'int', 'v': 200}], 'kind': 'value', 'value': {'t': 'int', 'v': 1300}},
        {'args': [{'t': 'int', 'v': 3000}, {'t': 'int', 'v': 2500}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 5000}},
        {'args': [{'t': 'int', 'v': 100}, {'t': 'int', 'v': 50}, {'t': 'int', 'v': 300}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'int', 'v': 0}, {'t': 'int', 'v': 0}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
    ]
    hid = [
        {'args': [{'t': 'int', 'v': 2147483647}, {'t': 'int', 'v': 1}, {'t': 'int', 'v': 1}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'int', 'v': -2147483648}, {'t': 'int', 'v': -1}, {'t': 'int', 'v': 0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'int', 'v': 2147483647}, {'t': 'int', 'v': 0}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 2147483147}},
        {'args': [{'t': 'int', 'v': 5000}, {'t': 'int', 'v': 0}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 4500}},
        {'args': [{'t': 'int', 'v': 4999}, {'t': 'int', 'v': 0}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 4999}},
        {'args': [{'t': 'int', 'v': 10000}, {'t': 'int', 'v': 2000}, {'t': 'int', 'v': 7000}], 'kind': 'value', 'value': {'t': 'int', 'v': 4500}},
        {'args': [{'t': 'int', 'v': 100}, {'t': 'int', 'v': 200}, {'t': 'int', 'v': -2147483648}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'int', 'v': -1000}, {'t': 'int', 'v': 500}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'int', 'v': 2147483646}, {'t': 'int', 'v': 2}, {'t': 'int', 'v': 2}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'int', 'v': 12345}, {'t': 'int', 'v': 67890}, {'t': 'int', 'v': 1234}], 'kind': 'value', 'value': {'t': 'int', 'v': 78501}},
    ]
    return {'id': 'T01', 'domain': 'A', 'entry': 'tiered_invoice_minor_units', 'contract': 'Compute max(0, a + b - c) with checked 32-bit signed math; subtract 500 when total >= 5000.', 'public': pub, 'hidden': hid, 'sentinels': ('2147483647', '78501'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t02_spec():
    """Define task T02 exact 64-bit signed ledger reconciliation.

    @satisfies REQ-WS-002-004
    """
    ws = 'fn i64_ledger_reconcile(a: i64, b: i64, d: i64) -> i64 {\n  let sum = a + b;\n  return sum / d;\n}\n'
    js = (
        'const MN = -9223372036854775808n, MX = 9223372036854775807n;\n'
        'function chk(x) { if (typeof x !== "bigint" || x < MN || x > MX) throw new RangeError("i64 out of range"); return x; }\n'
        'export function i64_ledger_reconcile(a, b, d) { const s = chk(chk(a) + chk(b)), dv = chk(d); if (dv === 0n || (s === MN && dv === -1n)) throw new RangeError("i64 division trap"); return chk(s / dv); }\n'
    )
    ts = (
        'const MN = -9223372036854775808n, MX = 9223372036854775807n;\n'
        'function chk(x: bigint): bigint { if (x < MN || x > MX) throw new RangeError("i64 out of range"); return x; }\n'
        'export function i64_ledger_reconcile(a: bigint, b: bigint, d: bigint): bigint { const s = chk(chk(a) + chk(b)), dv = chk(d); if (dv === 0n || (s === MN && dv === -1n)) throw new RangeError("i64 division trap"); return chk(s / dv); }\n'
    )
    pub = [
        {'args': [{'t': 'i64', 'v': '10'}, {'t': 'i64', 'v': '20'}, {'t': 'i64', 'v': '5'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '6'}},
        {'args': [{'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '9'}, {'t': 'i64', 'v': '3'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '3'}},
        {'args': [{'t': 'i64', 'v': '7'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '2'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '3'}},
        {'args': [{'t': 'i64', 'v': '-10'}, {'t': 'i64', 'v': '4'}, {'t': 'i64', 'v': '2'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '-3'}},
    ]
    hid = [
        {'args': [{'t': 'i64', 'v': '9007199254740993'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '1'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '9007199254740993'}},
        {'args': [{'t': 'i64', 'v': '-9223372036854775808'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '-1'}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'i64', 'v': '9223372036854775807'}, {'t': 'i64', 'v': '1'}, {'t': 'i64', 'v': '1'}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'i64', 'v': '5'}, {'t': 'i64', 'v': '5'}, {'t': 'i64', 'v': '0'}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'i64', 'v': '-9223372036854775808'}, {'t': 'i64', 'v': '-1'}, {'t': 'i64', 'v': '1'}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'i64', 'v': '9007199254740992'}, {'t': 'i64', 'v': '3'}, {'t': 'i64', 'v': '1'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '9007199254740995'}},
        {'args': [{'t': 'i64', 'v': '100000000000000'}, {'t': 'i64', 'v': '100000000000000'}, {'t': 'i64', 'v': '100'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '2000000000000'}},
        {'args': [{'t': 'i64', 'v': '-7'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '2'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '-3'}},
        {'args': [{'t': 'i64', 'v': '9223372036854775807'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '1'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '9223372036854775807'}},
        {'args': [{'t': 'i64', 'v': '-9223372036854775807'}, {'t': 'i64', 'v': '0'}, {'t': 'i64', 'v': '-1'}], 'kind': 'value', 'value': {'t': 'i64', 'v': '9223372036854775807'}},
    ]
    return {'id': 'T02', 'domain': 'A', 'entry': 'i64_ledger_reconcile', 'contract': 'Compute checked signed 64-bit integer (a + b) / d truncating toward zero; trap on overflow or division by zero.', 'public': pub, 'hidden': hid, 'sentinels': ('9007199254740993', '9223372036854775808'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t03_spec():
    """Define task T03 finite floating-point tolerance and ties-to-even rounding.

    @satisfies REQ-WS-002-004
    """
    ws = 'fn sensor_drift_tolerance(a: f64, b: f64, tol: f64) -> int {\n  if F64::near(a, b, tol) { return Int::round_f64(a); }\n  return Int::round_f64(b);\n}\n'
    js = (
        'function fin(x) { if (typeof x !== "number" || !Number.isFinite(x)) throw new RangeError("non-finite"); return x === 0 ? 0 : x; }\n'
        'function rne(x) { fin(x); const a = Math.abs(x), f = Math.floor(a), frac = a - f; const m = frac < 0.5 ? f : (frac > 0.5 ? f + 1 : (f % 2 === 0 ? f : f + 1)); const r = x < 0 ? -m : m; if (r < -2147483648 || r > 2147483647) throw new RangeError("int out of range"); return r === 0 ? 0 : r; }\n'
        'export function sensor_drift_tolerance(a, b, tol) { const x = fin(a), y = fin(b), t = fin(tol); if (t < 0) throw new RangeError("negative tolerance"); return Math.abs(x - y) <= t ? rne(x) : rne(y); }\n'
    )
    ts = (
        'function fin(x: number): number { if (!Number.isFinite(x)) throw new RangeError("non-finite"); return x === 0 ? 0 : x; }\n'
        'function rne(x: number): number { fin(x); const a = Math.abs(x), f = Math.floor(a), frac = a - f; const m = frac < 0.5 ? f : (frac > 0.5 ? f + 1 : (f % 2 === 0 ? f : f + 1)); const r = x < 0 ? -m : m; if (r < -2147483648 || r > 2147483647) throw new RangeError("int out of range"); return r === 0 ? 0 : r; }\n'
        'export function sensor_drift_tolerance(a: number, b: number, tol: number): number { const x = fin(a), y = fin(b), t = fin(tol); if (t < 0) throw new RangeError("negative tolerance"); return Math.abs(x - y) <= t ? rne(x) : rne(y); }\n'
    )
    pub = [
        {'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.25}, {'t': 'f64', 'v': 0.5}], 'kind': 'value', 'value': {'t': 'int', 'v': 1}},
        {'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 4.0}, {'t': 'f64', 'v': 0.5}], 'kind': 'value', 'value': {'t': 'int', 'v': 4}},
        {'args': [{'t': 'f64', 'v': 0.0}, {'t': 'f64', 'v': 0.0}, {'t': 'f64', 'v': 0.0}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'f64', 'v': 3.2}, {'t': 'f64', 'v': 3.1}, {'t': 'f64', 'v': 0.5}], 'kind': 'value', 'value': {'t': 'int', 'v': 3}},
    ]
    hid = [
        {'args': [{'t': 'f64', 'v': 2.5}, {'t': 'f64', 'v': 2.5}, {'t': 'f64', 'v': 0.1}], 'kind': 'value', 'value': {'t': 'int', 'v': 2}},
        {'args': [{'t': 'f64', 'v': 3.5}, {'t': 'f64', 'v': 3.5}, {'t': 'f64', 'v': 0.1}], 'kind': 'value', 'value': {'t': 'int', 'v': 4}},
        {'args': [{'t': 'f64', 'v': -2.5}, {'t': 'f64', 'v': -2.5}, {'t': 'f64', 'v': 0.1}], 'kind': 'value', 'value': {'t': 'int', 'v': -2}},
        {'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': -0.5}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 'NaN'}, {'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 'Infinity'}, {'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 1e308}, {'t': 'f64', 'v': -1e308}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 0.5}, {'t': 'f64', 'v': 0.5}, {'t': 'f64', 'v': 0.0}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'f64', 'v': -0.5}, {'t': 'f64', 'v': -0.5}, {'t': 'f64', 'v': 0.0}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'f64', 'v': 1.5}, {'t': 'f64', 'v': 1.5}, {'t': 'f64', 'v': 0.0}], 'kind': 'value', 'value': {'t': 'int', 'v': 2}},
    ]
    return {'id': 'T03', 'domain': 'B', 'entry': 'sensor_drift_tolerance', 'contract': 'If finite a and b are within non-negative finite tol, return ties-to-even rounded a; else rounded b.', 'public': pub, 'hidden': hid, 'sentinels': ('1e+308', 'Infinity'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t04_spec():
    """Define task T04 metric energy trapezoid integrator with 64-bit narrowing check.

    @satisfies REQ-WS-002-004
    """
    ws = 'fn energy_budget_integrator(p1_w: f64, p2_w: f64, dt_s: f64) -> i64 {\n  let avg_w = (p1_w + p2_w) / 2.0;\n  return I64::round_f64(avg_w * dt_s);\n}\n'
    js = (
        'function fin(x) { if (typeof x !== "number" || !Number.isFinite(x)) throw new RangeError("non-finite"); return x === 0 ? 0 : x; }\n'
        'export function energy_budget_integrator(p1_w, p2_w, dt_s) { const avg = fin((fin(p1_w) + fin(p2_w)) / 2.0), e = fin(avg * fin(dt_s)); const a = Math.abs(e), f = Math.floor(a), frac = a - f; const m = frac < 0.5 ? f : (frac > 0.5 ? f + 1 : (f % 2 === 0 ? f : f + 1)); const r = e < 0 ? -m : m; if (r < -9223372036854775808.0 || r >= 9223372036854775808.0) throw new RangeError("i64 out of range"); return BigInt(r); }\n'
    )
    ts = (
        'function fin(x: number): number { if (!Number.isFinite(x)) throw new RangeError("non-finite"); return x === 0 ? 0 : x; }\n'
        'export function energy_budget_integrator(p1_w: number, p2_w: number, dt_s: number): bigint { const avg = fin((fin(p1_w) + fin(p2_w)) / 2.0), e = fin(avg * fin(dt_s)); const a = Math.abs(e), f = Math.floor(a), frac = a - f; const m = frac < 0.5 ? f : (frac > 0.5 ? f + 1 : (f % 2 === 0 ? f : f + 1)); const r = e < 0 ? -m : m; if (r < -9223372036854775808.0 || r >= 9223372036854775808.0) throw new RangeError("i64 out of range"); return BigInt(r); }\n'
    )
    pub = [
        {'args': [{'t': 'f64', 'v': 10.0}, {'t': 'f64', 'v': 20.0}, {'t': 'f64', 'v': 2.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '30'}},
        {'args': [{'t': 'f64', 'v': 0.0}, {'t': 'f64', 'v': 0.0}, {'t': 'f64', 'v': 5.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '0'}},
        {'args': [{'t': 'f64', 'v': 4.0}, {'t': 'f64', 'v': 6.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '5'}},
        {'args': [{'t': 'f64', 'v': 100.0}, {'t': 'f64', 'v': 100.0}, {'t': 'f64', 'v': 3.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '300'}},
    ]
    hid = [
        {'args': [{'t': 'f64', 'v': 9223372036854775808.0}, {'t': 'f64', 'v': 9223372036854775808.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 'NaN'}, {'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 2.5}, {'t': 'f64', 'v': 2.5}, {'t': 'f64', 'v': 1.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '2'}},
        {'args': [{'t': 'f64', 'v': 3.5}, {'t': 'f64', 'v': 3.5}, {'t': 'f64', 'v': 1.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '4'}},
        {'args': [{'t': 'f64', 'v': 1e308}, {'t': 'f64', 'v': 1e308}, {'t': 'f64', 'v': 1.0}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 2.0}, {'t': 'f64', 'v': 'Infinity'}], 'kind': 'trap', 'category': 'range_error'},
        {'args': [{'t': 'f64', 'v': -10.0}, {'t': 'f64', 'v': -10.0}, {'t': 'f64', 'v': 2.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '-20'}},
        {'args': [{'t': 'f64', 'v': 7.5}, {'t': 'f64', 'v': 7.5}, {'t': 'f64', 'v': 1.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '8'}},
        {'args': [{'t': 'f64', 'v': 1024.0}, {'t': 'f64', 'v': 2048.0}, {'t': 'f64', 'v': 4.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '6144'}},
        {'args': [{'t': 'f64', 'v': -9223372036854775808.0}, {'t': 'f64', 'v': -9223372036854775808.0}, {'t': 'f64', 'v': 1.0}], 'kind': 'value', 'value': {'t': 'i64', 'v': '-9223372036854775808'}},
    ]
    return {'id': 'T04', 'domain': 'B', 'entry': 'energy_budget_integrator', 'contract': 'Integrate ((p1_w + p2_w) / 2.0) * dt_s in joules using finite float64 and ties-to-even narrowing to signed 64-bit integer.', 'public': pub, 'hidden': hid, 'sentinels': ('6144', '9223372036854775808'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def tasks_domain_ab():
    """Return all four numeric and floating-point benchmark tasks.

    @satisfies REQ-WS-002-004
    """
    return [_t01_spec(), _t02_spec(), _t03_spec(), _t04_spec()]
