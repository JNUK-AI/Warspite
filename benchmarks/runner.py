"""Transcript validation, recording, model adapter, and command line runner."""
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
import tarfile
import urllib.request

from benchmarks.corpus import build_task_prompt, load_corpus, load_preamble, verify_typescript_toolchain
from benchmarks.runtime import measure_warm_profile, run_reference_parity
from benchmarks.scorer import aggregate_metrics, count_lexer_tokens, run_retry_loop
from verification.driver import ASSERTIONS

_HEX64 = re.compile(r'^[0-9a-f]{64}$')
_VALID_TARGETS = {'ws', 'js', 'ts'}
_VALID_OUTCOMES = {'PASS_ALL', 'COMPILE_REJECT', 'PUBLIC_FAIL', 'HIDDEN_TRAP', 'SILENT_WRONG_ANSWER'}
_VALID_SUBKINDS = {'authority_or_transcript_violation', 'missed_required_trap', 'wrong_value'}
_CLOSED_KEYS = {
    'attempt', 'code_sha256', 'code_utf8_bytes', 'compile_ok', 'completion_tokens',
    'hidden_ok', 'hidden_suite_sha256', 'lexer_tokens', 'model_id', 'outcome',
    'preamble_sha256', 'prompt_sha256', 'prompt_tokens', 'public_ok',
    'schema_version', 'swa_subkind', 'target', 'task_id', 'temperature_milli',
    'unicode_scalars',
}


def _no_dup_pairs(pairs):
    """Reject duplicate object keys while parsing transcript records.

    @satisfies REQ-WS-002-014
    """
    obj = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f'duplicate JSON key: {key}')
        obj[key] = val
    return obj


def _check_transcript_digests(rec):
    """Verify task identity, digests, and silent-wrong-answer subkind rules.

    @satisfies REQ-WS-002-014
    """
    swa_ok = (rec['swa_subkind'] in _VALID_SUBKINDS) if rec['outcome'] == 'SILENT_WRONG_ANSWER' else (rec['swa_subkind'] is None)
    if not swa_ok:
        raise ValueError('invalid swa_subkind for outcome')
    for field in ('code_sha256', 'hidden_suite_sha256', 'preamble_sha256', 'prompt_sha256'):
        if not isinstance(rec[field], str) or not _HEX64.match(rec[field]):
            raise ValueError(f'invalid digest in {field}')
    by_id = {t.public.task_id: t for t in load_corpus().tasks}
    task = by_id.get(rec['task_id'])
    if task is None or rec['hidden_suite_sha256'] != task.hidden.digest:
        raise ValueError('unknown task_id or hidden_suite_sha256 mismatch')
    if rec['preamble_sha256'] != hashlib.sha256(load_preamble(rec['target']).encode('utf-8')).hexdigest():
        raise ValueError('preamble_sha256 mismatch')


def _check_transcript_counts(rec):
    """Verify strict integer types and non-negative bounds for transcript counts.

    @satisfies REQ-WS-002-014
    """
    for int_key in ('attempt', 'lexer_tokens', 'code_utf8_bytes', 'unicode_scalars', 'temperature_milli'):
        if type(rec[int_key]) is not int:
            raise ValueError(f'non-integer field: {int_key}')
    for opt_key in ('prompt_tokens', 'completion_tokens'):
        if rec[opt_key] is not None and (type(rec[opt_key]) is not int or rec[opt_key] < 0):
            raise ValueError(f'invalid token count: {opt_key}')
    if not (1 <= rec['attempt'] <= 3) or rec['lexer_tokens'] < 0 or rec['code_utf8_bytes'] < 0 or rec['unicode_scalars'] < 0:
        raise ValueError('invalid attempt or token count')


def validate_transcript_line(line):
    """Validate one canonical 20-key JSON Lines transcript record.

    @satisfies REQ-WS-002-014
    """
    try:
        rec = json.loads(line, object_pairs_hook=_no_dup_pairs)
    except json.JSONDecodeError as exc:
        raise ValueError('malformed JSON transcript line') from exc
    if not isinstance(rec, dict) or set(rec) != _CLOSED_KEYS:
        raise ValueError('invalid transcript key set')
    if rec['schema_version'] != 1 or rec['target'] not in _VALID_TARGETS or rec['outcome'] not in _VALID_OUTCOMES:
        raise ValueError('invalid transcript header fields')
    _check_transcript_counts(rec)
    _check_transcript_digests(rec)
    return rec


