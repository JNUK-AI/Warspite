"""WP-08 deterministic generated differential testing corpus.

Builds a reproducible batch of Warspite calls over the existing DIFF_SOURCE
functions. Every case carries an expectation derived independently by
tests.warspite_oracle from WS-001: outcome value or error category, exact
budget_used and capability transcript content. The same expectations drive
the bytecode virtual machine comparison and the generated JavaScript checks
appended to the existing Node script in test_06_bytecode_vm. Profiles select
exact volumes through WARSPITE_TEST_PROFILE (case-insensitive, default
Smoke); a fixed counter-based seed keeps every smaller profile a prefix of
larger ones.
"""
import json
import os

from tests.warspite_oracle import (
    BUDGET, CAPS, INT_MAX, INT_MIN, I64_MAX, I64_MIN, Trap, body_add,
    body_div_i32, body_eq, body_eq_pair_zero, body_bytes_concat_len,
    body_bytes_dec_len, body_bytes_enc_len, body_bytes_from_list_len,
    body_bytes_id, body_bytes_len, body_bytes_push_len, body_bytes_slice_len,
    body_empty_loop, body_f64_near, body_forward_six, body_list_concat,
    body_list_get_or, body_list_lit, body_list_push, body_list_slice_len,
    body_map_find, body_map_id, body_map_keys, body_map_keys_len,
    body_map_remove_len, body_map_set_len, body_match_opt, body_nested_rec,
    body_opt_bytes_none, body_pair_id, body_rec_order, body_round,
    body_send_after_div, body_text_concat, body_text_pred,
    body_text_slice_len, body_z_eq_zero, body_z_text_zero, ch1, units, vin,
    vout,
)

PROFILES = {'smoke': 100, 'standard': 1000, 'extended': 10000, 'release': 100000}
SEED = 0x5EED0802
MASK = (1 << 64) - 1
INTS = [INT_MIN, INT_MAX, -1, 0, 1, 2, 7, 100, -100, 65535, -65536]
I64S = [I64_MIN, I64_MAX, -1, 0, 1, 2, 1 << 62, -(1 << 62), 10 ** 18]
F64S = [0.0, 1.0, -1.0, 2.5, -2.5, 3.5, 0.5, 0.1, 1e-5, 2147483647.5,
        -2147483648.5, 9.223372036854776e18, -9.223372036854776e18, 1e300]
SMALL = [0, 1, 2, 3, 5, 8, -1, -2, 7]
HEXS = ['', '00', '01', '0102', 'ff', '010203', 'c0af', '61c3a9', 'eda080',
        'f4908080', 'e282ac', 'f09f9880', 'c3', '80']
TXTS = ['', 'a', 'ab', 'abc', 'hi', 'long', 'a\u00e9\u20ac', '\U0001F600',
        'x\uD800y', '\uD800', '\uD800\uDC00', 'ab\uD800']
