"""Binary-mode bytecode and virtual machine differential test helpers."""
import json
import subprocess

from verification.driver import compiler_path


DIFF_SOURCE = r"""
record Inner { x: int, y: int }
record Outer { a: int, b: Inner }
record Pair { a: int, b: bytes }
record EqPair { first: [int], second: [int] }
union Tag { Num(int), Txt(text), Empty }
capability Clock { fn now_ms() -> i64; }
capability Sink { fn send(data: bytes, n: int) -> int; }

fn add_i32(a: int, b: int) -> int { return a + b; }
fn div_i32(a: int, b: int) -> int { return a / b; }
fn add_i64(a: i64, b: i64) -> i64 { return a + b; }
fn f64_near(a: f64, b: f64, tol: f64) -> bool { return F64::near(a, b, tol); }
fn round_int(x: f64) -> int { return Int::round_f64(x); }
fn round_i64(x: f64) -> i64 { return I64::round_f64(x); }
fn nested_rec(v: int) -> Outer {
  return Outer { b: Inner { y: v + 2, x: v + 1 }, a: v };
}
fn empty_loop(xs: [int]) -> int {
  var total = 0;
  for x in xs { total = total + x; }
  return total;
}
fn match_opt(o: Option<int>) -> int {
  match o {
    Option::Some(v) { return v; }
    Option::None { return -1; }
  }
}
fn opt_bytes_none(flag: bool) -> Option<bytes> {
  if flag { return Option<bytes>::Some(Bytes::empty()); }
  return Option<bytes>::None;
}
fn utf8_enc(s: text) -> Option<bytes> { return Bytes::from_utf8(s); }
fn utf8_dec(bs: bytes) -> Option<text> { return Bytes::to_utf8(bs); }
fn map_keys(m: Map<bytes, int>) -> [bytes] { return Map::keys(m); }
fn map_eq(a: Map<bytes, int>, b: Map<bytes, int>) -> bool { return a == b; }
fn forward_six(c0: Clock, c1: Clock, c2: Clock, c3: Clock, c4: Clock, c5: Clock) -> i64 {
  return c0.now_ms() + c5.now_ms();
}
fn send_after_div(s: Sink, bs: bytes, d: int) -> int {
  return s.send(bs, 1 / d);
}
fn rec_order(p: Pair) -> int { return p.a; }
fn eq_pair_zero(pad: [int], a: EqPair, b: EqPair) -> bool { return a == b; }
fn inner_entry(x: int) -> int { return x; }
fn outer_entry(x: int) -> int { return inner_entry(x); }
fn list_lit() -> [int] { return [1, 2, 3]; }
fn list_push(xs: [int]) -> [int] { return List::push(xs, 9); }
fn list_concat(a: [int], b: [int]) -> [int] { return List::concat(a, b); }
fn list_slice_len(xs: [int], s: int, e: int) -> int {
  match List::slice(xs, s, e) {
    Option::Some(ys) { return List::len(ys); }
    Option::None { return -1; }
  }
}
fn list_get_or(xs: [int], i: int) -> int {
  match List::get(xs, i) {
    Option::Some(v) { return v; }
    Option::None { return -1; }
  }
}
fn list_eq(a: [int], b: [int]) -> bool { return a == b; }
fn text_concat(a: text, b: text) -> text { return Text::concat(a, b); }
fn text_slice_len(s: text, a: int, e: int) -> int {
  match Text::slice(s, a, e) {
    Option::Some(t) { return Text::len(t); }
    Option::None { return -1; }
  }
}
fn text_starts(s: text, p: text) -> bool { return Text::starts_with(s, p); }
fn text_ends(s: text, p: text) -> bool { return Text::ends_with(s, p); }
fn text_contains(s: text, p: text) -> bool { return Text::contains(s, p); }
fn bytes_len(bs: bytes) -> int { return Bytes::len(bs); }
fn bytes_id(bs: bytes) -> bytes { return bs; }
fn bytes_from_list_len(xs: [int]) -> int {
  match Bytes::from_list(xs) {
    Option::Some(bs) { return Bytes::len(bs); }
    Option::None { return -1; }
  }
}
fn bytes_push_len(bs: bytes, v: int) -> int {
  match Bytes::push(bs, v) {
    Option::Some(b2) { return Bytes::len(b2); }
    Option::None { return -1; }
  }
}
fn bytes_concat_len(a: bytes, b: bytes) -> int { return Bytes::len(Bytes::concat(a, b)); }
fn bytes_slice_len(bs: bytes, s: int, e: int) -> int {
  match Bytes::slice(bs, s, e) {
    Option::Some(b2) { return Bytes::len(b2); }
    Option::None { return -1; }
  }
}
fn bytes_enc_len(s: text) -> int {
  match Bytes::from_utf8(s) {
    Option::Some(bs) { return Bytes::len(bs); }
    Option::None { return -1; }
  }
}
fn bytes_dec_len(bs: bytes) -> int {
  match Bytes::to_utf8(bs) {
    Option::Some(t) { return Text::len(t); }
    Option::None { return -1; }
  }
}
fn bytes_eq(a: bytes, b: bytes) -> bool { return a == b; }
fn map_contains(m: Map<int, int>, k: int) -> bool { return Map::contains_key(m, k); }
fn map_contains_bytes(m: Map<bytes, int>, k: bytes) -> bool { return Map::contains_key(m, k); }
fn map_set_len(m: Map<int, int>, k: int, v: int) -> int { return Map::len(Map::set(m, k, v)); }
fn map_remove_len(m: Map<int, int>, k: int) -> int { return Map::len(Map::remove(m, k)); }
fn map_keys_len(m: Map<int, int>) -> int { return List::len(Map::keys(m)); }
fn map_values_len(m: Map<int, int>) -> int { return List::len(Map::values(m)); }
fn map_id(m: Map<bytes, int>) -> Map<bytes, int> { return m; }
fn pair_id(p: Pair) -> Pair { return p; }
fn opt_eq(a: Option<int>, b: Option<int>) -> bool { return a == b; }
fn z_list_zero(pad: [int]) -> int {
  match List::slice(List<int>::empty(), 0, 0) {
    Option::Some(ys) {
      match List::slice(List<int>::empty(), 0, 1) {
        Option::Some(qs) { return 1; }
        Option::None { return List::len(List::concat(List<int>::empty(), List<int>::empty())); }
      }
    }
    Option::None { return -1; }
  }
}
fn z_text_zero(pad: [int], s: text, p: text) -> int {
  match Text::slice(s, 0, 0) {
    Option::Some(t) {
      if Text::starts_with(s, p) && Text::ends_with(s, p) && Text::contains(s, p) {
        return Text::len(t);
      }
      return 1;
    }
    Option::None { return -1; }
  }
}
fn z_bytes_zero(pad: [int]) -> int {
  let e = Bytes::empty();
  match Bytes::from_list(List<int>::empty()) {
    Option::Some(b) {
      match Bytes::to_utf8(e) {
        Option::Some(t) {
          match Bytes::from_utf8("") {
            Option::Some(b2) {
              return Bytes::len(Bytes::concat(e, e)) + Bytes::len(b) + Bytes::len(b2) + Text::len(t) + List::len(Bytes::to_list(e));
            }
            Option::None { return -3; }
          }
        }
        Option::None { return -2; }
      }
    }
    Option::None { return -1; }
  }
}
fn z_bytes_zero2(pad: [int]) -> int {
  let e = Bytes::empty();
  match Bytes::push(e, 300) {
    Option::Some(b) { return 1; }
    Option::None {
      match Bytes::slice(e, 0, 0) {
        Option::Some(b2) {
          match Bytes::get(e, 0) {
            Option::Some(v) { return 2; }
            Option::None { return Bytes::len(b2); }
          }
        }
        Option::None { return -1; }
      }
    }
  }
}
fn z_map_zero(pad: [int], m: Map<int, int>, k: int) -> int {
  if Map::contains_key(m, k) { return 1; }
  match Map::get(m, k) {
    Option::Some(v) { return v; }
    Option::None { return Map::len(Map::remove(m, k)) + List::len(Map::keys(m)) + List::len(Map::values(m)); }
  }
}
fn z_eq_zero(pad: [int], la: [int], lb: [int], ba: bytes, bb: bytes, ma: Map<int, int>, mb: Map<int, int>) -> bool {
  return la == lb && ba == bb && ma == mb;
}
"""