def validate_transcript_file(path):
    """Validate every record and retry stopping rule in a transcript file.

    @satisfies REQ-WS-002-014
    """
    text = sys.stdin.read() if str(path) == '-' else Path(path).read_text(encoding='utf-8')
    records = [validate_transcript_line(line) for line in text.splitlines() if line.strip()]
    stopped, seen_attempts = set(), {}
    for rec in records:
        key = (rec['task_id'], rec['target'])
        if key in stopped:
            raise ValueError('retry continued after compilation and public smoke passed')
        expected = seen_attempts.get(key, 0) + 1
        if rec['attempt'] != expected:
            raise ValueError('non-sequential or duplicate attempt number')
        seen_attempts[key] = expected
        if rec['compile_ok'] and rec['public_ok']:
            stopped.add(key)
    return records


def format_trial_record(record):
    """Serialise one trial record as canonical sorted compact JSON Lines.

    @satisfies REQ-WS-002-015
    """
    return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n'


def load_fixture_transcripts():
    """Return five deterministic offline fixtures covering all outcome classes.

    @satisfies REQ-WS-002-015
    """
    by_id = {t.public.task_id: t for t in load_corpus().tasks}
    specs = [
        ('T01', 'ws', True, True, True, 'PASS_ALL', None),
        ('T02', 'ws', False, False, False, 'COMPILE_REJECT', None),
        ('T03', 'js', True, False, False, 'PUBLIC_FAIL', None),
        ('T04', 'ts', True, True, False, 'HIDDEN_TRAP', None),
        ('T09', 'js', True, True, False, 'SILENT_WRONG_ANSWER', 'wrong_value'),
    ]
    out = []
    for tid, target, c_ok, p_ok, h_ok, outcome, sub in specs:
        primer = load_preamble(target)
        code = by_id[tid].references[target]
        prompt = build_task_prompt(by_id[tid].public, primer)
        out.append({
            'attempt': 1, 'code_sha256': hashlib.sha256(code.encode('utf-8')).hexdigest(),
            'code_utf8_bytes': len(code.encode('utf-8')), 'compile_ok': c_ok, 'completion_tokens': 42,
            'hidden_ok': h_ok, 'hidden_suite_sha256': by_id[tid].hidden.digest,
            'lexer_tokens': count_lexer_tokens(target, code), 'model_id': 'synthetic-fixture-v1',
            'outcome': outcome, 'preamble_sha256': hashlib.sha256(primer.encode('utf-8')).hexdigest(),
            'prompt_sha256': hashlib.sha256(prompt.encode('utf-8')).hexdigest(), 'prompt_tokens': 120,
            'public_ok': p_ok, 'schema_version': 1, 'swa_subkind': sub, 'target': target,
            'task_id': tid, 'temperature_milli': 0, 'unicode_scalars': len(code),
        })
    return out


class ModelAdapter:
    """Zero-dependency `https://` model adapter injectable for offline tests.

    @satisfies REQ-WS-002-015
    """

    def __init__(self, endpoint, model_id, transport=None):
        """Initialise an `https://` adapter with optional mock transport.

        @satisfies REQ-WS-002-015
        """
        if not endpoint.startswith('https://'):
            raise ValueError('endpoint must use https://')
        self.endpoint = endpoint
        self.model_id = model_id
        self.transport = transport

    def complete(self, prompt):
        """Send one prompt payload and return parsed text and token counts.

        @satisfies REQ-WS-002-015
        """
        body = json.dumps({'model': self.model_id, 'prompt': prompt, 'temperature': 0.0}).encode('utf-8')
        if self.transport is not None:
            return json.loads(self.transport(self.endpoint, body))
        req = urllib.request.Request(self.endpoint, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode('utf-8'))


