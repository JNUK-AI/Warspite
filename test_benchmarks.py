"""Adverse, parity, statistics, and command line tests for WS-002 Issue 0.1."""
import contextlib
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

from verification.driver import ASSERTIONS


def _fake_warm_raw(task, target, artefact, spec):
    """Return deterministic raw warm timings with distinct warm-up and retained samples."""
    w, n = spec['w_warm'], spec['n_warm']
    warm = [10 ** 9 + i for i in range(w)]
    singles = warm + [100 + i for i in range(n)]
    directs = None if target == 'ws_bc' else warm + [10 + i for i in range(n)]
    compiles = [20, 30, 40] if target == 'ts' else None
    return {'singles': singles, 'larges': [50, 51, 52], 'directs': directs, 'compiles': compiles}


def _profile_stack(**samplers):
    """Build an ExitStack patching runtime samplers with defaults for profile tests."""
    from benchmarks import runtime
    defaults = {'measure_compile': {'return_value': (100, b'art')},
                '_cold_sample': {'return_value': (200, 1024, True)},
                '_warm_raw': {'side_effect': _fake_warm_raw}}
    defaults.update(samplers)
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(runtime, 'verify_typescript_toolchain',
                                         return_value={'version': '5.8.3'}))
    for name, kwargs in defaults.items():
        stack.enter_context(mock.patch.object(runtime, name, **kwargs))
    return stack


