"""Benchmark corpus loader, pinned TypeScript checker, and prompt isolation."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path

from benchmarks.tasks_ab import tasks_domain_ab
from benchmarks.tasks_cd import tasks_domain_cd
from benchmarks.tasks_ef import tasks_domain_e, tasks_domain_f

PRIMERS = {
    'ws': (
        'Write one pure Warspite 0.6 module exporting the requested entry function. '
        'Use explicit parameter and return types, checked int and i64 math, finite f64 '
        'with F64::near, exhaustive match, Option results, strict UTF-8 intrinsics, '
        'canonical Map keys, and explicit capability parameters.'
    ),
    'js': (
        'Write one pure ECMAScript 2022 module exporting the requested entry function. '
        'Avoid Buffer, TextEncoder, TextDecoder, Date.now, Math.random, and process. '
        'Use bigint for 64-bit values, Uint8Array for bytes, { tag, value } for variants, '
        'and throw RangeError or TypeError matching the canonical categories.'
    ),
    'ts': (
        'Write one strict TypeScript 5.8.3 ECMAScript 2022 module exporting the requested '
        'entry function. Use no Node.js or web globals, bigint for 64-bit values, '
        'Uint8Array for bytes, { tag, value } for variants, and throw RangeError or '
        'TypeError matching the canonical categories.'
    ),
}


@dataclass(frozen=True)
class PublicTaskView:
    """Public contract view allowed inside model prompts.

    @satisfies REQ-WS-002-001
    """

    task_id: str
    domain: str
    entry_fn: str
    contract: str
    vectors: tuple


@dataclass(frozen=True)
class HiddenTestSuite:
    """Sealed adversarial vectors and sentinels excluded from model prompts.

    @satisfies REQ-WS-002-001
    """

    vectors: tuple
    digest: str
    sentinels: tuple


@dataclass(frozen=True)
class TaskSpec:
    """Complete benchmark task pairing public view, hidden suite, and references.

    @satisfies REQ-WS-002-001
    """

    domain: str
    public: PublicTaskView
    hidden: HiddenTestSuite
    references: dict


@dataclass(frozen=True)
class BenchmarkCorpus:
    """Loaded twelve-task corpus container.

    @satisfies REQ-WS-002-001
    """

    tasks: tuple


def _check_disjoint(task):
    """Reject tasks whose hidden markers appear in public text or primers.

    @satisfies REQ-WS-002-001
    """
    pub_blob = json.dumps({
        'id': task.public.task_id, 'entry': task.public.entry_fn,
        'contract': task.public.contract, 'vectors': task.public.vectors,
    }, sort_keys=True, separators=(',', ':'))
    haystacks = [pub_blob, *PRIMERS.values()]
    for marker in (*task.hidden.sentinels, task.hidden.digest):
        for text in haystacks:
            if marker in text:
                raise ValueError(f'hidden sentinel collision in {task.public.task_id}: {marker}')
    for vec in task.hidden.vectors:
        line = json.dumps(vec, sort_keys=True, separators=(',', ':'))
        for text in haystacks:
            if line in text:
                raise ValueError(f'hidden vector collision in {task.public.task_id}')


def load_corpus():
    """Load and validate all twelve matched tasks across six domains.

    @satisfies REQ-WS-002-001
    """
    raw_tasks = [*tasks_domain_ab(), *tasks_domain_cd(), *tasks_domain_e(), *tasks_domain_f()]
    if len(raw_tasks) != 12:
        raise ValueError('corpus requires exactly twelve tasks')
    built = []
    for item in raw_tasks:
        pub = PublicTaskView(item['id'], item['domain'], item['entry'], item['contract'], tuple(item['public']))
        hid_tuple = tuple(item['hidden'])
        hid = HiddenTestSuite(hid_tuple, hash_hidden_suite(hid_tuple), tuple(item['sentinels']))
        task = TaskSpec(item['domain'], pub, hid, dict(item['refs']))
        _check_disjoint(task)
        built.append(task)
    return BenchmarkCorpus(tuple(built))


def resolve_tools_dir():
    """Resolve the provisioned tool directory matching verify.sh fallbacks.

    @satisfies REQ-WS-002-002
    """
    env_val = os.environ.get('VANGUARD_TOOLS_DIR')
    if env_val:
        return Path(env_val)
    local = Path('.cache/verify-tools')
    if local.exists():
        return local
    submod = Path('tools/vanguard/.cache/verify-tools')
    if submod.exists():
        return submod
    return Path('../Vanguard/.cache/verify-tools')


def hash_dts_closure(lib_dir):
    """Compute a deterministic digest across all TypeScript lib declaration files.

    @satisfies REQ-WS-002-002
    """
    files = sorted(Path(lib_dir).glob('lib.*.d.ts'), key=lambda p: p.name)
    if not files:
        raise RuntimeError(f'no TypeScript declaration libraries in {lib_dir}')
    lines = ''.join(f'{p.name}:{hashlib.sha256(p.read_bytes()).hexdigest()}\n' for p in files)
    return hashlib.sha256(lines.encode('utf-8')).hexdigest()


def verify_typescript_toolchain(tools_dir=None):
    """Verify pinned TypeScript compiler, script, and library digests.

    @satisfies REQ-WS-002-002
    """
    base = resolve_tools_dir() if tools_dir is None else Path(tools_dir)
    lock_path = Path('verification/toolchain.lock')
    entry = json.loads(lock_path.read_text(encoding='utf-8'))['tools']['typescript']
    lib_dir = base / 'typescript' / 'lib'
    ts_js = lib_dir / 'typescript.js'
    tsc_js = lib_dir / 'tsc.js'
    if not (ts_js.is_file() and tsc_js.is_file()):
        raise RuntimeError(f'TypeScript bundle missing under {lib_dir}')
    if hashlib.sha256(ts_js.read_bytes()).hexdigest() != entry['sha256']:
        raise RuntimeError('TypeScript runtime digest mismatch')
    if hashlib.sha256(tsc_js.read_bytes()).hexdigest() != entry['tsc_sha256']:
        raise RuntimeError('TypeScript tsc digest mismatch')
    if hash_dts_closure(lib_dir) != entry['lib_dts_tree_sha256']:
        raise RuntimeError('TypeScript library closure digest mismatch')
    return {'version': entry['version'], 'lib_dir': str(lib_dir.resolve()), 'sha256': entry['sha256']}


def hash_hidden_suite(vectors):
    """Return the canonical digest for a sealed hidden test vector tuple.

    @satisfies REQ-WS-002-003
    """
    blob = json.dumps(list(vectors), sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()


def load_preamble(target):
    """Return the pinned concise language primer for ws, js, or ts.

    @satisfies REQ-WS-002-003
    """
    if target not in PRIMERS:
        raise ValueError(f'unknown target primer: {target}')
    return PRIMERS[target]


def assert_no_hidden_leak(text, hidden):
    """Reject harness prompt text containing hidden sentinels, vectors, or digests.

    @satisfies REQ-WS-002-003
    """
    if hidden.digest in text:
        raise ValueError('hidden suite digest leaked into prompt')
    for sentinel in hidden.sentinels:
        if sentinel in text:
            raise ValueError(f'hidden sentinel leaked into prompt: {sentinel}')
    for vec in hidden.vectors:
        if json.dumps(vec, sort_keys=True, separators=(',', ':')) in text:
            raise ValueError('hidden vector leaked into prompt')


def build_task_prompt(public_view, primer):
    """Render an isolated initial model prompt from PublicTaskView only.

    @satisfies REQ-WS-002-003
    """
    if not isinstance(public_view, PublicTaskView):
        raise ValueError('prompt builder accepts only PublicTaskView')
    payload = {
        'task_id': public_view.task_id,
        'entry': public_view.entry_fn,
        'contract': public_view.contract,
        'public_vectors': list(public_view.vectors),
    }
    return f'{primer}\n\n{json.dumps(payload, sort_keys=True, separators=(",", ":"))}'