def parse_cli_args(argv):
    """Parse strict closed command line flags without touching files or networks.

    @satisfies REQ-WS-002-016
    """
    modes = {'verify', 'runtime', 'score', 'live-plan', 'live-run', 'provision-ts'}
    opts = {}
    idx = 0
    while idx < len(argv):
        flag = argv[idx]
        if flag not in {'--mode', '--profile', '--out', '--transcript', '--model', '--endpoint'}:
            raise ValueError(f'unknown flag: {flag}')
        if flag in opts or idx + 1 >= len(argv):
            raise ValueError(f'invalid flag usage: {flag}')
        opts[flag] = argv[idx + 1]
        idx += 2
    mode_specs = {
        'verify': (set(), set()),
        'provision-ts': (set(), set()),
        'score': ({'--transcript'}, {'--transcript'}),
        'runtime': ({'--profile', '--out'}, {'--profile'}),
        'live-plan': ({'--out'}, set()),
        'live-run': ({'--model', '--endpoint', '--out'}, {'--model', '--endpoint', '--out'}),
    }
    mode = opts.get('--mode')
    if mode not in mode_specs:
        raise ValueError('missing or invalid --mode')
    allowed, required = mode_specs[mode]
    if ((set(opts) - {'--mode'}) - allowed) or not (required <= set(opts)):
        raise ValueError(f'invalid flags for {mode}')
    if mode == 'runtime' and opts['--profile'] not in ('ci-smoke', 'full'):
        raise ValueError('invalid --profile')
    return {'mode': mode, 'opts': opts}


def provision_typescript():
    """Download and verify pinned TypeScript 5.8.3 into the tools directory.

    @satisfies REQ-WS-002-016
    """
    lock = json.loads(Path('verification/toolchain.lock').read_text(encoding='utf-8'))['tools']['typescript']
    base = Path(verify_typescript_toolchain.__globals__['resolve_tools_dir']())
    dest = base / 'typescript' / 'lib'
    dest.mkdir(parents=True, exist_ok=True)
    tgz = base / 'typescript-5.8.3.tgz'
    with urllib.request.urlopen('https://registry.npmjs.org/typescript/-/typescript-5.8.3.tgz', timeout=30) as resp:
        tgz.write_bytes(resp.read())
    if hashlib.sha256(tgz.read_bytes()).hexdigest() != lock['tarball_sha256']:
        tgz.unlink(missing_ok=True)
        raise RuntimeError('TypeScript tarball digest mismatch')
    dest_root = dest.resolve()
    with tarfile.open(tgz, 'r:gz') as tf:
        for member in tf.getmembers():
            if not member.name.startswith('package/lib/'):
                continue
            if not member.isfile():
                tgz.unlink(missing_ok=True)
                raise RuntimeError('unsafe tar entry in TypeScript archive')
            rel_name = member.name[12:]
            if not rel_name:
                continue
            out = (dest_root / rel_name).resolve()
            if not out.is_relative_to(dest_root):
                tgz.unlink(missing_ok=True)
                raise RuntimeError('path traversal in TypeScript archive')
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(tf.extractfile(member).read())
    tgz.unlink(missing_ok=True)
    return verify_typescript_toolchain(base)