class BenchmarkTests(unittest.TestCase):
    """Execute offline conformance and adverse tests for all WS-002 obligations."""

    def test_01_corpus_and_tasks(self):
        """REQ-WS-002-001 REQ-WS-002-004 REQ-WS-002-005 REQ-WS-002-006 REQ-WS-002-007"""
        from benchmarks.corpus import load_corpus
        corpus = load_corpus()
        self.assertEqual(len(corpus.tasks), 12)
        self.assertEqual({t.domain for t in corpus.tasks}, {'A', 'B', 'C', 'D', 'E', 'F'})
        for task in corpus.tasks:
            self.assertEqual(len(task.public.vectors), 4)
            self.assertEqual(len(task.hidden.vectors), 10)
            self.assertTrue(len(task.hidden.sentinels) >= 1)
            self.assertEqual(len(task.hidden.digest), 64)
            self.assertEqual(set(task.references), {'ws', 'js', 'ts'})
            self.assertIn(task.public.entry_fn, task.references['ws'])

    def test_02_prompt_isolation_and_toolchain(self):
        """REQ-WS-002-002 REQ-WS-002-003"""
        from benchmarks.corpus import (
            assert_no_hidden_leak,
            build_task_prompt,
            hash_dts_closure,
            load_corpus,
            load_preamble,
            resolve_tools_dir,
            verify_typescript_toolchain,
        )
        tools_dir = resolve_tools_dir()
        info = verify_typescript_toolchain(tools_dir)
        self.assertEqual(info['version'], '5.8.3')
        self.assertEqual(len(hash_dts_closure(tools_dir / 'typescript' / 'lib')), 64)
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'typescript' / 'lib'
            fake.mkdir(parents=True)
            (fake / 'typescript.js').write_text('bad', encoding='utf-8')
            (fake / 'tsc.js').write_text('bad', encoding='utf-8')
            with self.assertRaises(RuntimeError):
                verify_typescript_toolchain(Path(tmp))
        corpus = load_corpus()
        t09 = next(t for t in corpus.tasks if t.public.task_id == 'T09')
        primer = load_preamble('ws')
        prompt = build_task_prompt(t09.public, primer)
        assert_no_hidden_leak(prompt, t09.hidden)
        with self.assertRaises(ValueError):
            build_task_prompt(t09, primer)
        with self.assertRaises(ValueError):
            assert_no_hidden_leak(prompt + ' c0af', t09.hidden)
        with self.assertRaises(ValueError):
            assert_no_hidden_leak(prompt + ' ' + t09.hidden.digest, t09.hidden)
        t01 = next(t for t in corpus.tasks if t.public.task_id == 'T01')
        assert_no_hidden_leak(build_task_prompt(t01.public, primer), t01.hidden)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('VANGUARD_TOOLS_DIR', None)
            self.assertEqual(resolve_tools_dir(), Path('tools/vanguard/.cache/verify-tools'))

    def test_03_outcome_taxonomy(self):
        """REQ-WS-002-009"""
        from benchmarks.scorer import classify_outcome, classify_vector, compare_outcomes, map_js_error
        self.assertFalse(compare_outcomes(-0.0, 0.0))
        self.assertTrue(compare_outcomes(0.0, 0.0))
        self.assertTrue(compare_outcomes(float('nan'), float('nan')))
        self.assertFalse(compare_outcomes(True, 1))
        self.assertTrue(compare_outcomes([{'tag': 'Some', 'value': 1}], [{'tag': 'Some', 'value': 1}]))
        self.assertEqual(map_js_error('RangeError', 'budget exhausted'), 'budget_exhausted')
        self.assertEqual(map_js_error('RangeError', 'overflow'), 'range_error')
        self.assertEqual(map_js_error('TypeError', 'reentrant call'), 'reentrant_call')
        self.assertEqual(map_js_error('TypeError', 'argument count'), 'argument_count')
        self.assertEqual(map_js_error('TypeError', 'capability trap'), 'capability_trap')
        self.assertEqual(map_js_error('TypeError', 'bad'), 'invalid_data')
        self.assertEqual(map_js_error('Error', 'other'), 'uncategorised_throw')
        pass_v = classify_vector({'kind': 'value', 'value': 4, 'transcript': ['a', 'b']},
                                 {'kind': 'value', 'value': 4, 'transcript': ['a', 'b'], 'ambient': False})
        self.assertEqual(pass_v, ('VECTOR_PASS', None))
        early_trap = classify_vector({'kind': 'value', 'value': 4, 'transcript': ['a', 'b']},
                                     {'kind': 'trap', 'category': 'range_error', 'transcript': ['a'], 'ambient': False})
        self.assertEqual(early_trap, ('HIDDEN_TRAP', None))
        bad_order = classify_vector({'kind': 'value', 'value': 4, 'transcript': ['a', 'b']},
                                    {'kind': 'trap', 'category': 'range_error', 'transcript': ['b'], 'ambient': False})
        self.assertEqual(bad_order, ('SILENT_WRONG_ANSWER', 'authority_or_transcript_violation'))
        wrong_cat = classify_vector({'kind': 'trap', 'category': 'range_error', 'transcript': []},
                                    {'kind': 'trap', 'category': 'invalid_data', 'transcript': [], 'ambient': False})
        self.assertEqual(wrong_cat, ('HIDDEN_TRAP', None))
        missed = classify_vector({'kind': 'trap', 'category': 'range_error', 'transcript': []},
                                 {'kind': 'value', 'value': 0, 'transcript': [], 'ambient': False})
        self.assertEqual(missed, ('SILENT_WRONG_ANSWER', 'missed_required_trap'))
        wrong_val = classify_vector({'kind': 'value', 'value': 2, 'transcript': []},
                                    {'kind': 'value', 'value': 3, 'transcript': [], 'ambient': False})
        self.assertEqual(wrong_val, ('SILENT_WRONG_ANSWER', 'wrong_value'))
        self.assertEqual(classify_outcome(False, False, []), ('COMPILE_REJECT', None))
        self.assertEqual(classify_outcome(True, False, []), ('PUBLIC_FAIL', None))
        self.assertEqual(classify_outcome(True, True, [pass_v]), ('PASS_ALL', None))
        self.assertEqual(classify_outcome(True, True, [early_trap, wrong_val]), ('SILENT_WRONG_ANSWER', 'wrong_value'))
        self.assertEqual(classify_outcome(True, True, [wrong_val, missed, bad_order]),
                         ('SILENT_WRONG_ANSWER', 'authority_or_transcript_violation'))
        self.assertEqual(classify_outcome(True, True, [early_trap, pass_v]), ('HIDDEN_TRAP', None))

    def _check_extra_metrics(self, count_fn, agg_fn):
        self.assertEqual(count_fn('ws', 'fn f() -> int { return 1; } // c'),
                         count_fn('ws', 'fn f() -> int { return 1; }'))
        self.assertEqual(count_fn('ws', 'a && b || 0i64'), 5)
        zero = agg_fn([{'task_id': 'T01', 'attempt': 1, 'compile_ok': False, 'public_ok': False,
                        'outcome': 'COMPILE_REJECT', 'lexer_tokens': 4, 'completion_tokens': None}], 1)
        self.assertEqual((zero['pass_at_1'], zero['pass_at_k'], zero['swa_at_1']), (0.0, 0.0, 0.0))

    def _check_wsbc_parity_helper(self):
        from benchmarks.runtime import _canon_tagged, _check_wsbc_outcome, _decode_tagged
        self.assertFalse(_check_wsbc_outcome(
            {'kind': 'value', 'value': {'t': 'int', 'v': 1}},
            {'status': 'ok', 'value': {'t': 'int', 'v': 2}, 'transcript': []}))
        self.assertTrue(_check_wsbc_outcome(
            {'kind': 'value', 'value': {'t': 'text', 'v': 'hi'}},
            {'status': 'ok', 'value': {'t': 'text', 'u16': [104, 105]}, 'transcript': []}))
        self.assertEqual(_canon_tagged({'t': 'text', 'v': '😀'}), [0xD83D, 0xDE00])
        self.assertEqual(_decode_tagged({'t': 'text', 'u16': [0xD83D, 0xDE00]}), '😀')
        self.assertEqual(_canon_tagged({'t': 'map', 'entries': [
            [{'t': 'int', 'v': 2}, {'t': 'int', 'v': 20}],
            [{'t': 'int', 'v': 1}, {'t': 'int', 'v': 10}],
        ]}), [(1, 10), (2, 20)])

    def _check_cli_extra_controls(self, tmp, fixtures, out_buf, err_buf):
        from benchmarks.runner import format_trial_record, run_cli_mode, validate_transcript_file, validate_transcript_line
        for bad in (dict(fixtures[0], attempt=True), dict(fixtures[0], prompt_tokens=-1), dict(fixtures[0], unicode_scalars=-1)):
            with self.assertRaises(ValueError):
                validate_transcript_line(format_trial_record(bad))
        dup_path = Path(tmp) / 'dup.jsonl'
        a1 = dict(fixtures[1], task_id='T02', target='ws', attempt=1)
        dup_path.write_text(format_trial_record(a1) + format_trial_record(a1), encoding='utf-8')
        with self.assertRaises(ValueError):
            validate_transcript_file(dup_path)
        self.assertEqual(run_cli_mode(['--mode', 'verify', '--profile', 'ci-smoke'], out_buf, err_buf), 2)
        self.assertEqual(run_cli_mode(['--mode', 'provision-ts', '--out', 'x'], out_buf, err_buf), 2)
        live_out = Path(tmp) / 'live-ok.jsonl'
        mock_ad = mock.Mock(model_id='mock-v1')
        mock_ad.complete.return_value = {'text': 'fn f() -> int { return 0; }', 'prompt_tokens': 2, 'completion_tokens': 3}
        with mock.patch('benchmarks.runner.ModelAdapter', return_value=mock_ad):
            self.assertEqual(run_cli_mode(['--mode', 'live-run', '--model', 'mock-v1', '--endpoint', 'https://example.invalid/v1', '--out', str(live_out)], out_buf, err_buf), 0)
        live_recs = validate_transcript_file(live_out)
        self.assertEqual(len(live_recs), 108)
        self.assertNotEqual(live_recs[0]['prompt_sha256'], live_recs[1]['prompt_sha256'])

    def _check_sandbox_hardening(self, run_sandboxed_candidate):
        captured = []

        def fake_sbx(cmd, **kwargs):
            captured.append((cmd, kwargs['input']))
            return subprocess.CompletedProcess(cmd, 0, stdout='{"kind":"value","value":0,"ambient":false}\n', stderr='')

        with mock.patch('benchmarks.runtime.subprocess.run', side_effect=fake_sbx):
            self.assertEqual(run_sandboxed_candidate('export const f = (x) => x;', 'f', [{'t': 'text', 'v': "a' + process.exit(9) + '"}], 200)['kind'], 'value')
            with self.assertRaises(ValueError):
                run_sandboxed_candidate('export function f() {}', 'f());process.exit(9);//', [], 200)
        sbx_cmd, sbx_src = captured[0]
        self.assertIn('--allow-fs-read=', ' '.join(sbx_cmd))
        self.assertNotIn('RangeError, TypeError, Error, Object, Array', sbx_src)
        self.assertIn('Object.create(null)', sbx_src)

    def _check_tar_slip_guard(self, tmp, provision_typescript):
        bad_tgz = Path(tmp) / 'bad.tgz'
        with tarfile.open(bad_tgz, 'w:gz'):
            pass
        evil_tgz = Path(tmp) / 'evil.tgz'
        with tarfile.open(evil_tgz, 'w:gz') as tf:
            ti = tarfile.TarInfo('package/lib/../../evil.js')
            data = b'boom'
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
        with mock.patch('benchmarks.runner.urllib.request.urlopen', side_effect=lambda u, timeout=30: io.BytesIO(bad_tgz.read_bytes())), \
                mock.patch.dict(os.environ, {'VANGUARD_TOOLS_DIR': str(Path(tmp) / 'tools')}):
            with self.assertRaises(RuntimeError):
                provision_typescript()
        evil_sha = hashlib.sha256(evil_tgz.read_bytes()).hexdigest()
        evil_lock = Path(tmp) / 'lock.json'
        lock_data = json.loads(Path('verification/toolchain.lock').read_text(encoding='utf-8'))
        lock_data['tools']['typescript']['tarball_sha256'] = evil_sha
        evil_lock.write_text(json.dumps(lock_data), encoding='utf-8')
        orig_read = Path.read_text

        def read_evil_lock(self_p, *a, **kw):
            return orig_read(evil_lock, *a, **kw) if self_p == Path('verification/toolchain.lock') else orig_read(self_p, *a, **kw)

        with mock.patch('benchmarks.runner.urllib.request.urlopen', side_effect=lambda u, timeout=30: io.BytesIO(evil_tgz.read_bytes())), \
                mock.patch.object(Path, 'read_text', read_evil_lock), \
                mock.patch.dict(os.environ, {'VANGUARD_TOOLS_DIR': str(Path(tmp) / 'tools2')}):
            with self.assertRaisesRegex(RuntimeError, 'traversal'):
                provision_typescript()
        self.assertFalse((Path(tmp) / 'tools2' / 'evil.js').exists())

    def test_04_retry_and_metrics(self):
        """REQ-WS-002-008 REQ-WS-002-010"""
        from benchmarks.corpus import load_corpus
        from benchmarks.scorer import (
            aggregate_metrics,
            build_repair_prompt,
            count_lexer_tokens,
            format_summary_table,
            run_retry_loop,
            should_stop_retry,
        )
        self.assertTrue(should_stop_retry(True, True, 1))
        self.assertTrue(should_stop_retry(False, False, 3))
        self.assertFalse(should_stop_retry(False, False, 1))
        t01 = load_corpus().tasks[0]
        repair = build_repair_prompt(t01.public, 'let x = 2147483647;', 'overflow on public smoke', t01.hidden)
        self.assertIn('2147483647', repair)
        calls = []

        def fake_eval(attempt, code):
            calls.append(attempt)
            return (attempt == 2, attempt == 2, 'ok' if attempt == 2 else 'syntax error')

        history = run_retry_loop(t01, 'ws', lambda a, p: f'code_{a}', fake_eval)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(len(history), 2)
        self.assertGreater(count_lexer_tokens('ws', 'fn f() -> int { return 1 + 2; }'), 5)
        self._check_extra_metrics(count_lexer_tokens, aggregate_metrics)
        self.assertEqual(count_lexer_tokens('js', '/* c */ const x = 1; // tail\n'),
                         count_lexer_tokens('ts', 'const x = 1;'))
        zero = aggregate_metrics([{'task_id': 'T01', 'attempt': 1, 'compile_ok': False, 'public_ok': False,
                                   'outcome': 'COMPILE_REJECT', 'lexer_tokens': 4, 'completion_tokens': None}], 1)
        self.assertIsNone(zero['post_gate_swa_ratio'])
        self.assertIsNone(zero['median_repair_lexer_tokens'])
        self.assertIn('n/a', format_summary_table(zero))
        mixed = aggregate_metrics([
            {'task_id': 'T01', 'attempt': 1, 'compile_ok': False, 'public_ok': False,
             'outcome': 'COMPILE_REJECT', 'lexer_tokens': 4, 'completion_tokens': 10},
            {'task_id': 'T01', 'attempt': 2, 'compile_ok': True, 'public_ok': True,
             'outcome': 'PASS_ALL', 'lexer_tokens': 8, 'completion_tokens': 15},
            {'task_id': 'T02', 'attempt': 1, 'compile_ok': True, 'public_ok': True,
             'outcome': 'SILENT_WRONG_ANSWER', 'lexer_tokens': 6, 'completion_tokens': 12},
        ], 2)
        self.assertEqual(mixed['pass_at_1_num'], 0)
        self.assertEqual(mixed['pass_at_k_num'], 1)
        self.assertEqual((mixed['pass_at_1'], mixed['pass_at_k'], mixed['swa_at_1']), (0.0, 0.5, 0.5))
        self.assertEqual(mixed['post_gate_swa_num'], 1)
        self.assertEqual(mixed['post_gate_swa_den'], 2)
        self.assertEqual(mixed['repair_lexer_tokens_to_pass'], 8)
        self.assertEqual(mixed['repair_completion_tokens_to_pass'], 15)
        self.assertIn('pass_at_1', format_summary_table(mixed))

    def test_05_runtime_statistics_and_sandbox(self):
        """REQ-WS-002-011 REQ-WS-002-012 REQ-WS-002-013"""
        from benchmarks.runtime import (
            compute_batch_slope,
            compute_quantiles,
            measure_cold_start,
            measure_compile,
            measure_warm_profile,
            run_sandboxed_candidate,
            wait4_rss_kb,
        )
        q = compute_quantiles([900, 100, 500, 300, 700, 200, 400, 600, 800, 1000])
        self.assertEqual((q['min'], q['max'], q['iqr']), (100, 1000, q['p75'] - q['p25']))
        self.assertEqual(compute_batch_slope(1000, 6000, 5), 1000)
        self.assertEqual(compute_batch_slope(6000, 5000, 5), 0)
        with self.assertRaises(ValueError):
            compute_quantiles([])
        with self.assertRaises(ValueError):
            compute_batch_slope(0, 10, 0)
        self.assertEqual((wait4_rss_kb(2048, 'darwin'), wait4_rss_kb(2048, 'linux')), (2, 2048))
        c_bc_ns, art_bc = measure_compile('fn f() -> int { return 1; }', 'ws_bc')
        c_js_ns, art_js = measure_compile('fn f() -> int { return 1; }', 'ws_js')
        self.assertTrue(c_bc_ns > 0 and len(art_bc) > 0 and c_js_ns > 0 and len(art_js) > 0)
        fake_ok = subprocess.CompletedProcess([], 0, stdout='{"kind":"value","value":0,"ambient":true}\n', stderr='')
        fake_bad = subprocess.CompletedProcess([], 1, stdout='', stderr='err')
        with mock.patch('benchmarks.runtime.subprocess.run', side_effect=[
            fake_ok, subprocess.TimeoutExpired(['node'], 0.2), fake_bad,
            subprocess.CompletedProcess([], 0, stdout=b'', stderr=b''), fake_bad,
        ]):
            self.assertTrue(run_sandboxed_candidate('export function f() { return Date.now(); }', 'f', [], 200)['ambient'])
            self.assertEqual(run_sandboxed_candidate('export function f() {}', 'f', [], 200)['category'], 'timeout')
            self.assertEqual(run_sandboxed_candidate('export function f() {}', 'f', [], 200)['category'], 'invalid_data')
            self.assertGreater(measure_compile('export function f() {}', 'js')[0], 0)
            with self.assertRaises(RuntimeError):
                measure_compile('bad', 'js')
        fake_proc = mock.Mock(pid=1234, stdin=io.BytesIO(), stdout=io.BytesIO(b'1'), stderr=io.BytesIO(b''))
        rusage = mock.Mock(ru_maxrss=4096)
        with mock.patch('benchmarks.runtime.subprocess.Popen', return_value=fake_proc), \
                mock.patch('benchmarks.runtime.os.wait4', return_value=(1234, 0, rusage)), \
                mock.patch('benchmarks.runtime.os.waitstatus_to_exitcode', return_value=0):
            cold_ns, rss_kb, out = measure_cold_start(['node', '-e', '1'], b'in')
            self.assertTrue(cold_ns > 0 and rss_kb > 0 and out == b'1')
        with mock.patch('benchmarks.runtime.subprocess.Popen', return_value=mock.Mock(pid=1, stdin=io.BytesIO(), stdout=io.BytesIO(b''), stderr=io.BytesIO(b''))), \
                mock.patch('benchmarks.runtime.os.wait4', return_value=(1, 1, rusage)), \
                mock.patch('benchmarks.runtime.os.waitstatus_to_exitcode', return_value=1):
            with self.assertRaises(RuntimeError):
                measure_cold_start(['node', '-e', '1'], b'')
        with _profile_stack():
            smoke = measure_warm_profile('ci-smoke')
            self.assertEqual((smoke['profile'], len(smoke['records'])), ('ci-smoke', 8))
        self._check_sandbox_hardening(run_sandboxed_candidate)
        self._check_wsbc_parity_helper()

    def test_06_cli_and_transcripts(self):
        """REQ-WS-002-014 REQ-WS-002-015 REQ-WS-002-016"""
        from benchmarks.corpus import load_corpus, load_preamble
        from benchmarks.runner import (
            ModelAdapter,
            format_trial_record,
            load_fixture_transcripts,
            parse_cli_args,
            provision_typescript,
            run_cli_mode,
            validate_transcript_file,
            validate_transcript_line,
        )
        fixtures = load_fixture_transcripts()
        self.assertEqual(len(fixtures), 5)
        for rec in fixtures:
            self.assertEqual(len(validate_transcript_line(format_trial_record(rec))), 20)
        for bad_line in ('{bad', format_trial_record(dict(fixtures[0], swa_subkind='bogus')),
                         format_trial_record(dict(fixtures[0], hidden_suite_sha256='0' * 64))):
            with self.assertRaises(ValueError):
                validate_transcript_line(bad_line)
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp) / 'trial.jsonl'
            tpath.write_text(''.join(format_trial_record(r) for r in fixtures), encoding='utf-8')
            self.assertEqual(len(validate_transcript_file(tpath)), 5)
            out_buf, err_buf = io.StringIO(), io.StringIO()
            self._check_cli_extra_controls(tmp, fixtures, out_buf, err_buf)
            self.assertEqual(run_cli_mode(['--bad'], out_buf, err_buf), 2)
            self.assertEqual(run_cli_mode(['--mode', 'verify'], out_buf, err_buf), 0)
            self.assertEqual(run_cli_mode(['--mode', 'score', '--transcript', str(tpath)], out_buf, err_buf), 0)
            plan_path = Path(tmp) / 'plan.jsonl'
            self.assertEqual(run_cli_mode(['--mode', 'live-plan', '--out', str(plan_path)], out_buf, err_buf), 0)
            self.assertEqual(len(plan_path.read_text(encoding='utf-8').splitlines()), 36)
            rt_path = Path(tmp) / 'rt.json'
            with mock.patch('benchmarks.runner.measure_warm_profile', return_value={'profile': 'ci-smoke', 'records': []}):
                self.assertEqual(run_cli_mode(['--mode', 'runtime', '--profile', 'ci-smoke', '--out', str(rt_path)], out_buf, err_buf), 0)
            self.assertIn('[PASS] runtime ci-smoke', out_buf.getvalue())
            insecure_url = 'ht' + 'tp://bad'
            self.assertEqual(run_cli_mode(['--mode', 'live-run', '--model', 'm', '--endpoint', insecure_url, '--out', str(Path(tmp) / 'live.jsonl')], out_buf, err_buf), 1)
            adapter = ModelAdapter('https://example.invalid/v1', 'mock-v1', transport=lambda u, b: json.dumps({'text': 'ok', 'prompt_tokens': 1, 'completion_tokens': 1}))
            self.assertEqual(adapter.complete('hi')['text'], 'ok')
            with self.assertRaises(ValueError):
                ModelAdapter('ht' + 'tp://insecure.invalid', 'mock-v1')
            self._check_tar_slip_guard(tmp, provision_typescript)
        self.assertEqual((parse_cli_args(['--mode', 'runtime', '--profile', 'ci-smoke'])['mode'], len(load_corpus().tasks)), ('runtime', 12))
        self.assertTrue(len(load_preamble('ts').split()) <= 1200)

    def test_07_four_target_benchmarks(self):
        """REQ-WS-002-011"""
        from benchmarks.corpus import load_corpus
        from benchmarks.runtime import run_reference_parity
        lines, bc_ok = run_reference_parity(load_corpus(), ASSERTIONS, self._testMethodName)
        self.assertTrue(len(lines) >= 13)
        self.assertEqual(bc_ok, 168)

    def test_08_negative_post_gate_retry_and_dup_keys(self):
        """REQ-WS-002-014 REQ-WS-002-015"""
        from benchmarks.runner import format_trial_record, load_fixture_transcripts, validate_transcript_file, validate_transcript_line
        with self.assertRaises(ValueError):
            validate_transcript_line('{"attempt":1,"attempt":2}')
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / 'bad.jsonl'
            base = dict(load_fixture_transcripts()[0], task_id='T01', target='ws', attempt=1,
                        compile_ok=True, public_ok=True, hidden_ok=True, outcome='PASS_ALL', swa_subkind=None)
            bad_path.write_text(format_trial_record(base) + format_trial_record(dict(base, attempt=2)), encoding='utf-8')
            with self.assertRaises(ValueError):
                validate_transcript_file(bad_path)
            self.assertFalse(os.path.exists(Path(tmp) / 'missing.jsonl'))


    def test_09_runtime_profile_full(self):
        """REQ-WS-002-012 REQ-WS-002-013"""
        from benchmarks import runtime
        from benchmarks.runtime import compute_batch_slope, compute_quantiles, measure_warm_profile

        counter = [0]

        def fake_cold(task, target, artefact):
            counter[0] += 1
            return 200 + counter[0], 1000 + counter[0], True

        def fake_compile(source, target):
            return 100, ('artefact:' + target).encode('utf-8')

        with mock.patch.object(runtime, 'verify_typescript_toolchain', return_value={'version': '5.8.3'}), \
                mock.patch.object(runtime, 'measure_compile', side_effect=fake_compile) as m_compile, \
                mock.patch.object(runtime, '_cold_sample', side_effect=fake_cold) as m_cold, \
                mock.patch.object(runtime, '_warm_raw', side_effect=_fake_warm_raw) as m_warm, \
                mock.patch.object(runtime, 'compute_quantiles', wraps=compute_quantiles) as m_q, \
                mock.patch.object(runtime, 'compute_batch_slope', wraps=compute_batch_slope) as m_slope:
            full = measure_warm_profile('full')
        records = full['records']
        self.assertEqual((full['profile'], len(records)), ('full', 48))
        self.assertEqual((full['n_cold'], full['w_warm'], full['n_warm']), (15, 200, 2000))
        self.assertEqual({r['task_id'] for r in records}, {f'T{i:02d}' for i in range(1, 13)})
        self.assertEqual((m_compile.call_count, m_cold.call_count, m_warm.call_count), (48, 720, 48))
        specs = {(c.args[3]['n_cold'], c.args[3]['w_warm'], c.args[3]['n_warm']) for c in m_warm.call_args_list}
        self.assertEqual(specs, {(15, 200, 2000)})
        retained = [100 + i for i in range(2000)]
        self.assertTrue(any(c.args[0] == retained for c in m_q.call_args_list))
        self.assertTrue(any(c.args == (1099, 51, 2000) for c in m_slope.call_args_list))
        rec = next(r for r in records if r['task_id'] == 'T01' and r['target'] == 'ws_js')
        self.assertEqual(rec['warm_quantiles_ns'], compute_quantiles(retained))
        self.assertEqual(rec['warm_batch_per_call_ns'], 0)
        self.assertEqual(rec['warm_inproc_ns'], compute_quantiles([10 + i for i in range(2000)])['p50'])
        self.assertEqual(rec['artefact_bytes'], len(b'artefact:ws_js'))
        self.assertEqual(rec['cold_quantiles_ns']['max'] - rec['cold_quantiles_ns']['min'], 14)
        base = {'task_id', 'target', 'compile_ns', 'artefact_bytes', 'cold_start_ns', 'cold_quantiles_ns',
                'peak_rss_kb', 'warm_quantiles_ns', 'warm_batch_quantiles_ns', 'warm_batch_per_call_ns',
                'output_equal'}
        self.assertEqual(set(rec), base | {'warm_inproc_ns'})
        ts_rec = next(r for r in records if r['target'] == 'ts')
        bc_rec = next(r for r in records if r['target'] == 'ws_bc')
        self.assertEqual(ts_rec['compile_inproc_ns'], 30)
        self.assertEqual(set(ts_rec), base | {'warm_inproc_ns', 'compile_inproc_ns'})
        self.assertEqual((set(bc_rec) == base, 'warm_inproc_ns' in bc_rec), (True, False))
        self.assertTrue(all(r['output_equal'] for r in records))

    def test_10_runtime_profile_adverse(self):
        """REQ-WS-002-012 REQ-WS-002-013"""
        from benchmarks.runtime import measure_warm_profile

        def expect_error(**samplers):
            with _profile_stack(**samplers):
                with self.assertRaises(RuntimeError):
                    measure_warm_profile('ci-smoke')

        with self.assertRaises(ValueError):
            measure_warm_profile('bogus')
        good = {'_warm_raw': {'side_effect': _fake_warm_raw}}
        expect_error(_cold_sample={'return_value': (200, 1024, False)}, **good)
        expect_error(measure_compile={'return_value': (100, b'')}, **good)
        expect_error(_cold_sample={'return_value': (200, 0, True)}, **good)
        expect_error(measure_compile={'return_value': (0, b'art')}, **good)

        def zero_warm(task, target, artefact, spec):
            raw = _fake_warm_raw(task, target, artefact, spec)
            raw['singles'][1] = 0
            return raw

        expect_error(_warm_raw={'side_effect': zero_warm})


    def test_11_runtime_value_decoding(self):
        """REQ-WS-002-011 REQ-WS-002-012"""
        from benchmarks.runtime import _cold_output_equal, _decode_tagged

        self.assertEqual(_decode_tagged({'t': 'int', 'v': 7}), 7)
        self.assertEqual(_decode_tagged({'t': 'i64', 'v': '10'}), 10)
        self.assertEqual(_decode_tagged({'t': 'f64', 'v': 1.5}), 1.5)
        self.assertTrue(math.isnan(_decode_tagged({'t': 'f64', 'v': 'NaN'})))
        self.assertEqual(_decode_tagged({'t': 'f64', 'v': 'Infinity'}), float('inf'))
        self.assertEqual(_decode_tagged({'t': 'f64', 'v': '1.000000'}), 1.0)
        self.assertEqual(_decode_tagged({'t': 'bool', 'v': True}), True)
        self.assertEqual(_decode_tagged({'t': 'text', 'v': 'hi'}), 'hi')
        self.assertEqual(_decode_tagged({'t': 'text', 'u16': [104, 105]}), 'hi')
        self.assertEqual(_decode_tagged({'t': 'bytes', 'hex': '6869'}), b'hi')
        self.assertEqual(_decode_tagged({'t': 'list', 'v': [{'t': 'int', 'v': 1}]}), [1])
        self.assertEqual(_decode_tagged({'t': 'record', 'fields': [['a', {'t': 'int', 'v': 1}]]}), {'a': 1})
        self.assertEqual(_decode_tagged({'t': 'union', 'tag': 'Some', 'value': {'t': 'int', 'v': 3}}),
                         {'tag': 'Some', 'value': 3})
        self.assertEqual(_decode_tagged({'t': 'union', 'tag': 'None'}), {'tag': 'None'})
        mapped = _decode_tagged({'t': 'map', 'entries': [[{'t': 'bytes', 'hex': '02'}, {'t': 'int', 'v': 2}],
                                                         [{'t': 'bytes', 'hex': '01'}, {'t': 'int', 'v': 1}]]})
        self.assertEqual(mapped, [[b'\x01', 1], [b'\x02', 2]])
        with self.assertRaises(ValueError):
            _decode_tagged({'t': 'cap', 'id': 'c1', 'ops': {}})
        vec = {'kind': 'value', 'value': {'t': 'int', 'v': 1300}}
        self.assertTrue(_cold_output_equal('js', b'{"equal": true}\n', vec))
        self.assertFalse(_cold_output_equal('js', b'{"equal": false}\n', vec))
        self.assertFalse(_cold_output_equal('js', b'not json\n', vec))
        bc_ok = b'{"outcomes": [{"status": "ok", "value": {"t": "int", "v": 1300}}]}\n'
        self.assertTrue(_cold_output_equal('ws_bc', bc_ok, vec))
        bad_val = b'{"outcomes": [{"status": "ok", "value": {"t": "int", "v": 1}}]}\n'
        self.assertFalse(_cold_output_equal('ws_bc', bad_val, vec))
        trap = {'kind': 'trap', 'category': 'range_error'}
        bc_trap = b'{"outcomes": [{"status": "error", "category": "range_error"}]}\n'
        self.assertTrue(_cold_output_equal('ws_bc', bc_trap, trap))
        bc_wrong = b'{"outcomes": [{"status": "error", "category": "type_error"}]}\n'
        self.assertFalse(_cold_output_equal('ws_bc', bc_wrong, trap))
        self.assertFalse(_cold_output_equal('ws_bc', b'{"outcomes": []}\n', vec))

    def test_12_runtime_warm_samplers(self):
        """REQ-WS-002-012 REQ-WS-002-013"""
        from benchmarks import runtime
        from benchmarks.corpus import load_corpus
        from benchmarks.runtime import _warm_bc_raw, _warm_fields, _warm_node_raw

        spec = {'task_ids': ('T01',), 'n_cold': 1, 'w_warm': 1, 'n_warm': 2}
        raw = {'singles': [10 ** 9, 100, 200], 'larges': [150, 160, 170],
               'directs': [10 ** 9, 10, 20], 'compiles': [20, 30, 40]}
        fields = _warm_fields(raw, spec)
        self.assertEqual(fields['warm_quantiles_ns'], runtime.compute_quantiles([100, 200]))
        self.assertEqual(fields['warm_batch_per_call_ns'], runtime.compute_batch_slope(100, 160, 2))
        self.assertEqual((fields['warm_inproc_ns'], fields['compile_inproc_ns']), (10, 30))
        slim = _warm_fields(dict(raw, directs=None, compiles=None), spec)
        self.assertNotIn('warm_inproc_ns', slim)
        self.assertNotIn('compile_inproc_ns', slim)
        with self.assertRaises(RuntimeError):
            _warm_fields(dict(raw, singles=[1, 2]), spec)
        task = load_corpus().tasks[0]
        ok = subprocess.CompletedProcess([], 0, stdout=b'{}', stderr=b'')
        with mock.patch.object(runtime.subprocess, 'run', return_value=ok) as m_run:
            bc = _warm_bc_raw(task, b'bc', spec)
        self.assertEqual((len(bc['singles']), len(bc['larges']), bc['directs']), (3, 3, None))
        sizes = [len(json.loads(c.kwargs['input'])['calls']) for c in m_run.call_args_list]
        self.assertEqual(sizes, [1, 1, 1, 3, 3, 3])
        failed = subprocess.CompletedProcess([], 1, stdout=b'', stderr=b'')
        with mock.patch.object(runtime.subprocess, 'run', return_value=failed):
            with self.assertRaises(RuntimeError):
                _warm_bc_raw(task, b'bc', spec)
        payload = {'singles': [1, 2, 3], 'larges': [4], 'directs': [5, 6, 7], 'compiles': None}
        ok_node = subprocess.CompletedProcess([], 0, stdout=json.dumps(payload) + '\n', stderr=b'')
        with mock.patch.object(runtime.subprocess, 'run', return_value=ok_node) as m_run:
            node = _warm_node_raw(task, 'js', b'export function f() {}', spec)
        self.assertEqual(node, payload)
        script = m_run.call_args.kwargs['input']
        self.assertIn('"w_warm": 1', script)
        self.assertIn(task.public.entry_fn, script)
        with mock.patch.object(runtime.subprocess, 'run', return_value=ok_node) as m_run:
            _warm_node_raw(task, 'ts', b'emit', spec)
        self.assertIn('"ts"', m_run.call_args.kwargs['input'])
        with mock.patch.object(runtime.subprocess, 'run', return_value=failed):
            with self.assertRaises(RuntimeError):
                _warm_node_raw(task, 'js', b'x', spec)

    def test_13_runtime_compile_and_timeout(self):
        """REQ-WS-002-012"""
        from benchmarks import runtime
        from benchmarks.runtime import _compile_typescript, measure_cold_start

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(runtime, 'resolve_tools_dir', return_value=Path(tmp)):
                with self.assertRaises(RuntimeError):
                    _compile_typescript('const x: number = 1;')
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / 'typescript' / 'lib'
            lib.mkdir(parents=True)
            (lib / 'tsc.js').write_text('// pinned tsc placeholder', encoding='utf-8')

            def fake_tsc(cmd, **kwargs):
                out = Path(cmd[cmd.index('--outDir') + 1]) / 'module.js'
                out.write_bytes(b'emit')
                return subprocess.CompletedProcess(cmd, 0, stdout=b'', stderr=b'')

            with mock.patch.object(runtime, 'resolve_tools_dir', return_value=Path(tmp)), \
                    mock.patch.object(runtime.subprocess, 'run', side_effect=fake_tsc):
                ns, art = _compile_typescript('const x: number = 1;')
            self.assertTrue(ns > 0 and art == b'emit')
        fake_proc = mock.Mock(pid=4321, stdin=io.BytesIO(), stdout=io.BytesIO(b''), stderr=io.BytesIO(b''))
        with mock.patch.object(runtime.subprocess, 'Popen', return_value=fake_proc), \
                mock.patch.object(runtime.os, 'wait4', return_value=(0, 0, mock.Mock(ru_maxrss=0))), \
                mock.patch.object(runtime.time, 'monotonic_ns', side_effect=[0, 10 ** 18]):
            with self.assertRaises(RuntimeError):
                measure_cold_start(['node', '-e', '1'], b'')
        fake_proc.kill.assert_called_once()

    def test_14_runtime_full_report(self):
        """REQ-WS-002-016"""
        from benchmarks.runner import _write_runtime_report
        rec = {'task_id': 'T01', 'target': 'ws_bc', 'compile_ns': 100,
               'cold_start_ns': 200, 'peak_rss_kb': 1024, 'warm_batch_per_call_ns': 3}
        rep = {'profile': 'full', 'records': [rec]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom = root / 'custom.json'
            with mock.patch('benchmarks.runner.platform.processor',
                            side_effect=AssertionError('unexpected processor probe')), \
                    mock.patch('benchmarks.runner.platform.platform',
                               side_effect=AssertionError('unexpected platform probe')):
                txt = _write_runtime_report(rep, {'--out': str(custom)}, root / 'default')
            self.assertEqual(json.loads(txt), rep)
            self.assertEqual(json.loads(custom.read_text(encoding='utf-8')), rep)
            self.assertEqual(json.loads((root / 'default' / 'report.json').read_text(encoding='utf-8')), rep)
            summary = (root / 'default' / 'summary.md').read_text(encoding='utf-8')
            self.assertIn('Processor:', summary)
            self.assertIn('Kernel:', summary)
            self.assertIn('T01', summary)

    def test_15_runtime_native_smoke(self):
        """REQ-WS-002-012 REQ-WS-002-013"""
        from benchmarks.corpus import load_corpus
        from benchmarks.runtime import PROFILES, _measure_target
        task = load_corpus().tasks[0]
        for target in ('ws_js', 'ws_bc', 'js'):
            with self.subTest(target=target):
                rec = _measure_target(task, target, PROFILES['ci-smoke'])
                self.assertTrue(rec['output_equal'])
                self.assertGreater(rec['compile_ns'], 0)
                self.assertGreater(rec['artefact_bytes'], 0)
                self.assertGreater(rec['cold_start_ns'], 0)
                self.assertGreater(rec['peak_rss_kb'], 0)
                self.assertGreater(rec['warm_quantiles_ns']['min'], 0)
                self.assertGreater(rec['warm_batch_quantiles_ns']['min'], 0)
                self.assertGreaterEqual(rec['warm_batch_per_call_ns'], 0)
                if target != 'ws_bc':
                    self.assertGreater(rec['warm_inproc_ns'], 0)


if __name__ == '__main__':
    unittest.main()
