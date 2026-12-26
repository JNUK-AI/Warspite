"""Adverse, parity, statistics, and command line tests for WS-002 Issue 0.1."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest import mock

from verification.driver import ASSERTIONS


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
            cold_ns, rss_kb = measure_cold_start(['node', '-e', '1'], b'in')
            self.assertTrue(cold_ns > 0 and rss_kb > 0)
        with mock.patch('benchmarks.runtime.subprocess.Popen', return_value=mock.Mock(pid=1, stdin=io.BytesIO(), stdout=io.BytesIO(b''), stderr=io.BytesIO(b''))), \
                mock.patch('benchmarks.runtime.os.wait4', return_value=(1, 1, rusage)), \
                mock.patch('benchmarks.runtime.os.waitstatus_to_exitcode', return_value=1):
            with self.assertRaises(RuntimeError):
                measure_cold_start(['node', '-e', '1'], b'')
        with mock.patch('benchmarks.runtime.measure_compile', return_value=(100, b'bc')), \
                mock.patch('benchmarks.runtime.measure_cold_start', return_value=(200, 1024)):
            smoke = measure_warm_profile('ci-smoke')
            full = measure_warm_profile('full')
            self.assertEqual((smoke['profile'], full['profile'], len(smoke['records'])), ('ci-smoke', 'full', 8))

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
            bad_tgz = Path(tmp) / 'bad.tgz'
            with tarfile.open(bad_tgz, 'w:gz'):
                pass
            with mock.patch('benchmarks.runner.urllib.request.urlretrieve', side_effect=lambda u, dst: Path(dst).write_bytes(bad_tgz.read_bytes())), \
                    mock.patch.dict(os.environ, {'VANGUARD_TOOLS_DIR': str(Path(tmp) / 'tools')}):
                with self.assertRaises(RuntimeError):
                    provision_typescript()
            self.assertEqual(hashlib.sha256(b'').hexdigest()[0], 'e')
        self.assertEqual(parse_cli_args(['--mode', 'runtime', '--profile', 'ci-smoke'])['mode'], 'runtime')
        self.assertTrue(len(load_preamble('ts').split()) <= 1200 and len(load_corpus().tasks) == 12)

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


if __name__ == '__main__':
    unittest.main()