def _write_runtime_report(rep, opts, directory=Path('build/benchmarks')):
    """Write runtime JSON and the full-profile Markdown summary.

    @satisfies REQ-WS-002-016
    """
    txt = json.dumps(rep) + '\n'
    if '--out' in opts:
        Path(opts['--out']).write_text(txt, encoding='utf-8')
    if rep['profile'] == 'full':
        uname = platform.uname()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'report.json').write_text(txt, encoding='utf-8')
        lines = ['# Warspite runtime report', '', f'Profile: {rep["profile"]}',
                 f'Processor: {uname.machine or "unknown"}',
                 f'Kernel: {uname.system} {uname.release} {uname.version}', '',
                 '| Task | Target | Compile ns | Cold ns | Peak RSS kB | Batch ns/call |',
                 '| --- | --- | ---: | ---: | ---: | ---: |']
        for rec in rep['records']:
            lines.append(f'| {rec["task_id"]} | {rec["target"]} | {rec["compile_ns"]} '
                         f'| {rec["cold_start_ns"]} | {rec["peak_rss_kb"]} '
                         f'| {rec["warm_batch_per_call_ns"]} |')
        (directory / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return txt


def _run_live_trials(adapter, out_path):
    """Execute bounded live-run trial prompts and persist canonical JSON Lines.

    @satisfies REQ-WS-002-016
    """
    corpus = load_corpus()
    lines = []
    for task in corpus.tasks:
        for target in ('ws', 'js', 'ts'):
            primer = load_preamble(target)
            prompt = build_task_prompt(task.public, primer)
            resp_box = []

            def _gen(attempt, cur_prompt):
                used = prompt if attempt == 1 else cur_prompt
                resp = adapter.complete(used)
                resp_box.append((used, resp))
                return str(resp.get('text', ''))

            history = run_retry_loop(task, target, _gen, lambda _a, _c: (False, False, 'ungraded live response'))
            for step, (used_prompt, resp) in zip(history, resp_box):
                code = step['code']
                lines.append(format_trial_record({
                    'attempt': step['attempt'], 'code_sha256': hashlib.sha256(code.encode('utf-8')).hexdigest(),
                    'code_utf8_bytes': len(code.encode('utf-8')), 'compile_ok': step['compile_ok'],
                    'completion_tokens': resp.get('completion_tokens'), 'hidden_ok': False,
                    'hidden_suite_sha256': task.hidden.digest, 'lexer_tokens': count_lexer_tokens(target, code),
                    'model_id': adapter.model_id, 'outcome': 'COMPILE_REJECT',
                    'preamble_sha256': hashlib.sha256(primer.encode('utf-8')).hexdigest(),
                    'prompt_sha256': hashlib.sha256(used_prompt.encode('utf-8')).hexdigest(),
                    'prompt_tokens': resp.get('prompt_tokens'), 'public_ok': step['public_ok'],
                    'schema_version': 1, 'swa_subkind': None, 'target': target, 'task_id': task.public.task_id,
                    'temperature_milli': 0, 'unicode_scalars': len(code),
                }))
    out_path.write_text(''.join(lines), encoding='utf-8')
    return len(validate_transcript_file(out_path))


def _dispatch_mode(mode, opts, out):
    """Execute one validated command line mode and write structured output.

    @satisfies REQ-WS-002-016
    """
    if mode == 'verify':
        info = verify_typescript_toolchain()
        corpus = load_corpus()
        for task in corpus.tasks:
            for target in ('ws', 'js', 'ts'):
                build_task_prompt(task.public, load_preamble(target))
        for rec in load_fixture_transcripts():
            validate_transcript_line(format_trial_record(rec))
        _, bc_ok = run_reference_parity(corpus, ASSERTIONS, 'test_07_four_target_benchmarks')
        out.write(json.dumps({'status': 'ok', 'tasks': len(corpus.tasks), 'ts': info['version'], 'bc_vectors': bc_ok}) + '\n')
        return
    if mode == 'runtime':
        rep = measure_warm_profile(opts['--profile'])
        txt = _write_runtime_report(rep, opts)
        out.write(f'[PASS] runtime {rep["profile"]}\n{txt}')
        return
    if mode == 'score':
        out.write(json.dumps(aggregate_metrics(validate_transcript_file(opts['--transcript']), len(load_corpus().tasks))) + '\n')
        return
    if mode == 'live-plan':
        corpus = load_corpus()
        txt = '\n'.join(json.dumps({'task_id': t.public.task_id, 'target': tg, 'prompt': build_task_prompt(t.public, load_preamble(tg))})
                        for t in corpus.tasks for tg in ('ws', 'js', 'ts')) + '\n'
        if '--out' in opts:
            Path(opts['--out']).write_text(txt, encoding='utf-8')
        out.write(txt)
        return
    if mode == 'live-run':
        adapter = ModelAdapter(opts['--endpoint'], opts['--model'])
        count = _run_live_trials(adapter, Path(opts['--out']))
        out.write(json.dumps({'status': 'ok', 'model': adapter.model_id, 'records': count}) + '\n')
        return
    out.write(json.dumps(provision_typescript()) + '\n')


def run_cli_mode(argv, stdout=None, stderr=None):
    """Execute one benchmark command line mode and return exit status 0, 1, or 2.

    @satisfies REQ-WS-002-016
    """
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    try:
        parsed = parse_cli_args(argv)
    except ValueError as exc:
        err.write(f'{exc}\n')
        return 2
    try:
        _dispatch_mode(parsed['mode'], parsed['opts'], out)
        return 0
    except Exception as exc:
        err.write(f'{exc}\n')
        return 1


if __name__ == '__main__':
    raise SystemExit(run_cli_mode(sys.argv[1:]))
