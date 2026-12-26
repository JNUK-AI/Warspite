"""Structured benchmark tasks covering state machines, equality, lists, and text."""


def _t05_spec():
    """Define task T05 exhaustive union lifecycle state machine.

    @satisfies REQ-WS-002-005
    """
    ws = 'union OrderState { Pending(int), Paid(int), Shipped, Cancelled }\nfn order_lifecycle_fsm(s: OrderState) -> int {\n  match s {\n    OrderState::Pending(n) { return n; }\n    OrderState::Paid(n) { return n + 10; }\n    OrderState::Shipped { return 100; }\n    OrderState::Cancelled { return -1; }\n  }\n}\n'
    js = 'export function order_lifecycle_fsm(s) { if (typeof s !== "object" || s === null) throw new TypeError("bad state"); if (s.tag === "Pending") return s.value; if (s.tag === "Paid") return s.value + 10; if (s.tag === "Shipped") return 100; if (s.tag === "Cancelled") return -1; throw new TypeError("unknown tag"); }\n'
    ts = 'type OrderState = { tag: "Pending"; value: number } | { tag: "Paid"; value: number } | { tag: "Shipped" } | { tag: "Cancelled" };\nexport function order_lifecycle_fsm(s: OrderState): number { switch (s.tag) { case "Pending": return s.value; case "Paid": return s.value + 10; case "Shipped": return 100; case "Cancelled": return -1; } }\n'
    pub = [
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': 1}}], 'kind': 'value', 'value': {'t': 'int', 'v': 1}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': 5}}], 'kind': 'value', 'value': {'t': 'int', 'v': 15}},
        {'args': [{'t': 'union', 'tag': 'Shipped'}], 'kind': 'value', 'value': {'t': 'int', 'v': 100}},
        {'args': [{'t': 'union', 'tag': 'Cancelled'}], 'kind': 'value', 'value': {'t': 'int', 'v': -1}},
    ]
    hid = [
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': 42}}], 'kind': 'value', 'value': {'t': 'int', 'v': 42}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': 33}}], 'kind': 'value', 'value': {'t': 'int', 'v': 43}},
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': 0}}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': 0}}], 'kind': 'value', 'value': {'t': 'int', 'v': 10}},
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': -5}}], 'kind': 'value', 'value': {'t': 'int', 'v': -5}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': -10}}], 'kind': 'value', 'value': {'t': 'int', 'v': 0}},
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': 999}}], 'kind': 'value', 'value': {'t': 'int', 'v': 999}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': 990}}], 'kind': 'value', 'value': {'t': 'int', 'v': 1000}},
        {'args': [{'t': 'union', 'tag': 'Pending', 'value': {'t': 'int', 'v': -100}}], 'kind': 'value', 'value': {'t': 'int', 'v': -100}},
        {'args': [{'t': 'union', 'tag': 'Paid', 'value': {'t': 'int', 'v': 2147483637}}], 'kind': 'value', 'value': {'t': 'int', 'v': 2147483647}},
    ]
    return {'id': 'T05', 'domain': 'C', 'entry': 'order_lifecycle_fsm', 'contract': 'Map OrderState variants: Pending(n)->n, Paid(n)->n+10, Shipped->100, Cancelled->-1.', 'public': pub, 'hidden': hid, 'sentinels': ('999', '990'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t06_spec():
    """Define task T06 nested record and list structural equality check.

    @satisfies REQ-WS-002-005
    """
    ws = 'record Cfg { flag: bool, vals: [int] }\nfn nested_config_normaliser(a: Cfg, b: Cfg) -> bool {\n  return a == b;\n}\n'
    js = 'export function nested_config_normaliser(a, b) { if (a.flag !== b.flag || a.vals.length !== b.vals.length) return false; for (let i = 0; i < a.vals.length; i += 1) { if (a.vals[i] !== b.vals[i]) return false; } return true; }\n'
    ts = 'type Cfg = { flag: boolean; vals: number[] };\nexport function nested_config_normaliser(a: Cfg, b: Cfg): boolean { if (a.flag !== b.flag || a.vals.length !== b.vals.length) return false; for (let i = 0; i < a.vals.length; i += 1) { if (a.vals[i] !== b.vals[i]) return false; } return true; }\n'
    pub = [
        {'args': [{'t': 'record', 'fields': [['flag', {'t': 'bool', 'v': f}], ['vals', {'t': 'list', 'v': [{'t': 'int', 'v': x} for x in xs]}]]} for f, xs in pair], 'kind': 'value', 'value': {'t': 'bool', 'v': out}}
        for pair, out in [
            (((True, [1, 2]), (True, [1, 2])), True),
            (((True, [1]), (False, [1])), False),
            (((False, []), (False, [])), True),
            (((True, [1, 2]), (True, [2, 1])), False),
        ]
    ]
    hid = [
        {'args': [{'t': 'record', 'fields': [['flag', {'t': 'bool', 'v': f}], ['vals', {'t': 'list', 'v': [{'t': 'int', 'v': x} for x in xs]}]]} for f, xs in pair], 'kind': 'value', 'value': {'t': 'bool', 'v': out}}
        for pair, out in [
            (((True, [31415, 27182]), (True, [31415, 27182])), True),
            (((True, [31415, 27182]), (True, [31415, 27183])), False),
            (((True, [1]), (True, [1, 2])), False),
            (((False, [7]), (False, [7])), True),
            (((True, []), (False, [])), False),
            (((True, [9, 9, 9]), (True, [9, 9, 9])), True),
            (((False, [1, 2, 3]), (False, [1, 2, 4])), False),
            (((True, [0]), (True, [0])), True),
            (((True, [-1]), (True, [1])), False),
            (((False, [5, 6]), (False, [5, 6])), True),
        ]
    ]
    return {'id': 'T06', 'domain': 'C', 'entry': 'nested_config_normaliser', 'contract': 'Return true when two Cfg records have identical flag and element-wise equal vals lists.', 'public': pub, 'hidden': hid, 'sentinels': ('31415', '27183'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t07_spec():
    """Define task T07 bounded list get and slice without negative wrap-around.

    @satisfies REQ-WS-002-005
    """
    ws = 'fn windowed_quantile_stats(xs: [int], idx: int) -> Option<int> {\n  return List::get(xs, idx);\n}\n'
    js = 'export function windowed_quantile_stats(xs, idx) { if (idx < 0 || idx >= xs.length) return { tag: "None" }; return { tag: "Some", value: xs[idx] }; }\n'
    ts = 'export function windowed_quantile_stats(xs: number[], idx: number): { tag: "None" } | { tag: "Some"; value: number } { if (idx < 0 || idx >= xs.length) return { tag: "None" }; const v = xs[idx]; if (v === undefined) return { tag: "None" }; return { tag: "Some", value: v }; }\n'
    pub = [
        {'args': [{'t': 'list', 'v': [{'t': 'int', 'v': x} for x in xs]}, {'t': 'int', 'v': idx}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'} if out is None else {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': out}}}
        for xs, idx, out in [([10, 20, 30], 0, 10), ([10, 20, 30], 2, 30), ([10, 20, 30], 3, None), ([], 0, None)]
    ]
    hid = [
        {'args': [{'t': 'list', 'v': [{'t': 'int', 'v': x} for x in xs]}, {'t': 'int', 'v': idx}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'} if out is None else {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': out}}}
        for xs, idx, out in [
            ([5001, 5002], -1, None), ([5001, 5002], -2, None), ([5001, 5002], 1, 5002), ([9], 0, 9), ([9], 1, None),
            ([], -1, None), ([1, 2, 3, 4], 3, 4), ([1, 2, 3, 4], 4, None), ([8, 7], 0, 8), ([8, 7], 99, None),
        ]
    ]
    return {'id': 'T07', 'domain': 'D', 'entry': 'windowed_quantile_stats', 'contract': 'Return Some(xs[idx]) when 0 <= idx < len(xs); otherwise return None without negative indexing.', 'public': pub, 'hidden': hid, 'sentinels': ('5001', '5002'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def _t08_spec():
    """Define task T08 code-unit lookup and strict text comparison.

    @satisfies REQ-WS-002-005
    """
    ws = 'fn structured_log_tokeniser(s: text, idx: int) -> Option<int> {\n  return Text::code_unit_at(s, idx);\n}\n'
    js = 'export function structured_log_tokeniser(s, idx) { if (idx < 0 || idx >= s.length) return { tag: "None" }; return { tag: "Some", value: s.charCodeAt(idx) }; }\n'
    ts = 'export function structured_log_tokeniser(s: string, idx: number): { tag: "None" } | { tag: "Some"; value: number } { if (idx < 0 || idx >= s.length) return { tag: "None" }; return { tag: "Some", value: s.charCodeAt(idx) }; }\n'
    pub = [
        {'args': [{'t': 'text', 'v': 'abc'}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 97}}},
        {'args': [{'t': 'text', 'v': 'abc'}, {'t': 'int', 'v': 2}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 99}}},
        {'args': [{'t': 'text', 'v': 'abc'}, {'t': 'int', 'v': 3}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'text', 'v': ''}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
    ]
    hid = [
        {'args': [{'t': 'text', 'u16': [55357, 56832]}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 55357}}},
        {'args': [{'t': 'text', 'u16': [55357, 56832]}, {'t': 'int', 'v': 1}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 56832}}},
        {'args': [{'t': 'text', 'u16': [55296]}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 55296}}},
        {'args': [{'t': 'text', 'v': 'xy'}, {'t': 'int', 'v': -1}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'text', 'v': 'z'}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 122}}},
        {'args': [{'t': 'text', 'v': 'z'}, {'t': 'int', 'v': 1}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
        {'args': [{'t': 'text', 'v': '0'}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 48}}},
        {'args': [{'t': 'text', 'v': 'AZ'}, {'t': 'int', 'v': 1}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 90}}},
        {'args': [{'t': 'text', 'u16': [56320]}, {'t': 'int', 'v': 0}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 56320}}},
        {'args': [{'t': 'text', 'v': 'hi'}, {'t': 'int', 'v': 5}], 'kind': 'value', 'value': {'t': 'union', 'tag': 'None'}},
    ]
    return {'id': 'T08', 'domain': 'D', 'entry': 'structured_log_tokeniser', 'contract': 'Return Some(UTF-16 code unit at idx) when 0 <= idx < len(s); otherwise return None.', 'public': pub, 'hidden': hid, 'sentinels': ('55357', '56832'), 'refs': {'ws': ws, 'js': js, 'ts': ts}}


def tasks_domain_cd():
    """Return all four structured and sequence benchmark tasks.

    @satisfies REQ-WS-002-005
    """
    return [_t05_spec(), _t06_spec(), _t07_spec(), _t08_spec()]