SIGNATURES = {
    'add_i32': (('int', 'int'), 'int'), 'div_i32': (('int', 'int'), 'int'),
    'add_i64': (('i64', 'i64'), 'i64'), 'f64_near': (('f64', 'f64', 'f64'), 'bool'),
    'round_int': (('f64',), 'int'), 'round_i64': (('f64',), 'i64'),
    'empty_loop': (('[int]',), 'int'), 'list_lit': ((), '[int]'),
    'list_push': (('[int]',), '[int]'), 'list_concat': (('[int]', '[int]'), '[int]'),
    'list_slice_len': (('[int]', 'int', 'int'), 'int'),
    'list_get_or': (('[int]', 'int'), 'int'), 'list_eq': (('[int]', '[int]'), 'bool'),
    'text_concat': (('text', 'text'), 'text'),
    'text_slice_len': (('text', 'int', 'int'), 'int'),
    'text_starts': (('text', 'text'), 'bool'), 'text_ends': (('text', 'text'), 'bool'),
    'text_contains': (('text', 'text'), 'bool'),
    'bytes_len': (('bytes',), 'int'), 'bytes_id': (('bytes',), 'bytes'),
    'bytes_from_list_len': (('[int]',), 'int'),
    'bytes_push_len': (('bytes', 'int'), 'int'),
    'bytes_concat_len': (('bytes', 'bytes'), 'int'),
    'bytes_slice_len': (('bytes', 'int', 'int'), 'int'),
    'bytes_enc_len': (('text',), 'int'), 'bytes_dec_len': (('bytes',), 'int'),
    'bytes_eq': (('bytes', 'bytes'), 'bool'),
    'map_contains': (('Map<int, int>', 'int'), 'bool'),
    'map_contains_bytes': (('Map<bytes, int>', 'bytes'), 'bool'),
    'map_set_len': (('Map<int, int>', 'int', 'int'), 'int'),
    'map_remove_len': (('Map<int, int>', 'int'), 'int'),
    'map_keys_len': (('Map<int, int>',), 'int'), 'map_values_len': (('Map<int, int>',), 'int'),
    'map_keys': (('Map<bytes, int>',), '[bytes]'),
    'map_eq': (('Map<bytes, int>', 'Map<bytes, int>'), 'bool'),
    'map_id': (('Map<bytes, int>',), 'Map<bytes, int>'),
    'match_opt': (('Option<int>',), 'int'),
    'opt_eq': (('Option<int>', 'Option<int>'), 'bool'),
    'opt_bytes_none': (('bool',), 'Option<bytes>'),
    'rec_order': (('Pair',), 'int'), 'pair_id': (('Pair',), 'Pair'),
    'nested_rec': (('int',), 'Outer'),
    'eq_pair_zero': (('[int]', 'EqPair', 'EqPair'), 'bool'),
    'forward_six': (('Clock',) * 6, 'i64'),
    'send_after_div': (('Sink', 'bytes', 'int'), 'int'),
    'z_text_zero': (('[int]', 'text', 'text'), 'int'),
    'z_eq_zero': (('[int]', '[int]', '[int]', 'bytes', 'bytes',
                   'Map<int, int>', 'Map<int, int>'), 'bool'),
}


def profile():
    """Return the selected profile name and its exact case count."""
    name = os.environ.get('WARSPITE_TEST_PROFILE', 'smoke').strip().lower()
    if name not in PROFILES:
        raise ValueError(f'unknown WARSPITE_TEST_PROFILE {name!r}; choose from {sorted(PROFILES)}')
    return name, PROFILES[name]


class R:
    """Counter-based splitmix64 stream; case i depends only on i."""

    def __init__(self, index):
        self.state = (SEED ^ (index * 0x9E3779B97F4A7C15)) & MASK

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def int(self, bound):
        return self.next() % bound

    def pick(self, seq):
        return seq[self.int(len(seq))]


def ispec(v):
    return {'k': 'int', 'v': v}


def lspec(values):
    return {'k': 'list', 'v': [ispec(v) for v in values]}


def bspec(h):
    return {'k': 'bytes', 'h': h}


def tspec(s):
    return {'k': 'text', 'v': s}


def adv(vm, js):
    return {'k': 'adv', 'vm': vm, 'js': js}


def rlist(r, n=None):
    n = r.int(5) if n is None else n
    return [r.pick(SMALL) for _ in range(n)]


def to_vm(spec, caps=None):
    """Translate one neutral argument spec into its request JSON value."""
    k = spec['k']
    if k == 'adv':
        return spec['vm']
    if k in ('int', 'i64', 'f64', 'bool'):
        return {'t': k, 'v': spec['v']}
    if k == 'text':
        return {'t': 'text', 'u16': units(spec['v'])}
    if k == 'bytes':
        return {'t': 'bytes', 'hex': spec['h']}
    if k == 'list':
        return {'t': 'list', 'v': [to_vm(e, caps) for e in spec['v']]}
    if k == 'map':
        return {'t': 'map', 'entries': [[to_vm(a, caps), to_vm(c, caps)] for a, c in spec['e']]}
    if k == 'rec':
        return {'t': 'record', 'fields': [[n, to_vm(v, caps)] for n, v in spec['f']]}
    if k == 'uni':
        d = {'t': 'union', 'tag': spec['t']}
        if 'v' in spec:
            d['value'] = to_vm(spec['v'], caps)
        return d
    if k == 'cap':
        return cap_vm(caps[spec['i']])
    raise ValueError(f'unknown spec kind {k}')


def to_js(spec):
    """Return the JavaScript-data form of one neutral argument spec."""
    return spec['js'] if spec['k'] == 'adv' else spec