def compile_bc(source):
    """Compile Warspite source text to canonical .wsbc bytes via stdin."""
    proc = subprocess.run([compiler_path(), '--target=bc', '-'],
                          input=source.encode('utf-8'),
                          capture_output=True, timeout=10)
    if proc.returncode != 0:
        raise AssertionError(f'bytecode compile failed: {proc.returncode} {proc.stderr}')
    return proc.stdout


def run_bc_calls(bc_bytes, calls, timeout=60):
    """Run one JSON call batch against verified .wsbc bytes via stdin."""
    envelope = json.dumps({'bc_hex': bc_bytes.hex(), 'calls': calls}).encode('utf-8')
    proc = subprocess.run([compiler_path(), '--run-bc', '-'],
                          input=envelope, capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise AssertionError(f'run-bc failed: {proc.returncode} {proc.stderr}')
    return json.loads(proc.stdout.decode('utf-8'))['outcomes']


def run_raw_bc(envelope_bytes):
    """Invoke --run-bc - with raw bytes and return the CompletedProcess."""
    return subprocess.run([compiler_path(), '--run-bc', '-'],
                          input=envelope_bytes, capture_output=True, timeout=10)


def run_raw_source(envelope_bytes):
    """Invoke --run - with raw bytes and return the CompletedProcess."""
    return subprocess.run([compiler_path(), '--run', '-'],
                          input=envelope_bytes, capture_output=True, timeout=10)


def _int_list(values):
    """Build one tagged integer list for a differential call."""
    return {'t': 'list', 'v': [{'t': 'int', 'v': value} for value in values]}


def _eq_pair(first):
    """Build one record with a mismatching first field and equal second field."""
    return {'t': 'record', 'fields': [
        ['first', _int_list([first])],
        ['second', _int_list([10, 20])],
    ]}


def _cap_fixtures():
    """Build the clock and adverse capability fixtures with fresh scripted queues."""
    cap0 = {'t': 'cap', 'id': 'c0', 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': '10'}}]}}
    cap5 = {'t': 'cap', 'id': 'c5', 'ops': {'now_ms': [{'ok': {'t': 'i64', 'v': '32'}}]}}
    reent_cap = {
        't': 'cap', 'id': 'cr',
        'ops': {'now_ms': [{'reenter': {'fn': 'add_i32', 'args': [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}],
                                        'swallow': True, 'fallback': {'t': 'i64', 'v': '0'}}}]},
    }
    trap_cap = {'t': 'cap', 'id': 'ct', 'ops': {'now_ms': [{'trap': 'boom'}]}}
    return cap0, cap5, reent_cap, trap_cap


def _map_fixtures():
    """Build the byte-keyed and integer-keyed map fixtures for the parity calls."""
    m1 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}],
    ]}
    m2 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}],
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
    ]}
    m5 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 99}],
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
    ]}
    m6 = {'t': 'map', 'entries': [[{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}]]}
    mb3 = {'t': 'map', 'entries': [
        [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 10}],
        [{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 20}],
        [{'t': 'bytes', 'hex': '03'}, {'t': 'int', 'v': 30}],
    ]}
    m3i = {'t': 'map', 'entries': [
        [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 10}],
        [{'t': 'int', 'v': 2}, {'t': 'int', 'v': 20}],
        [{'t': 'int', 'v': 3}, {'t': 'int', 'v': 30}],
    ]}
    m2i = {'t': 'map', 'entries': [
        [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 10}],
        [{'t': 'int', 'v': 2}, {'t': 'int', 'v': 20}],
    ]}
    m1i = {'t': 'map', 'entries': [[{'t': 'int', 'v': 1}, {'t': 'int', 'v': 10}]]}
    m0i = {'t': 'map', 'entries': []}
    return m1, m2, m5, m6, mb3, m3i, m2i, m1i, m0i


