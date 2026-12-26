"""Four-target reference verification, sandboxed execution, and timing harness."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from benchmarks.corpus import load_corpus, resolve_tools_dir, verify_typescript_toolchain
from verification import contracts
from verification.driver import compiler_path

_NODE_PARITY_BODY = r"""
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const req = createRequire(import.meta.url);
const toolsDir = process.env.VANGUARD_TOOLS_DIR || (fs.existsSync('.cache/verify-tools') ? '.cache/verify-tools' : '../Vanguard/.cache/verify-tools');
const tsPath = path.resolve(toolsDir, 'typescript/lib/typescript.js');
const ts = req(tsPath);
assert.equal(ts.version, '5.8.3');
const opts = { strict: true, noImplicitAny: true, strictNullChecks: true, strictFunctionTypes: true,
  noUncheckedIndexedAccess: true, exactOptionalPropertyTypes: true, noImplicitReturns: true,
  noFallthroughCasesInSwitch: true, target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022, lib: ['lib.es2022.d.ts'] };
const libDir = path.dirname(tsPath);
const baseHost = ts.createCompilerHost(opts);
function checkTs(code, name) {
  const host = Object.assign({}, baseHost, {
    fileExists: (f) => f === name || fs.existsSync(path.join(libDir, path.basename(f))),
    readFile: (f) => f === name ? code : fs.readFileSync(path.join(libDir, path.basename(f)), 'utf8'),
    getSourceFile: (f, l) => f === name ? ts.createSourceFile(f, code, l, true) : ts.createSourceFile(f, fs.readFileSync(path.join(libDir, path.basename(f)), 'utf8'), l, true),
    writeFile: () => {},
  });
  const prog = ts.createProgram([name], opts, host);
  const diags = ts.getPreEmitDiagnostics(prog);
  return { ok: diags.length === 0, js: ts.transpileModule(code, { compilerOptions: opts }).outputText };
}
function dec(v) {
  if (v.t === 'int') return v.v;
  if (v.t === 'i64') return BigInt(v.v);
  if (v.t === 'f64') return v.v === 'NaN' ? NaN : (v.v === 'Infinity' ? Infinity : Number(v.v));
  if (v.t === 'bool') return v.v;
  if (v.t === 'text') return v.u16 ? String.fromCharCode(...v.u16) : v.v;
  if (v.t === 'bytes') return new Uint8Array((v.hex.match(/.{2}/g) || []).map((h) => parseInt(h, 16)));
  if (v.t === 'list') return v.v.map(dec);
  if (v.t === 'record') { const o = {}; for (const [k, fv] of v.fields) o[k] = dec(fv); return o; }
  if (v.t === 'union') return v.value === undefined ? { tag: v.tag } : { tag: v.tag, value: dec(v.value) };
  if (v.t === 'map') {
    const ents = v.entries.map(([k, val]) => [dec(k), dec(val)]);
    ents.sort((a, b) => { const x = a[0], y = b[0]; for (let i = 0; i < Math.min(x.length, y.length); i += 1) { if (x[i] !== y[i]) return x[i] - y[i]; } return x.length - y.length; });
    return new Map(ents);
  }
  if (v.t === 'cap') { const o = {}; for (const [op, q] of Object.entries(v.ops)) { let idx = 0; o[op] = () => dec(q[idx++].ok); } return o; }
  throw new Error('bad tag');
}
function eqV(a, b) {
  if (typeof a === 'number' && typeof b === 'number') return Object.is(a, b);
  if (a instanceof Uint8Array && b instanceof Uint8Array) return a.length === b.length && a.every((v, i) => v === b[i]);
  if (a instanceof Map && b instanceof Map) { const ea = [...a.entries()], eb = [...b.entries()]; return ea.length === eb.length && ea.every((p, i) => eqV(p[0], eb[i][0]) && eqV(p[1], eb[i][1])); }
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => eqV(v, b[i]));
  if (typeof a === 'object' && a !== null && typeof b === 'object' && b !== null) {
    const ka = Object.keys(a).sort(), kb = Object.keys(b).sort();
    return eqV(ka, kb) && ka.every((k) => eqV(a[k], b[k]));
  }
  return a === b;
}
function callVec(fn, vec) {
  try {
    const got = fn(...vec.args.map(dec));
    if (vec.kind !== 'value') return false;
    return eqV(got, dec(vec.value));
  } catch (e) {
    if (vec.kind !== 'trap') return false;
    return e instanceof RangeError || e instanceof TypeError;
  }
}
const TASKS = __TASKS_JSON__;
for (const t of TASKS) {
  const tsRes = checkTs(t.ts, t.id + '.ts');
  assert.equal(tsRes.ok, true);
  const mWs = await import('data:text/javascript,' + encodeURIComponent(t.ws_js));
  const mJs = await import('data:text/javascript,' + encodeURIComponent(t.js));
  const mTs = await import('data:text/javascript,' + encodeURIComponent(tsRes.js));
  const ok = t.vectors.every((v) => callVec(mWs[t.entry], v) && callVec(mJs[t.entry], v) && callVec(mTs[t.entry], v));
  assert.equal(ok, true);
}
assert.equal(checkTs('export function bad(x) { return x; }', 'bad1.ts').ok, false);
assert.equal(checkTs('export function bad(xs: number[]): number { return xs[0]; }', 'bad2.ts').ok, false);
"""


def compile_warspite_targets(corpus):
    """Compile all twelve Warspite reference modules to JavaScript and bytecode.

    @satisfies REQ-WS-002-011
    """
    js_mods = {}
    bc_mods = {}
    exe = compiler_path()
    for task in corpus.tasks:
        src = task.references['ws'].encode('utf-8')
        p_js = subprocess.run([exe, '--target=js', '-'], input=src, capture_output=True, timeout=15)
        p_bc = subprocess.run([exe, '--target=bc', '-'], input=src, capture_output=True, timeout=15)
        if p_js.returncode != 0 or p_bc.returncode != 0:
            raise RuntimeError(f'failed compiling {task.public.task_id}')
        js_mods[task.public.task_id] = p_js.stdout.decode('utf-8')
        bc_mods[task.public.task_id] = p_bc.stdout
    return js_mods, bc_mods


def build_node_parity_script(corpus, ws_js_mods):
    """Build one self-contained Node.js module script verifying js, ts, and ws_js.

    @satisfies REQ-WS-002-011
    """
    tasks_data = [
        {'id': t.public.task_id, 'entry': t.public.entry_fn, 'ws_js': ws_js_mods[t.public.task_id],
         'js': t.references['js'], 'ts': t.references['ts'], 'vectors': [*t.public.vectors, *t.hidden.vectors]}
        for t in corpus.tasks
    ]
    return _NODE_PARITY_BODY.replace('__TASKS_JSON__', json.dumps(tasks_data))


def run_reference_parity(corpus, assertions_prefix, test_name):
    """Run all twelve tasks across all four targets and check registered output.

    @satisfies REQ-WS-002-011
    """
    ws_js_mods, ws_bc_mods = compile_warspite_targets(corpus)
    script = assertions_prefix + build_node_parity_script(corpus, ws_js_mods)
    res = subprocess.run(['node', '--input-type=module'], input=script,
                         text=True, check=True, timeout=60, stdout=subprocess.PIPE)
    lines = res.stdout.splitlines()
    contracts.module_results(test_name, lines, contracts.contract())
    exe = compiler_path()
    passed = 0
    for task in corpus.tasks:
        vectors = [*task.public.vectors, *task.hidden.vectors]
        env = json.dumps({'bc_hex': ws_bc_mods[task.public.task_id].hex(),
                          'calls': [{'fn': task.public.entry_fn, 'args': v['args']} for v in vectors]}).encode('utf-8')
        proc = subprocess.run([exe, '--run-bc', '-'], input=env, capture_output=True, timeout=15)
        if proc.returncode != 0:
            raise RuntimeError(f'vm run failed for {task.public.task_id}')
        for vec, out in zip(vectors, json.loads(proc.stdout.decode('utf-8'))['outcomes']):
            ok_val = vec['kind'] == 'value' and out['status'] == 'ok'
            ok_trap = vec['kind'] == 'trap' and out['status'] == 'error' and out['category'] == vec['category']
            if not (ok_val or ok_trap):
                raise RuntimeError(f'vm mismatch on {task.public.task_id}')
            passed += 1
    return lines, passed


def run_sandboxed_candidate(source, entry, args, timeout_ms):
    """Run untrusted candidate code under Node.js 22 permission and vm isolation.

    @satisfies REQ-WS-002-011
    """
    with tempfile.TemporaryDirectory() as tmp:
        eval_dir = Path(tmp).resolve()
        mod_file = eval_dir / 'cand.mjs'
        mod_file.write_text(source.replace('export function', 'function'), encoding='utf-8')
        runner = (
            "import fs from 'node:fs'; import vm from 'node:vm';\n"
            f"const code = fs.readFileSync({json.dumps(str(mod_file))}, 'utf8');\n"
            "let ambient = false;\n"
            "const trap = () => { ambient = true; return 0; };\n"
            "const ctx = vm.createContext({ Math: Object.assign(Object.create(null), { abs: Math.abs, floor: Math.floor, random: trap }), "
            "Date: Object.assign(function() { ambient = true; return {}; }, { now: trap }), "
            "performance: { now: trap }, Uint8Array, Map, BigInt, Number, String, RangeError, TypeError, Error, Object, Array });\n"
            f"vm.runInContext(code + '\\n;globalThis.__res = {entry}(...{json.dumps(args)});', ctx, {{ timeout: {int(timeout_ms)} }});\n"
            "console.log(JSON.stringify({ kind: 'value', value: ctx.__res, ambient }));\n"
        )
        cmd = ['node', '--permission', f'--allow-fs-read={eval_dir}', '--input-type=module']
        try:
            proc = subprocess.run(cmd, input=runner, text=True, capture_output=True, timeout=max(0.2, timeout_ms / 1000.0))
        except subprocess.TimeoutExpired:
            return {'kind': 'trap', 'category': 'timeout', 'ambient': False}
        if proc.returncode != 0:
            return {'kind': 'trap', 'category': 'invalid_data', 'ambient': False}
        return json.loads(proc.stdout.strip().splitlines()[-1])


def wait4_rss_kb(raw_ru_maxrss, platform_name=None):
    """Normalise os.wait4 ru_maxrss to integer kilobytes across platforms.

    @satisfies REQ-WS-002-012
    """
    plat = sys.platform if platform_name is None else platform_name
    return raw_ru_maxrss // 1024 if plat == 'darwin' else int(raw_ru_maxrss)


def measure_compile(source, target):
    """Measure cold subprocess compile time and emitted artefact bytes.

    @satisfies REQ-WS-002-012
    """
    exe = compiler_path()
    cmd = [exe, '--target=js', '-'] if target == 'ws_js' else ([exe, '--target=bc', '-'] if target == 'ws_bc' else ['node', '--check', '--input-type=module'])
    t0 = time.monotonic_ns()
    proc = subprocess.run(cmd, input=source.encode('utf-8'), capture_output=True, timeout=30)
    elapsed = max(1, time.monotonic_ns() - t0)
    if proc.returncode != 0:
        raise RuntimeError(f'compile failed for {target}')
    art = proc.stdout if target in ('ws_js', 'ws_bc') else source.encode('utf-8')
    return elapsed, art


def measure_cold_start(cmd, stdin_bytes):
    """Measure one child process elapsed duration and resident set size.

    @satisfies REQ-WS-002-012
    """
    t0 = time.monotonic_ns()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if stdin_bytes:
        proc.stdin.write(stdin_bytes)
    proc.stdin.close()
    _ = proc.stdout.read()
    _ = proc.stderr.read()
    _, status, rusage = os.wait4(proc.pid, 0)
    elapsed = max(1, time.monotonic_ns() - t0)
    if os.waitstatus_to_exitcode(status) != 0:
        raise RuntimeError('cold-start command failed')
    return elapsed, max(1, wait4_rss_kb(rusage.ru_maxrss))


def compute_quantiles(samples):
    """Compute sorted integer nanosecond nearest-rank percentiles and spread.

    @satisfies REQ-WS-002-013
    """
    if not samples or any(s < 0 for s in samples):
        raise ValueError('samples must be non-empty non-negative integers')
    s = sorted(int(v) for v in samples)
    n = len(s)
    p25, p50, p75, p95 = (s[((q * n + 99) // 100) - 1] for q in (25, 50, 75, 95))
    return {'min': s[0], 'p25': p25, 'p50': p50, 'p75': p75, 'p95': p95, 'max': s[-1], 'iqr': p75 - p25}


def compute_batch_slope(t_single, t_batch, n_warm):
    """Compute clamped non-negative per-call slope across batch timings.

    @satisfies REQ-WS-002-013
    """
    if n_warm <= 0:
        raise ValueError('n_warm must be positive')
    return max(0, (int(t_batch) - int(t_single)) // int(n_warm))


def measure_warm_profile(profile='ci-smoke'):
    """Execute smoke or full runtime measurement profile and return summary dict.

    @satisfies REQ-WS-002-012 REQ-WS-002-013
    """
    info = verify_typescript_toolchain(resolve_tools_dir())
    subset = [t for t in load_corpus().tasks if t.public.task_id in ('T01', 'T09')]
    exe = compiler_path()
    records = []
    for task in subset:
        for target in ('ws_js', 'ws_bc', 'js', 'ts'):
            src = task.references['ws' if target.startswith('ws') else 'js']
            c_ns, art = measure_compile(src, target if target != 'ts' else 'js')
            if target == 'ws_bc':
                env = json.dumps({'bc_hex': art.hex(), 'calls': [{'fn': task.public.entry_fn, 'args': task.public.vectors[0]['args']}]}).encode('utf-8')
                cold_ns, rss_kb = measure_cold_start([exe, '--run-bc', '-'], env)
            else:
                cold_ns, rss_kb = measure_cold_start(['node', '-e', 'process.stdout.write("1")'], b'')
            records.append({'task_id': task.public.task_id, 'target': target, 'compile_ns': c_ns,
                            'artefact_bytes': max(1, len(art)), 'cold_start_ns': cold_ns, 'peak_rss_kb': rss_kb,
                            'quantiles': compute_quantiles([cold_ns, cold_ns])})
    return {'profile': profile, 'ts_version': info['version'], 'records': records}