def cap_vm(cs):
    """Build the scripted capability request value for one cap spec."""
    op, _ = CAPS[cs['cap']]
    queue = []
    for st in cs['script']:
        if st['k'] == 'ok':
            queue.append({'ok': to_vm(st['v'])})
        elif st['k'] == 'trap':
            queue.append({'trap': 'boom'})
        else:
            queue.append({'reenter': {'fn': st['fn'], 'args': [to_vm(a) for a in st['args']],
                                      'swallow': True, 'fallback': to_vm(st['fb'])}})
    return {'t': 'cap', 'id': cs['id'], 'ops': {op: queue}}


def js_cap(cs):
    """Build the JavaScript harness data for one cap spec."""
    op, ret = CAPS[cs['cap']]
    script = []
    for st in cs['script']:
        if st['k'] == 'ok':
            script.append({'ok': to_js(st['v'])})
        elif st['k'] == 'trap':
            script.append({'trap': True})
        else:
            script.append({'re': {'fn': st['fn'], 'args': [to_js(a) for a in st['args']]}})
    return {'id': cs['id'], 'op': op, 'ret': ret, 'script': script}


def ok_exp(value, used, tr):
    return {'status': 'ok', 'value': value, 'budget_used': used, 'transcript': tr}


def err_exp(category, used, tr):
    return {'status': 'error', 'category': category, 'budget_used': used, 'transcript': tr}


def external(value):
    """Convert an internal composite to its canonical tagged JSON value."""
    if not isinstance(value, dict):
        return value
    if 'kt' in value and 'e' in value:
        return {'t': 'map', 'entries': [[external(k), external(v)] for k, v in value['e']]}
    if 't' not in value:
        return {'t': 'record', 'fields': [[n, external(v)] for n, v in value.items()]}
    if value['t'] == 'list':
        return {'t': 'list', 'v': [external(v) for v in value['v']]}
    if value['t'] == 'union' and 'value' in value:
        return {'t': 'union', 'tag': value['tag'], 'value': external(value['value'])}
    return value


def mkcase(fn, specs, caps, exp):
    """Assemble one generated case with VM call, JS data and expectation."""
    call = {'fn': fn, 'args': [to_vm(s, caps) for s in specs]}
    js = {'f': fn, 'a': [to_js(s) for s in specs],
          'caps': [js_cap(cs) for cs in caps], 'x': exp}
    return {'call': call, 'js': js, 'exp': exp}


def run_case(fn, specs, caps, body):
    """Validate inputs, charge entry, run the body, clone the output."""
    params, ret = SIGNATURES[fn]
    assert len(specs) == len(params)
    b = [0]
    tr = []
    try:
        vals = [vin(b, to_vm(s, caps), caps, t) for s, t in zip(specs, params)]
        ch1(b)
        value = body(b, vals, tr)
        vout(b, value, ret)
        exp = ok_exp(external(value), b[0], tr)
    except Trap as t:
        exp = err_exp(t.category, b[0], tr)
    return mkcase(fn, specs, caps, exp)


def int_map(r):
    """Build an int-keyed map spec with distinct keys (JS Map deduplicates)."""
    pool = [1, 2, 3, 4, 5]
    entries = []
    for _ in range(r.int(4)):
        entries.append([ispec(pool.pop(r.int(len(pool)))), ispec(r.int(100))])
    return {'k': 'map', 'kt': 'int', 'e': entries}


def bytes_map(r):
    """Build a bytes-keyed map spec; repeated keys exercise duplicate rejection."""
    keys = [r.pick(['01', '02', '03', '0102', '0103', 'ff']) for _ in range(r.int(4))]
    return {'k': 'map', 'kt': 'bytes', 'e': [[bspec(k), ispec(r.int(100))] for k in keys]}


def clock_cap(r, cid):
    """Build a Clock cap spec returning a scripted i64 value."""
    return {'id': cid, 'cap': 'Clock', 'pos': 0,
            'script': [{'k': 'ok', 'v': {'k': 'i64', 'v': str(r.pick(I64S))}}]}


def trap_cap(cid):
    return {'id': cid, 'cap': 'Clock', 'pos': 0, 'script': [{'k': 'trap'}]}


