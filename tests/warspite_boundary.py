"""Check request parser and codec boundary cases."""
import json
import struct

from tests.warspite_vm import compile_bc, run_bc_calls, run_raw_bc


BOUNDARY_SOURCE = """
capability Sink { fn send(x: int) -> int; }
fn int_id(x: int) -> int { return x; }
fn f64_id(x: f64) -> f64 { return x; }
fn text_id(x: text) -> text { return x; }
fn bytes_id(x: bytes) -> bytes { return x; }
fn cap_id(c: Sink) -> int { return c.send(1); }
"""


def _raw_call(bc, call):
    """Build one raw call envelope without changing its number token."""
    return b'{"bc_hex":"' + bc.hex().encode('ascii') + b'","calls":[' + call + b']}'


def check_malformed_numbers(tc, bc):
    """Reject each malformed number before call execution."""
    for token in (b'1e', b'1.2.3', b'+', b'-', b'.5', b'5.', b'01', b'1-2'):
        with tc.subTest(token=token):
            call = b'{"fn":"int_id","args":[{"t":"int","v":' + token + b'}]}'
            proc = run_raw_bc(_raw_call(bc, call))
            tc.assertEqual(proc.returncode, 1)
            tc.assertEqual(proc.stdout, b'')


def check_surrogate_pair(tc, bc):
    """Decode one escaped surrogate pair as one Unicode scalar."""
    call = {'fn': 'text_id', 'args': [{'t': 'text', 'v': '😀'}]}
    outcome = run_bc_calls(bc, [call])[0]
    tc.assertEqual(outcome['value'], {'t': 'text', 'u16': [0xD83D, 0xDE00]})


def check_f64_round_trip(tc, bc):
    """Preserve each finite binary64 value in the outcome."""
    for token in ('1e-7', '3.141592653589793', '5e-324',
                  '1.7976931348623157e308', '-0.0'):
        with tc.subTest(token=token):
            call = {'fn': 'f64_id', 'args': [{'t': 'f64', 'v': token}]}
            outcome = run_bc_calls(bc, [call])[0]
            actual = float(outcome['value']['v'])
            expected = float(token)
            if expected == 0.0:
                expected = 0.0
            tc.assertEqual(struct.pack('>d', actual), struct.pack('>d', expected))


def check_argument_count_order(tc, bc):
    """Report wrong arity before argument codec failures."""
    calls = [
        {'fn': 'int_id', 'args': []},
        {'fn': 'int_id', 'args': [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 2}]},
        {'fn': 'int_id', 'args': [{'t': 'int', 'v': 1}, {'t': 'bool', 'v': 1}]},
    ]
    outcomes = run_bc_calls(bc, calls)
    for outcome in outcomes:
        tc.assertEqual(outcome['category'], 'argument_count')
        tc.assertEqual(outcome['budget_used'], 0)
        tc.assertEqual(outcome['transcript'], [])


def check_bytes_hex_type(tc, bc):
    """Reject each non-string byte hex field."""
    for value in (True, 12):
        with tc.subTest(value=value):
            call = {'fn': 'bytes_id', 'args': [{'t': 'bytes', 'hex': value}]}
            outcome = run_bc_calls(bc, [call])[0]
            tc.assertEqual(outcome['category'], 'invalid_data')


def check_output_controls(tc, bc):
    """Escape control characters in capability transcript identifiers."""
    identifier = 'a\bb\f\x01'
    cap = {'t': 'cap', 'id': identifier,
           'ops': {'send': [{'ok': {'t': 'int', 'v': 7}}]}}
    outcome = run_bc_calls(bc, [{'fn': 'cap_id', 'args': [cap]}])[0]
    tc.assertEqual(outcome['value'], {'t': 'int', 'v': 7})
    tc.assertEqual(outcome['transcript'][0]['cap'], identifier)
    json.dumps(outcome)


def check_boundary_regressions(tc):
    """Execute every request boundary regression in an independent subtest."""
    bc = compile_bc(BOUNDARY_SOURCE)
    checks = (check_malformed_numbers, check_surrogate_pair, check_f64_round_trip,
              check_argument_count_order, check_bytes_hex_type, check_output_controls)
    for check in checks:
        with tc.subTest(check=check.__name__):
            check(tc, bc)