def _original_data_calls(m1, m2):
    """Return the original scalar, composite, text and map calls in order."""
    return [
        {'fn': 'add_i32', 'args': [{'t': 'int', 'v': 20}, {'t': 'int', 'v': 22}]},
        {'fn': 'div_i32', 'args': [{'t': 'int', 'v': -2147483648}, {'t': 'int', 'v': -1}]},
        {'fn': 'add_i64', 'args': [{'t': 'i64', 'v': '9223372036854775807'}, {'t': 'i64', 'v': '1'}]},
        {'fn': 'f64_near', 'args': [{'t': 'f64', 'v': 1.0}, {'t': 'f64', 'v': 1.25}, {'t': 'f64', 'v': 0.5}]},
        {'fn': 'round_int', 'args': [{'t': 'f64', 'v': 2.5}]},
        {'fn': 'round_i64', 'args': [{'t': 'f64', 'v': '9223372036854775808'}]},
        {'fn': 'nested_rec', 'args': [{'t': 'int', 'v': 5}]},
        {'fn': 'empty_loop', 'args': [{'t': 'list', 'v': []}]},
        {'fn': 'match_opt', 'args': [{'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 9}}]},
        {'fn': 'opt_bytes_none', 'args': [{'t': 'bool', 'v': False}]},
        {'fn': 'utf8_enc', 'args': [{'t': 'text', 'u16': [55296]}]},
        {'fn': 'utf8_dec', 'args': [{'t': 'bytes', 'hex': 'c0af'}]},
        {'fn': 'map_keys', 'args': [m1]},
        {'fn': 'map_eq', 'args': [m1, m2]},
    ]


def _original_capability_calls(cap0, cap5, reent_cap, trap_cap):
    """Return the original capability forwarding and dispatch calls in order."""
    return [
        {'fn': 'forward_six', 'args': [cap0, cap0, cap0, cap0, cap0, cap5]},
        {'fn': 'forward_six', 'args': [reent_cap, reent_cap, reent_cap, reent_cap, reent_cap, reent_cap]},
        {'fn': 'forward_six', 'args': [trap_cap, trap_cap, trap_cap, trap_cap, trap_cap, trap_cap]},
        {'fn': 'send_after_div', 'args': [{'t': 'cap', 'id': 'cs', 'ops': {'send': []}}, {'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 0}]},
    ]


def _original_error_calls():
    """Return the original range, type and budget boundary calls in order."""
    return [
        {'fn': 'add_i64', 'args': [{'t': 'i64', 'v': '99999999999999999999999'}, {'t': 'i64', 'v': '0'}]},
        {'fn': 'add_i64', 'args': [{'t': 'int', 'v': 1}, {'t': 'i64', 'v': '0'}]},
        {'fn': 'rec_order', 'args': [{'t': 'record', 'fields': [['b', {'t': 'bytes', 'hex': '01'}], ['a', {'t': 'text', 'v': 'bad'}]]}]},
        {'fn': 'eq_pair_zero', 'args': [_int_list([0] * 65523), _eq_pair(1), _eq_pair(2)]},
        {'fn': 'eq_pair_zero', 'args': [_int_list([0] * 65524), _eq_pair(1), _eq_pair(2)]},
    ]


def _wp07_entry_calls(cap0, cap5, m1, m2, m5):
    """Return the appended entry, loop, capability and map equality calls in order."""
    return [
        {'fn': 'add_i32', 'args': [{'t': 'int', 'v': 20}, {'t': 'int', 'v': 22}]},
        {'fn': 'empty_loop', 'args': [_int_list([1, 2, 3])]},
        {'fn': 'forward_six', 'args': [cap0, cap0, cap0, cap0, cap0, cap5]},
        {'fn': 'map_keys', 'args': [m1]},
        {'fn': 'map_eq', 'args': [m1, m2]},
        {'fn': 'map_eq', 'args': [m1, m5]},
    ]


def _wp07_boundary_calls(m1, m6):
    """Return the appended map equality, option and capability boundary calls in order."""
    cap_send = {'t': 'cap', 'id': 'cs', 'ops': {'send': [{'ok': {'t': 'int', 'v': 7}}]}}
    return [
        {'fn': 'map_eq', 'args': [m1, m6]},
        {'fn': 'opt_bytes_none', 'args': [{'t': 'bool', 'v': True}]},
        {'fn': 'send_after_div', 'args': [cap_send, {'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 1}]},
        {'fn': 'outer_entry', 'args': [{'t': 'int', 'v': 5}]},
    ]


def _wp07_list_calls():
    """Return the appended list intrinsic charge calls in order."""
    return [
        {'fn': 'list_lit', 'args': []},
        {'fn': 'list_push', 'args': [_int_list([1, 2])]},
        {'fn': 'list_concat', 'args': [_int_list([1, 2]), _int_list([3])]},
        {'fn': 'list_slice_len', 'args': [_int_list([1, 2, 3]), {'t': 'int', 'v': 1}, {'t': 'int', 'v': 3}]},
        {'fn': 'list_get_or', 'args': [_int_list([10, 20]), {'t': 'int', 'v': 1}]},
        {'fn': 'list_get_or', 'args': [_int_list([10, 20]), {'t': 'int', 'v': 5}]},
        {'fn': 'list_eq', 'args': [_int_list([1, 2, 3]), _int_list([1, 2, 3])]},
        {'fn': 'list_eq', 'args': [_int_list([1, 2, 3]), _int_list([1, 9, 3])]},
        {'fn': 'list_eq', 'args': [_int_list([]), _int_list([1])]},
    ]


def _wp07_text_calls():
    """Return the appended text intrinsic charge calls in order."""
    return [
        {'fn': 'text_concat', 'args': [{'t': 'text', 'v': 'ab'}, {'t': 'text', 'v': 'c'}]},
        {'fn': 'text_slice_len', 'args': [{'t': 'text', 'v': 'abcd'}, {'t': 'int', 'v': 1}, {'t': 'int', 'v': 3}]},
        {'fn': 'text_slice_len', 'args': [{'t': 'text', 'v': 'abcd'}, {'t': 'int', 'v': 5}, {'t': 'int', 'v': 6}]},
        {'fn': 'text_starts', 'args': [{'t': 'text', 'v': 'abc'}, {'t': 'text', 'v': 'ab'}]},
        {'fn': 'text_ends', 'args': [{'t': 'text', 'v': 'abc'}, {'t': 'text', 'v': 'bc'}]},
        {'fn': 'text_contains', 'args': [{'t': 'text', 'v': 'abc'}, {'t': 'text', 'v': 'b'}]},
        {'fn': 'text_contains', 'args': [{'t': 'text', 'v': 'ab'}, {'t': 'text', 'v': 'abc'}]},
    ]


def _wp07_bytes_calls():
    """Return the appended bytes and UTF-8 charge calls in order."""
    return [
        {'fn': 'bytes_len', 'args': [{'t': 'bytes', 'hex': '010203'}]},
        {'fn': 'bytes_id', 'args': [{'t': 'bytes', 'hex': '010203'}]},
        {'fn': 'bytes_from_list_len', 'args': [_int_list([1, 2, 3])]},
        {'fn': 'bytes_from_list_len', 'args': [_int_list([1, 300, 3])]},
        {'fn': 'bytes_push_len', 'args': [{'t': 'bytes', 'hex': '0102'}, {'t': 'int', 'v': 9}]},
        {'fn': 'bytes_push_len', 'args': [{'t': 'bytes', 'hex': '0102'}, {'t': 'int', 'v': 300}]},
        {'fn': 'bytes_concat_len', 'args': [{'t': 'bytes', 'hex': '0102'}, {'t': 'bytes', 'hex': '03'}]},
        {'fn': 'bytes_slice_len', 'args': [{'t': 'bytes', 'hex': '010203'}, {'t': 'int', 'v': 1}, {'t': 'int', 'v': 3}]},
        {'fn': 'bytes_slice_len', 'args': [{'t': 'bytes', 'hex': '010203'}, {'t': 'int', 'v': 5}, {'t': 'int', 'v': 6}]},
        {'fn': 'bytes_enc_len', 'args': [{'t': 'text', 'u16': [97, 233, 8364]}]},
        {'fn': 'bytes_enc_len', 'args': [{'t': 'text', 'u16': [55357, 56832]}]},
        {'fn': 'bytes_enc_len', 'args': [{'t': 'text', 'u16': [55296]}]},
        {'fn': 'bytes_dec_len', 'args': [{'t': 'bytes', 'hex': '61c3a9'}]},
        {'fn': 'bytes_dec_len', 'args': [{'t': 'bytes', 'hex': 'c0af'}]},
        {'fn': 'bytes_eq', 'args': [{'t': 'bytes', 'hex': '010203'}, {'t': 'bytes', 'hex': '010203'}]},
        {'fn': 'bytes_eq', 'args': [{'t': 'bytes', 'hex': '010203'}, {'t': 'bytes', 'hex': '090203'}]},
        {'fn': 'bytes_eq', 'args': [{'t': 'bytes', 'hex': '01'}, {'t': 'bytes', 'hex': '0102'}]},
    ]


def _wp07_map_calls(m3i, mb3, m2i, m1i, m0i):
    """Return the appended map probe, mutation and projection charge calls in order."""
    return [
        {'fn': 'map_contains', 'args': [m3i, {'t': 'int', 'v': 2}]},
        {'fn': 'map_contains', 'args': [m3i, {'t': 'int', 'v': 4}]},
        {'fn': 'map_contains_bytes', 'args': [mb3, {'t': 'bytes', 'hex': '02'}]},
        {'fn': 'map_set_len', 'args': [m2i, {'t': 'int', 'v': 2}, {'t': 'int', 'v': 99}]},
        {'fn': 'map_set_len', 'args': [m2i, {'t': 'int', 'v': 3}, {'t': 'int', 'v': 30}]},
        {'fn': 'map_set_len', 'args': [m0i, {'t': 'int', 'v': 5}, {'t': 'int', 'v': 9}]},
        {'fn': 'map_remove_len', 'args': [m3i, {'t': 'int', 'v': 2}]},
        {'fn': 'map_remove_len', 'args': [m3i, {'t': 'int', 'v': 4}]},
        {'fn': 'map_remove_len', 'args': [m1i, {'t': 'int', 'v': 1}]},
        {'fn': 'map_keys_len', 'args': [m3i]},
        {'fn': 'map_values_len', 'args': [m3i]},
    ]


def _wp07_clone_option_calls(m1):
    """Return the appended output cloning and option equality calls in order."""
    return [
        {'fn': 'map_id', 'args': [m1]},
        {'fn': 'pair_id', 'args': [{'t': 'record', 'fields': [['a', {'t': 'int', 'v': 1}], ['b', {'t': 'bytes', 'hex': '0102'}]]}]},
        {'fn': 'opt_eq', 'args': [{'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 1}},
                                  {'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 1}}]},
        {'fn': 'opt_eq', 'args': [{'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 1}},
                                  {'t': 'union', 'tag': 'None'}]},
        {'fn': 'opt_eq', 'args': [{'t': 'union', 'tag': 'None'}, {'t': 'union', 'tag': 'None'}]},
    ]


def _wp07_zero_calls(m0i):
    """Return the appended zero-remaining-budget fast-path calls in order."""
    pad_zero = _int_list([0] * 65535)
    return [
        {'fn': 'z_list_zero', 'args': [pad_zero]},
        {'fn': 'z_text_zero', 'args': [pad_zero, {'t': 'text', 'v': 'hi'}, {'t': 'text', 'v': ''}]},
        {'fn': 'z_text_zero', 'args': [pad_zero, {'t': 'text', 'v': 'hi'}, {'t': 'text', 'v': 'long'}]},
        {'fn': 'z_bytes_zero', 'args': [pad_zero]},
        {'fn': 'z_bytes_zero2', 'args': [pad_zero]},
        {'fn': 'z_map_zero', 'args': [pad_zero, m0i, {'t': 'int', 'v': 5}]},
        {'fn': 'z_eq_zero', 'args': [pad_zero, _int_list([]), _int_list([]),
                                     {'t': 'bytes', 'hex': ''}, {'t': 'bytes', 'hex': ''}, m0i, m0i]},
        {'fn': 'z_list_zero', 'args': [_int_list([0] * 65536)]},
    ]


def sample_calls():
    """Build differential parity calls covering 0.1 through 0.6 semantics."""
    cap0, cap5, reent_cap, trap_cap = _cap_fixtures()
    m1, m2, m5, m6, mb3, m3i, m2i, m1i, m0i = _map_fixtures()
    return [*_original_data_calls(m1, m2),
            *_original_capability_calls(cap0, cap5, reent_cap, trap_cap),
            *_original_error_calls(), *_wp07_entry_calls(cap0, cap5, m1, m2, m5),
            *_wp07_boundary_calls(m1, m6), *_wp07_list_calls(), *_wp07_text_calls(),
            *_wp07_bytes_calls(), *_wp07_map_calls(m3i, mb3, m2i, m1i, m0i),
            *_wp07_clone_option_calls(m1), *_wp07_zero_calls(m0i)]


def _assert_one_outcome(tc, got, tag, want):
    """Assert one virtual machine outcome entry against its expected tag."""
    if tag == 'value':
        tc.assertEqual(got['value'], want)
        return
    if tag == 'category':
        tc.assertEqual(got['category'], want)
        return
    if tag == 'kind':
        tc.assertEqual(got['value']['t'], want)
        return
    if tag == 'budget':
        tc.assertEqual(got['budget_used'], want)
        return
    if tag == 'opt_none':
        tc.assertEqual(got['value'], {'t': 'union', 'tag': 'None'})
        tc.assertEqual(got['budget_used'], want)
        return
    if tag == 'list_v':
        tc.assertEqual(got['value']['v'], want)
        return
    if tag == 'value_budget':
        tc.assertEqual(got['value'], want[0])
        tc.assertEqual(got['budget_used'], want[1])
        return
    if tag == 'category_budget':
        tc.assertEqual(got['category'], want[0])
        tc.assertEqual(got['budget_used'], want[1])
        return
    if tag == 'list_v_budget':
        tc.assertEqual(got['value']['v'], want[0])
        tc.assertEqual(got['budget_used'], want[1])
        return
    if tag == 'kind_budget':
        tc.assertEqual(got['value']['t'], want[0])
        tc.assertEqual(got['budget_used'], want[1])
        return
    if tag == 'tag_budget':
        tc.assertEqual(got['value']['tag'], want[0])
        tc.assertEqual(got['budget_used'], want[1])
        return
    tc.assertEqual(got['value'], {'t': 'i64', 'v': '42'})
    tc.assertEqual([t['cap'] for t in got['transcript']], want)


def _original_expectations():
    """Return the original registered outcome expectations in order."""
    return [
        ('value', {'t': 'int', 'v': 42}),
        ('category', 'range_error'),
        ('category', 'range_error'),
        ('value', {'t': 'bool', 'v': True}),
        ('value', {'t': 'int', 'v': 2}),
        ('category', 'range_error'),
        ('kind', 'record'),
        ('budget', 1),
        ('value', {'t': 'int', 'v': 9}),
        ('opt_none', 2),
        ('value', {'t': 'union', 'tag': 'None'}),
        ('value', {'t': 'union', 'tag': 'None'}),
        ('list_v', [{'t': 'bytes', 'hex': '01'}, {'t': 'bytes', 'hex': '02'}]),
        ('value', {'t': 'bool', 'v': True}),
        ('cap_ok', ['c0', 'c5']),
        ('category', 'reentrant_call'),
        ('category', 'capability_trap'),
        ('category', 'range_error'),
        ('category', 'range_error'),
        ('category', 'invalid_data'),
        ('category', 'invalid_data'),
        ('value', {'t': 'bool', 'v': False}),
        ('category', 'budget_exhausted'),
    ]


def _wp07_entry_expectations():
    """Return the appended entry, loop, capability and map equality expectations in order."""
    return [
        ('value_budget', ({'t': 'int', 'v': 42}, 1)),
        ('value_budget', ({'t': 'int', 'v': 6}, 7)),
        ('budget', 9),
        ('list_v_budget', ([{'t': 'bytes', 'hex': '01'}, {'t': 'bytes', 'hex': '02'}], 11)),
        ('value_budget', ({'t': 'bool', 'v': True}, 13)),
        ('value_budget', ({'t': 'bool', 'v': False}, 11)),
    ]


def _wp07_boundary_expectations():
    """Return the appended map equality, option and capability boundary expectations in order."""
    return [
        ('value_budget', ({'t': 'bool', 'v': False}, 7)),
        ('tag_budget', ('Some', 2)),
        ('value_budget', ({'t': 'int', 'v': 7}, 5)),
        ('value_budget', ({'t': 'int', 'v': 5}, 2)),
    ]


def _wp07_list_expectations():
    """Return the appended list intrinsic charge expectations in order."""
    return [
        ('list_v_budget', ([{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}, {'t': 'int', 'v': 3}], 4)),
        ('list_v_budget', ([{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}, {'t': 'int', 'v': 9}], 6)),
        ('list_v_budget', ([{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}, {'t': 'int', 'v': 3}], 7)),
        ('value_budget', ({'t': 'int', 'v': 2}, 6)),
        ('value_budget', ({'t': 'int', 'v': 20}, 3)),
        ('value_budget', ({'t': 'int', 'v': -1}, 3)),
        ('value_budget', ({'t': 'bool', 'v': True}, 10)),
        ('value_budget', ({'t': 'bool', 'v': False}, 9)),
        ('value_budget', ({'t': 'bool', 'v': False}, 2)),
    ]


def _wp07_text_expectations():
    """Return the appended text intrinsic charge expectations in order."""
    return [
        ('value_budget', ({'t': 'text', 'u16': [97, 98, 99]}, 4)),
        ('value_budget', ({'t': 'int', 'v': 2}, 3)),
        ('value_budget', ({'t': 'int', 'v': -1}, 1)),
        ('value_budget', ({'t': 'bool', 'v': True}, 3)),
        ('value_budget', ({'t': 'bool', 'v': True}, 3)),
        ('value_budget', ({'t': 'bool', 'v': True}, 4)),
        ('value_budget', ({'t': 'bool', 'v': False}, 1)),
    ]


def _wp07_bytes_expectations():
    """Return the appended bytes and UTF-8 charge expectations in order."""
    return [
        ('value_budget', ({'t': 'int', 'v': 3}, 4)),
        ('value_budget', ({'t': 'bytes', 'hex': '010203'}, 7)),
        ('value_budget', ({'t': 'int', 'v': 3}, 7)),
        ('value_budget', ({'t': 'int', 'v': -1}, 7)),
        ('value_budget', ({'t': 'int', 'v': 3}, 6)),
        ('value_budget', ({'t': 'int', 'v': -1}, 3)),
        ('value_budget', ({'t': 'int', 'v': 3}, 7)),
        ('value_budget', ({'t': 'int', 'v': 2}, 6)),
        ('value_budget', ({'t': 'int', 'v': -1}, 4)),
        ('value_budget', ({'t': 'int', 'v': 6}, 7)),
        ('value_budget', ({'t': 'int', 'v': 4}, 5)),
        ('value_budget', ({'t': 'int', 'v': -1}, 2)),
        ('value_budget', ({'t': 'int', 'v': 2}, 7)),
        ('value_budget', ({'t': 'int', 'v': -1}, 5)),
        ('value_budget', ({'t': 'bool', 'v': True}, 10)),
        ('value_budget', ({'t': 'bool', 'v': False}, 8)),
        ('value_budget', ({'t': 'bool', 'v': False}, 4)),
    ]


def _wp07_map_expectations():
    """Return the appended map probe, mutation and projection charge expectations in order."""
    return [
        ('value_budget', ({'t': 'bool', 'v': True}, 5)),
        ('value_budget', ({'t': 'bool', 'v': False}, 6)),
        ('value_budget', ({'t': 'bool', 'v': True}, 10)),
        ('value_budget', ({'t': 'int', 'v': 2}, 6)),
        ('value_budget', ({'t': 'int', 'v': 3}, 7)),
        ('value_budget', ({'t': 'int', 'v': 1}, 2)),
        ('value_budget', ({'t': 'int', 'v': 2}, 7)),
        ('value_budget', ({'t': 'int', 'v': 3}, 6)),
        ('value_budget', ({'t': 'int', 'v': 0}, 3)),
        ('value_budget', ({'t': 'int', 'v': 3}, 7)),
        ('value_budget', ({'t': 'int', 'v': 3}, 7)),
    ]


def _wp07_clone_option_expectations():
    """Return the appended output cloning and option equality expectations in order."""
    return [
        ('kind_budget', ('map', 9)),
        ('kind_budget', ('record', 9)),
        ('value_budget', ({'t': 'bool', 'v': True}, 4)),
        ('value_budget', ({'t': 'bool', 'v': False}, 4)),
        ('value_budget', ({'t': 'bool', 'v': True}, 4)),
    ]


def _wp07_zero_expectations():
    """Return the appended zero-remaining-budget fast-path expectations in order."""
    return [
        ('value_budget', ({'t': 'int', 'v': 0}, 65536)),
        ('value_budget', ({'t': 'int', 'v': 0}, 65536)),
        ('value_budget', ({'t': 'int', 'v': 1}, 65536)),
        ('value_budget', ({'t': 'int', 'v': 0}, 65536)),
        ('value_budget', ({'t': 'int', 'v': 0}, 65536)),
        ('value_budget', ({'t': 'int', 'v': 0}, 65536)),
        ('value_budget', ({'t': 'bool', 'v': True}, 65536)),
        ('category_budget', ('budget_exhausted', 65536)),
    ]


def check_parity_outcomes(tc, outcomes):
    """Assert expected virtual machine outcomes and transcripts."""
    expected = [*_original_expectations(), *_wp07_entry_expectations(),
                *_wp07_boundary_expectations(), *_wp07_list_expectations(),
                *_wp07_text_expectations(), *_wp07_bytes_expectations(),
                *_wp07_map_expectations(), *_wp07_clone_option_expectations(),
                *_wp07_zero_expectations()]
    tc.assertEqual(len(outcomes), len(expected))
    for got, (tag, want) in zip(outcomes, expected, strict=True):
        _assert_one_outcome(tc, got, tag, want)


NODE_PARITY_BODY = """
assert.equal(m.add_i32(20, 22), 42);
assert.throws(() => m.div_i32(-2147483648, -1), RangeError);
assert.throws(() => m.add_i64(9223372036854775807n, 1n), RangeError);
assert.equal(m.f64_near(1.0, 1.25, 0.5), true);
assert.equal(m.round_int(2.5), 2);
assert.throws(() => m.round_i64(9223372036854775808.0), RangeError);
assert.deepEqual(m.nested_rec(5), { a: 5, b: { x: 6, y: 7 } });
assert.equal(m.empty_loop([]), 0);
assert.equal(m.match_opt({ tag: 'Some', value: 9 }), 9);
assert.deepEqual(m.opt_bytes_none(false), { tag: 'None' });
assert.deepEqual(m.utf8_enc('\\uD800'), { tag: 'None' });
assert.deepEqual(m.utf8_dec(new Uint8Array([0xC0, 0xAF])), { tag: 'None' });
const m1 = new Map([[new Uint8Array([2]), 20], [new Uint8Array([1]), 10]]);
const m2 = new Map([[new Uint8Array([1]), 10], [new Uint8Array([2]), 20]]);
assert.deepEqual(m.map_keys(m1).map(b => [...b]), [[1], [2]]);
assert.equal(m.map_eq(m1, m2), true);
const c0 = { now_ms: () => 10n }, c5 = { now_ms: () => 32n };
assert.equal(String(m.forward_six(c0, c0, c0, c0, c0, c5)), '42');
assert.throws(() => m.send_after_div({ send: () => 0 }, new Uint8Array([1]), 0), RangeError);
const eqA = { first: [1], second: [10, 20] }, eqB = { first: [2], second: [10, 20] };
assert.equal(m.eq_pair_zero(Array(65523).fill(0), eqA, eqB), false);
assert.throws(() => m.eq_pair_zero(Array(65524).fill(0), eqA, eqB), /budget exhausted/);
function wp07Charge(label, expected) {
  const used = 65536 - globalThis.__warspiteLeft();
  if (used !== expected) throw new Error(label + ': charge ' + used + ' != ' + expected);
}
function wp07Eq(label, actual, expected) {
  if (actual !== expected) throw new Error(label + ': value ' + actual + ' != ' + expected);
}
function wp07TrapCharge(label, fn, expected) {
  let threw = false;
  try { fn(); } catch (e) { threw = true; }
  if (!threw) throw new Error(label + ': did not trap');
  wp07Charge(label, expected);
}
wp07Eq('add_i32', m.add_i32(20, 22), 42); wp07Charge('add_i32', 1);
wp07Eq('empty_loop', m.empty_loop([1, 2, 3]), 6); wp07Charge('empty_loop', 7);
wp07Eq('forward_six', String(m.forward_six(c0, c0, c0, c0, c0, c5)), '42'); wp07Charge('forward_six', 9);
wp07Eq('map_keys', JSON.stringify(m.map_keys(m1).map(b => [...b])), '[[1],[2]]'); wp07Charge('map_keys', 11);
wp07Eq('map_eq', m.map_eq(m1, m2), true); wp07Charge('map_eq', 13);
const m5 = new Map([[new Uint8Array([1]), 99], [new Uint8Array([2]), 20]]);
wp07Eq('map_eq_m5', m.map_eq(m1, m5), false); wp07Charge('map_eq_m5', 11);
const m6 = new Map([[new Uint8Array([1]), 10]]);
wp07Eq('map_eq_m6', m.map_eq(m1, m6), false); wp07Charge('map_eq_m6', 7);
const optSome = m.opt_bytes_none(true);
wp07Eq('opt_some_tag', optSome.tag, 'Some'); wp07Eq('opt_some_len', optSome.value.length, 0); wp07Charge('opt_some', 2);
wp07Eq('send_after_div', m.send_after_div({ send: (b, n) => 7 }, new Uint8Array([1]), 1), 7); wp07Charge('send_after_div', 5);
wp07Eq('outer_entry', m.outer_entry(5), 5); wp07Charge('outer_entry', 2);
wp07Eq('list_lit', JSON.stringify(m.list_lit()), '[1,2,3]'); wp07Charge('list_lit', 4);
wp07Eq('list_push', JSON.stringify(m.list_push([1, 2])), '[1,2,9]'); wp07Charge('list_push', 6);
wp07Eq('list_concat', JSON.stringify(m.list_concat([1, 2], [3])), '[1,2,3]'); wp07Charge('list_concat', 7);
wp07Eq('list_slice_len', m.list_slice_len([1, 2, 3], 1, 3), 2); wp07Charge('list_slice_len', 6);
wp07Eq('list_get_or', m.list_get_or([10, 20], 1), 20); wp07Charge('list_get_or', 3);
wp07Eq('list_get_oob', m.list_get_or([10, 20], 5), -1); wp07Charge('list_get_oob', 3);
wp07Eq('list_eq', m.list_eq([1, 2, 3], [1, 2, 3]), true); wp07Charge('list_eq', 10);
wp07Eq('list_eq_mm', m.list_eq([1, 2, 3], [1, 9, 3]), false); wp07Charge('list_eq_mm', 9);
wp07Eq('list_eq_len', m.list_eq([], [1]), false); wp07Charge('list_eq_len', 2);
wp07Eq('text_concat', m.text_concat('ab', 'c'), 'abc'); wp07Charge('text_concat', 4);
wp07Eq('text_slice_len', m.text_slice_len('abcd', 1, 3), 2); wp07Charge('text_slice_len', 3);
wp07Eq('text_slice_oob', m.text_slice_len('abcd', 5, 6), -1); wp07Charge('text_slice_oob', 1);
wp07Eq('text_starts', m.text_starts('abc', 'ab'), true); wp07Charge('text_starts', 3);
wp07Eq('text_ends', m.text_ends('abc', 'bc'), true); wp07Charge('text_ends', 3);
wp07Eq('text_contains', m.text_contains('abc', 'b'), true); wp07Charge('text_contains', 4);
wp07Eq('text_contains_long', m.text_contains('ab', 'abc'), false); wp07Charge('text_contains_long', 1);
wp07Eq('bytes_len', m.bytes_len(new Uint8Array([1, 2, 3])), 3); wp07Charge('bytes_len', 4);
wp07Eq('bytes_id', JSON.stringify([...m.bytes_id(new Uint8Array([1, 2, 3]))]), '[1,2,3]'); wp07Charge('bytes_id', 7);
wp07Eq('bytes_from_list_len', m.bytes_from_list_len([1, 2, 3]), 3); wp07Charge('bytes_from_list_len', 7);
wp07Eq('bytes_from_list_bad', m.bytes_from_list_len([1, 300, 3]), -1); wp07Charge('bytes_from_list_bad', 7);
wp07Eq('bytes_push_len', m.bytes_push_len(new Uint8Array([1, 2]), 9), 3); wp07Charge('bytes_push_len', 6);
wp07Eq('bytes_push_bad', m.bytes_push_len(new Uint8Array([1, 2]), 300), -1); wp07Charge('bytes_push_bad', 3);
wp07Eq('bytes_concat_len', m.bytes_concat_len(new Uint8Array([1, 2]), new Uint8Array([3])), 3); wp07Charge('bytes_concat_len', 7);
wp07Eq('bytes_slice_len', m.bytes_slice_len(new Uint8Array([1, 2, 3]), 1, 3), 2); wp07Charge('bytes_slice_len', 6);
wp07Eq('bytes_slice_oob', m.bytes_slice_len(new Uint8Array([1, 2, 3]), 5, 6), -1); wp07Charge('bytes_slice_oob', 4);
wp07Eq('bytes_enc_len', m.bytes_enc_len('a\\u00E9\\u20AC'), 6); wp07Charge('bytes_enc_len', 7);
wp07Eq('bytes_enc_pair', m.bytes_enc_len('\\uD83D\\uDE00'), 4); wp07Charge('bytes_enc_pair', 5);
wp07Eq('bytes_enc_lone', m.bytes_enc_len('\\uD800'), -1); wp07Charge('bytes_enc_lone', 2);
wp07Eq('bytes_dec_len', m.bytes_dec_len(new Uint8Array([0x61, 0xC3, 0xA9])), 2); wp07Charge('bytes_dec_len', 7);
wp07Eq('bytes_dec_bad', m.bytes_dec_len(new Uint8Array([0xC0, 0xAF])), -1); wp07Charge('bytes_dec_bad', 5);
wp07Eq('bytes_eq', m.bytes_eq(new Uint8Array([1, 2, 3]), new Uint8Array([1, 2, 3])), true); wp07Charge('bytes_eq', 10);
wp07Eq('bytes_eq_mm', m.bytes_eq(new Uint8Array([1, 2, 3]), new Uint8Array([9, 2, 3])), false); wp07Charge('bytes_eq_mm', 8);
wp07Eq('bytes_eq_len', m.bytes_eq(new Uint8Array([1]), new Uint8Array([1, 2])), false); wp07Charge('bytes_eq_len', 4);
const m3i = new Map([[1, 10], [2, 20], [3, 30]]);
wp07Eq('map_contains', m.map_contains(m3i, 2), true); wp07Charge('map_contains', 5);
wp07Eq('map_contains_absent', m.map_contains(m3i, 4), false); wp07Charge('map_contains_absent', 6);
const mb3 = new Map([[new Uint8Array([1]), 10], [new Uint8Array([2]), 20], [new Uint8Array([3]), 30]]);
wp07Eq('map_contains_bytes', m.map_contains_bytes(mb3, new Uint8Array([2])), true); wp07Charge('map_contains_bytes', 10);
const m2i = new Map([[1, 10], [2, 20]]);
wp07Eq('map_set_over', m.map_set_len(m2i, 2, 99), 2); wp07Charge('map_set_over', 6);
wp07Eq('map_set_ins', m.map_set_len(m2i, 3, 30), 3); wp07Charge('map_set_ins', 7);
wp07Eq('map_set_empty', m.map_set_len(new Map(), 5, 9), 1); wp07Charge('map_set_empty', 2);
wp07Eq('map_remove_present', m.map_remove_len(m3i, 2), 2); wp07Charge('map_remove_present', 7);
wp07Eq('map_remove_absent', m.map_remove_len(m3i, 4), 3); wp07Charge('map_remove_absent', 6);
wp07Eq('map_remove_one', m.map_remove_len(new Map([[1, 10]]), 1), 0); wp07Charge('map_remove_one', 3);
wp07Eq('map_keys_len', m.map_keys_len(m3i), 3); wp07Charge('map_keys_len', 7);
wp07Eq('map_values_len', m.map_values_len(m3i), 3); wp07Charge('map_values_len', 7);
wp07Eq('map_id_size', m.map_id(m1).size, 2); wp07Charge('map_id', 9);
const pid = m.pair_id({ a: 1, b: new Uint8Array([1, 2]) });
wp07Eq('pair_id_a', pid.a, 1); wp07Eq('pair_id_b', JSON.stringify([...pid.b]), '[1,2]'); wp07Charge('pair_id', 9);
wp07Eq('opt_eq', m.opt_eq({ tag: 'Some', value: 1 }, { tag: 'Some', value: 1 }), true); wp07Charge('opt_eq', 4);
wp07Eq('opt_eq_tag', m.opt_eq({ tag: 'Some', value: 1 }, { tag: 'None' }), false); wp07Charge('opt_eq_tag', 4);
wp07Eq('opt_eq_none', m.opt_eq({ tag: 'None' }, { tag: 'None' }), true); wp07Charge('opt_eq_none', 4);
const pad = Array(65535).fill(0);
wp07Eq('z_list_zero', m.z_list_zero(pad), 0); wp07Charge('z_list_zero', 65536);
wp07Eq('z_text_zero', m.z_text_zero(pad, 'hi', ''), 0); wp07Charge('z_text_zero', 65536);
wp07Eq('z_text_long', m.z_text_zero(pad, 'hi', 'long'), 1); wp07Charge('z_text_long', 65536);
wp07Eq('z_bytes_zero', m.z_bytes_zero(pad), 0); wp07Charge('z_bytes_zero', 65536);
wp07Eq('z_bytes_zero2', m.z_bytes_zero2(pad), 0); wp07Charge('z_bytes_zero2', 65536);
wp07Eq('z_map_zero', m.z_map_zero(pad, new Map(), 5), 0); wp07Charge('z_map_zero', 65536);
wp07Eq('z_eq_zero', m.z_eq_zero(pad, [], [], new Uint8Array(0), new Uint8Array(0), new Map(), new Map()), true); wp07Charge('z_eq_zero', 65536);
wp07TrapCharge('z_list_trap', () => m.z_list_zero(Array(65536).fill(0)), 65536);
"""