def re_cap(cid):
    """Build a Clock cap spec whose host callback reenters the module."""
    return {'id': cid, 'cap': 'Clock', 'pos': 0,
            'script': [{'k': 're', 'fn': 'add_i32', 'args': [ispec(1), ispec(2)],
                        'fb': {'k': 'i64', 'v': '0'}}]}


def sink_cap(r, cid, bad=False):
    """Build a Sink cap spec returning a scripted int (or a wrong-tagged value)."""
    ret = adv({'t': 'text', 'v': 'bad'}, tspec('bad')) if bad else ispec(r.int(100))
    return {'id': cid, 'cap': 'Sink', 'pos': 0, 'script': [{'k': 'ok', 'v': ret}]}


def fam_scalar(r):
    """Scalar arithmetic, division, tolerance and rounding calls."""
    v = r.int(6)
    if v == 0:
        specs = [ispec(r.pick(INTS)), ispec(r.pick(INTS))]
        if r.int(3) == 0:
            specs[r.int(2)] = adv({'t': 'bool', 'v': True}, {'k': 'bool', 'v': True})
        return run_case('add_i32', specs, [], body_add)
    if v == 1:
        specs = [ispec(r.pick(INTS)), ispec(r.pick([0, -1, 1, 2, -2, INT_MIN, 3]))]
        return run_case('div_i32', specs, [], body_div_i32)
    if v == 2:
        specs = [{'k': 'i64', 'v': str(r.pick(I64S))}, {'k': 'i64', 'v': str(r.pick(I64S))}]
        w = r.int(4)
        if w == 0:
            specs[r.int(2)] = adv({'t': 'int', 'v': 1}, ispec(1))
        elif w == 1:
            big = '99999999999999999999999'
            specs[r.int(2)] = adv({'t': 'i64', 'v': big}, {'k': 'i64', 'v': big})
        return run_case('add_i64', specs, [], body_add)
    if v == 3:
        specs = [{'k': 'f64', 'v': r.pick(F64S)} for _ in range(3)]
        return run_case('f64_near', specs, [], body_f64_near)
    if v == 4:
        body = lambda b, vals, tr: body_round(b, vals, tr, 'int')
        return run_case('round_int', [{'k': 'f64', 'v': r.pick(F64S)}], [], body)
    body = lambda b, vals, tr: body_round(b, vals, tr, 'i64')
    return run_case('round_i64', [{'k': 'f64', 'v': r.pick(F64S)}], [], body)


def fam_loop(r):
    """Loop summation with valid, overflowing and adverse element lists."""
    vals = rlist(r, r.int(9))
    specs = [lspec(vals)]
    if vals and r.int(4) == 0:
        specs[0]['v'][r.int(len(vals))] = adv({'t': 'text', 'v': 'x'}, tspec('x'))
    if vals and r.int(4) == 0:
        specs[0]['v'][r.int(len(vals))] = ispec(r.pick([INT_MAX, INT_MIN]))
    return run_case('empty_loop', specs, [], body_empty_loop)


def fam_list(r):
    """List intrinsic calls with in-range and out-of-bounds variants."""
    v = r.int(6)
    if v == 0:
        return run_case('list_lit', [], [], body_list_lit)
    a, c = rlist(r), rlist(r)
    if v == 1:
        return run_case('list_push', [lspec(a)], [], body_list_push)
    if v == 2:
        return run_case('list_concat', [lspec(a), lspec(c)], [], body_list_concat)
    if v == 3:
        specs = [lspec(a), ispec(r.int(7) - 2), ispec(r.int(7) - 2)]
        return run_case('list_slice_len', specs, [], body_list_slice_len)
    if v == 4:
        return run_case('list_get_or', [lspec(a), ispec(r.int(7) - 2)], [], body_list_get_or)
    if r.int(2) == 0:
        c = list(a)
    elif a:
        c = list(a)
        c[r.int(len(a))] += 1
    body = lambda b, vals, tr: body_eq(b, vals, tr, '[int]')
    return run_case('list_eq', [lspec(a), lspec(c)], [], body)


def fam_text(r):
    """Text intrinsic calls over UTF-16 code units including surrogates."""
    v = r.int(5)
    s, p = r.pick(TXTS), r.pick(TXTS)
    if v == 0:
        return run_case('text_concat', [tspec(s), tspec(p)], [], body_text_concat)
    if v == 1:
        specs = [tspec(s), ispec(r.int(6) - 1), ispec(r.int(6) - 1)]
        return run_case('text_slice_len', specs, [], body_text_slice_len)
    kind = ['starts', 'ends', 'contains'][v - 2]
    fn = {'starts': 'text_starts', 'ends': 'text_ends', 'contains': 'text_contains'}[kind]
    body = lambda b, vals, tr: body_text_pred(b, vals, tr, kind)
    return run_case(fn, [tspec(s), tspec(p)], [], body)


def fam_bytes(r):
    """Bytes and UTF-8 conversion calls with boundary adversities."""
    v = r.int(9)
    if v == 0:
        return run_case('bytes_len', [bspec(r.pick(HEXS))], [], body_bytes_len)
    if v == 1:
        return run_case('bytes_id', [bspec(r.pick(HEXS))], [], body_bytes_id)
    if v == 2:
        xs = [r.pick([0, 1, 127, 128, 255, 256, 300, -1]) for _ in range(r.int(5))]
        return run_case('bytes_from_list_len', [lspec(xs)], [], body_bytes_from_list_len)
    if v == 3:
        specs = [bspec(r.pick(HEXS)), ispec(r.pick([0, 9, 255, 256, 300, -1]))]
        return run_case('bytes_push_len', specs, [], body_bytes_push_len)
    if v == 4:
        specs = [bspec(r.pick(HEXS)), bspec(r.pick(HEXS))]
        return run_case('bytes_concat_len', specs, [], body_bytes_concat_len)
    if v == 5:
        specs = [bspec(r.pick(HEXS)), ispec(r.int(6) - 1), ispec(r.int(6) - 1)]
        return run_case('bytes_slice_len', specs, [], body_bytes_slice_len)
    if v == 6:
        return run_case('bytes_enc_len', [tspec(r.pick(TXTS))], [], body_bytes_enc_len)
    if v == 7:
        return run_case('bytes_dec_len', [bspec(r.pick(HEXS))], [], body_bytes_dec_len)
    a = r.pick(HEXS)
    c = a if r.int(2) == 0 else r.pick(HEXS)
    body = lambda b, vals, tr: body_eq(b, vals, tr, 'bytes')
    return run_case('bytes_eq', [bspec(a), bspec(c)], [], body)


def fam_map(r):
    """Map probe, mutation, projection and equality calls."""
    v = r.int(8)
    if v == 0:
        specs = [int_map(r), ispec(r.pick([1, 2, 3, 4, 5, 6]))]
        body = lambda b, vals, tr: body_map_find(b, vals, tr, 'int')
        return run_case('map_contains', specs, [], body)
    if v == 1:
        specs = [bytes_map(r), bspec(r.pick(['01', '02', '04', '0102', 'ff']))]
        body = lambda b, vals, tr: body_map_find(b, vals, tr, 'bytes')
        return run_case('map_contains_bytes', specs, [], body)
    if v == 2:
        specs = [int_map(r), ispec(r.pick([1, 2, 3, 6])), ispec(r.int(100))]
        return run_case('map_set_len', specs, [], body_map_set_len)
    if v == 3:
        specs = [int_map(r), ispec(r.pick([1, 2, 3, 6]))]
        return run_case('map_remove_len', specs, [], body_map_remove_len)
    if v == 4:
        fn = r.pick(['map_keys_len', 'map_values_len'])
        return run_case(fn, [int_map(r)], [], body_map_keys_len)
    if v == 5:
        return run_case('map_keys', [bytes_map(r)], [], body_map_keys)
    if v == 6:
        a = bytes_map(r)
        c = bytes_map(r)
        if r.int(2) == 0:
            c = {'k': 'map', 'kt': 'bytes', 'e': [list(e) for e in reversed(a['e'])]}
        body = lambda b, vals, tr: body_eq(b, vals, tr, 'Map<bytes, int>')
        return run_case('map_eq', [a, c], [], body)
    return run_case('map_id', [bytes_map(r)], [], body_map_id)


def fam_opt(r):
    """Option matching, equality and bytes-option output cloning calls."""
    v = r.int(4)
    if v == 0:
        spec = r.pick([{'k': 'uni', 't': 'Some', 'v': ispec(r.int(100))},
                       {'k': 'uni', 't': 'None'},
                       adv({'t': 'union', 'tag': 'Bogus'}, {'k': 'uni', 't': 'Bogus'}),
                       adv({'t': 'union', 'tag': 'Some'}, {'k': 'uni', 't': 'Some'}),
                       {'k': 'uni', 't': 'Some', 'v': adv({'t': 'text', 'v': 'x'}, tspec('x'))}])
        return run_case('match_opt', [spec], [], body_match_opt)
    if v == 1:
        a = r.pick([{'k': 'uni', 't': 'Some', 'v': ispec(r.int(3))}, {'k': 'uni', 't': 'None'}])
        c = r.pick([{'k': 'uni', 't': 'Some', 'v': ispec(r.int(3))}, {'k': 'uni', 't': 'None'}])
        body = lambda b, vals, tr: body_eq(b, vals, tr, 'Option<int>')
        return run_case('opt_eq', [a, c], [], body)
    if v == 2:
        return run_case('opt_bytes_none', [{'k': 'bool', 'v': bool(r.int(2))}], [],
                        body_opt_bytes_none)
    specs = [adv({'t': 'union', 'tag': 'Some'}, {'k': 'uni', 't': 'Some'}), {'k': 'uni', 't': 'None'}]
    body = lambda b, vals, tr: body_eq(b, vals, tr, 'Option<int>')
    return run_case('opt_eq', specs, [], body)


def fam_rec(r):
    """Record construction, field access, cloning and equality calls."""
    v = r.int(4)
    if v == 0:
        a, b = ispec(r.int(100)), bspec(r.pick(HEXS))
        fields = [['a', a], ['b', b]]
        if r.int(2) == 0:
            fields.reverse()
        spec = {'k': 'rec', 'n': 'Pair', 'f': fields}
        w = r.int(3)
        if w == 0:
            spec = adv({'t': 'record', 'fields': [['a', to_vm(a)]]},
                       {'k': 'rec', 'n': 'Pair', 'f': [['a', a]]})
        elif w == 1:
            spec = {'k': 'rec', 'n': 'Pair',
                    'f': [['a', adv({'t': 'text', 'v': 'bad'}, tspec('bad'))], ['b', b]]}
        return run_case('rec_order', [spec], [], body_rec_order)
    if v == 1:
        spec = {'k': 'rec', 'n': 'Pair',
                'f': [['a', ispec(r.int(100))], ['b', bspec(r.pick(HEXS))]]}
        return run_case('pair_id', [spec], [], body_pair_id)
    if v == 2:
        pick = r.pick([0, 5, INT_MAX - 2, INT_MAX - 1, INT_MAX, INT_MIN])
        return run_case('nested_rec', [ispec(pick)], [], body_nested_rec)
    def eqpair(first):
        return {'k': 'rec', 'n': 'EqPair',
                'f': [['first', lspec([first])], ['second', lspec([10, 20])]]}
    specs = [lspec([0] * r.int(4)), eqpair(r.int(3)), eqpair(r.int(3))]
    return run_case('eq_pair_zero', specs, [], body_eq_pair_zero)


def cap_clocks(r, v):
    """Build the six Clock cap specs for one forward_six variant."""
    caps = [clock_cap(r, f'c{i}') for i in range(6)]
    if v == 1:
        caps[5] = trap_cap('c5')
    elif v == 2:
        caps[0] = trap_cap('c0')
    elif v == 3:
        caps[0] = re_cap('cr')
    elif r.int(3) == 0:
        caps[r.int(4) + 1] = dict(caps[0])
    return caps


def fam_cap(r):
    """Capability forwarding, dispatch, aliasing and trap transcript calls."""
    v = r.int(6)
    if v < 4:
        caps = cap_clocks(r, v)
        specs = [{'k': 'cap', 'i': i} for i in range(6)]
        body = lambda b, vals, tr: body_forward_six(b, caps, tr, to_vm)
        return run_case('forward_six', specs, caps, body)
    if v == 4:
        caps = [sink_cap(r, 'cs')]
        specs = [{'k': 'cap', 'i': 0}, bspec(r.pick(HEXS)), ispec(r.pick([1, 2, -1, 0, 5]))]
        body = lambda b, vals, tr: body_send_after_div(b, caps, tr, vals, to_vm)
        return run_case('send_after_div', specs, caps, body)
    caps = [sink_cap(r, 'cs', bad=True)]
    specs = [{'k': 'cap', 'i': 0}, bspec('01'), ispec(1)]
    body = lambda b, vals, tr: body_send_after_div(b, caps, tr, vals, to_vm)
    return run_case('send_after_div', specs, caps, body)


def fam_logical(r):
    """Short-circuit logical chains over text predicates and equality."""
    if r.int(2) == 0:
        specs = [lspec([0] * r.int(4)), tspec(r.pick(TXTS)), tspec(r.pick(TXTS))]
        return run_case('z_text_zero', specs, [], body_z_text_zero)
    specs = [lspec([0] * r.int(4)), lspec(rlist(r)), lspec(rlist(r)),
             bspec(r.pick(HEXS)), bspec(r.pick(HEXS)), int_map(r), int_map(r)]
    return run_case('z_eq_zero', specs, [], body_z_eq_zero)


def fam_big(r):
    """Budget-exhaustion cases with large inputs (WS-001 section 39)."""
    v = r.int(4)
    if v == 0:
        specs = [tspec('a' * BUDGET), tspec('b')]
        body = lambda b, vals, tr: body_text_pred(b, vals, tr, 'contains')
        return run_case('text_contains', specs, [], body)
    if v == 1:
        specs = [tspec('a' * 40000), tspec('b' * 40000)]
        return run_case('text_concat', specs, [], body_text_concat)
    if v == 2:
        return run_case('bytes_enc_len', [tspec('a' * BUDGET)], [], body_bytes_enc_len)
    xs = [{'k': 'int', 'v': 0}] * BUDGET
    return run_case('empty_loop', [{'k': 'list', 'v': xs}], [], body_empty_loop)


FAMILIES = [fam_scalar, fam_loop, fam_list, fam_text, fam_bytes,
            fam_map, fam_opt, fam_rec, fam_cap, fam_logical]


def generate(count):
    """Build the deterministic corpus; case i is identical in every profile."""
    cases = []
    for i in range(count):
        r = R(i)
        cases.append(fam_big(r) if i % 5009 == 0 else FAMILIES[i % len(FAMILIES)](r))
    return cases


def scaled_timeout(count):
    """Scale technical subprocess timeouts with the profile volume."""
    return 60 + count // 50


def outcome_match(exp, got):
    """Compare one VM outcome record with its independent expectation."""
    if exp['status'] != got.get('status') or exp['budget_used'] != got.get('budget_used'):
        return False
    if exp['transcript'] != got.get('transcript'):
        return False
    if exp['status'] == 'error':
        return exp['category'] == got.get('category')
    return exp['value'] == got.get('value')


def check_outcomes(tc, cases, outcomes):
    """Compare all virtual machine outcomes with the independent expectations."""
    tc.assertEqual(len(outcomes), len(cases))
    bad = [(i, c['exp'], o) for i, (c, o) in enumerate(zip(cases, outcomes))
           if not outcome_match(c['exp'], o)]
    tc.assertEqual(bad[:5], [])


def run_generated(tc, bc):
    """Run the generated corpus on the VM; return the Node body and timeout."""
    name, count = profile()
    cases = generate(count)
    print(f'WP-08 profile {name}: {count} generated cases '
          f'(seed {SEED:#x}; smaller profiles are prefixes of larger ones)', flush=True)
    from tests.warspite_vm import run_bc_calls
    outcomes = run_bc_calls(bc, [c['call'] for c in cases], timeout=scaled_timeout(count))
    check_outcomes(tc, cases, outcomes)
    body = '\nconst GEN=' + json.dumps([c['js'] for c in cases]) + ';\n' + HARNESS
    return body, scaled_timeout(count)


HARNESS = r"""
function gBuild(sp, caps, tr) {
  const k = sp.k;
  if (k === 'adv') return gBuild(sp.js, caps, tr);
  if (k === 'int' || k === 'f64' || k === 'bool' || k === 'text') return sp.v;
  if (k === 'i64') return BigInt(sp.v);
  if (k === 'bytes') { const a = new Uint8Array(sp.h.length / 2);
    for (let i = 0; i < a.length; i++) a[i] = parseInt(sp.h.substr(i * 2, 2), 16); return a; }
  if (k === 'list') return sp.v.map(e => gBuild(e, caps, tr));
  if (k === 'map') return new Map(sp.e.map(p => [gBuild(p[0], caps, tr), gBuild(p[1], caps, tr)]));
  if (k === 'rec') { const o = {}; for (const p of sp.f) o[p[0]] = gBuild(p[1], caps, tr); return o; }
  if (k === 'uni') return sp.v === undefined ? { tag: sp.t } : { tag: sp.t, value: gBuild(sp.v, caps, tr) };
  if (k === 'cap') return gCap(caps[sp.i], tr);
  throw new Error('gen spec ' + k);
}
function gCap(cs, tr) {
  const o = {};
  o[cs.op] = function () {
    const st = cs.script[cs.pos++], args = Array.from(arguments);
    if (st.trap) throw new Error('boom');
    if (st.re) return m[st.re.fn](...st.re.args.map(a => gBuild(a, [], tr)));
    const v = gBuild(st.ok, [], tr);
    if (gTypeOk(v, cs.ret)) tr.push({ cap: cs.id, op: cs.op, args: args.map(gCanon), outcome: 'ok', value: gCanon(v) });
    return v;
  };
  return o;
}
function gTypeOk(v, t) {
  if (t === 'int') return typeof v === 'number' && Number.isInteger(v) && v >= -2147483648 && v <= 2147483647;
  return typeof v === 'bigint' && v >= -9223372036854775808n && v <= 9223372036854775807n;
}
function gCanon(v) {
  if (typeof v === 'boolean') return { t: 'bool', v: v };
  if (typeof v === 'number') return { t: 'int', v: v };
  if (typeof v === 'bigint') return { t: 'i64', v: String(v) };
  if (typeof v === 'string') { const u = []; for (let i = 0; i < v.length; i++) u.push(v.charCodeAt(i)); return { t: 'text', u16: u }; }
  if (v instanceof Uint8Array) { let h = ''; for (let i = 0; i < v.length; i++) h += v[i].toString(16).padStart(2, '0'); return { t: 'bytes', hex: h }; }
  if (Array.isArray(v)) return { t: 'list', v: v.map(gCanon) };
  if (v instanceof Map) return { t: 'map', entries: Array.from(v.entries()).map(p => [gCanon(p[0]), gCanon(p[1])]) };
  if (v && typeof v.tag === 'string') return v.value === undefined ? { t: 'union', tag: v.tag } : { t: 'union', tag: v.tag, value: gCanon(v.value) };
  return { t: 'record', fields: Object.keys(v).map(k => [k, gCanon(v[k])]) };
}
function gEq(a, c) {
  if (a === c) return true;
  if (typeof a !== typeof c || !a || !c || typeof a !== 'object') return false;
  if (Array.isArray(a) !== Array.isArray(c)) return false;
  const ka = Object.keys(a);
  if (ka.length !== Object.keys(c).length) return false;
  for (const k of ka) if (!gEq(a[k], c[k])) return false;
  return true;
}
function gCat(e) {
  const msg = String(e && e.message);
  if (msg === 'reentrant call') return 'reentrant_call';
  if (msg === 'capability trap') return 'capability_trap';
  if (msg === 'argument count') return 'argument_count';
  if (msg === 'budget exhausted') return 'budget_exhausted';
  if (e instanceof RangeError) return 'range_error';
  return 'invalid_data';
}
for (let gi = 0; gi < GEN.length; gi++) {
  const c = GEN[gi], tr = [];
  const caps = c.caps.map(cs => ({ id: cs.id, op: cs.op, ret: cs.ret, script: cs.script, pos: 0 }));
  let status = 'ok', value, cat;
  try { value = m[c.f](...c.a.map(sp => gBuild(sp, caps, tr))); }
  catch (e) { status = 'error'; cat = gCat(e); }
  const used = 65536 - globalThis.__warspiteLeft(), x = c.x;
  let bad = status !== x.status || used !== x.budget_used || !gEq(tr, x.transcript);
  if (!bad && status === 'ok') { const a = gCanon(value), e = x.value;
    bad = !gEq(a, e); }
  if (!bad && status === 'error') bad = cat !== x.category;
  if (bad) throw new Error('gen case ' + gi + ' ' + c.f + ': status ' + status + ' category ' + cat + ' used ' + used + ' expected ' + JSON.stringify(x));
}
"""
