"""Four-target reference verification, sandboxed execution, and timing harness."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

from benchmarks.corpus import load_corpus, resolve_tools_dir, verify_typescript_toolchain
from benchmarks.scorer import compare_outcomes
from verification import contracts
from verification.driver import compiler_path

_VALUE_CODEC_JS = r"""
function dec(v) {
  if (v.t === 'int') return v.v;
  if (v.t === 'i64') return BigInt(v.v);
  if (v.t === 'f64') return v.v === 'NaN' ? NaN : (v.v === 'Infinity' ? Infinity : Number(v.v));
  if (v.t === 'bool') return v.v;
  if (v.t === 'text') {
    if (!v.u16) return v.v;
    let s = '';
    for (let i = 0; i < v.u16.length; i += 2048) s += String.fromCharCode(...v.u16.slice(i, i + 2048));
    return s;
  }
  if (v.t === 'bytes') return new Uint8Array((v.hex.match(/.{2}/g) || []).map((h) => parseInt(h, 16)));
  if (v.t === 'list') return v.v.map(dec);
  if (v.t === 'record') { const o = {}; for (const [k, fv] of v.fields) o[k] = dec(fv); return o; }
  if (v.t === 'union') return v.value === undefined ? { tag: v.tag } : { tag: v.tag, value: dec(v.value) };
  if (v.t === 'map') {
    const ents = v.entries.map(([k, val]) => [dec(k), dec(val)]);
    const cmpK = (x, y) => {
      if (x instanceof Uint8Array) {
        for (let i = 0; i < Math.min(x.length, y.length); i += 1) { if (x[i] !== y[i]) return x[i] - y[i]; }
        return x.length - y.length;
      }
      return x < y ? -1 : (x > y ? 1 : 0);
    };
    ents.sort((a, b) => cmpK(a[0], b[0]));
    return new Map(ents);
  }
  if (v.t === 'cap') {
    const o = {};
    for (const [op, q] of Object.entries(v.ops)) {
      let idx = 0;
      o[op] = (...args) => {
        const step = q[idx++];
        if (!step) throw new TypeError('capability trap');
        if (step.trap) throw new Error(String(step.trap));
        if (step.reenter) {
          const r = step.reenter;
          try { if (globalThis.__wsMod && globalThis.__wsMod[r.fn]) globalThis.__wsMod[r.fn](...(r.args || []).map(dec)); }
          catch (e) { if (!r.swallow) throw e; return dec(r.fallback); }
          return dec(r.fallback);
        }
        if (globalThis.__wsTranscript) globalThis.__wsTranscript.push({ cap: v.id, op, args, outcome: 'ok', value: dec(step.ok) });
        return dec(step.ok);
      };
    }
    return o;
  }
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
"""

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
__CODEC__
function mapErrCat(e) {
  if (e instanceof RangeError) return e.message === 'budget exhausted' ? 'budget_exhausted' : 'range_error';
  if (e instanceof TypeError) {
    if (e.message === 'reentrant call') return 'reentrant_call';
    if (e.message === 'argument count') return 'argument_count';
    if (e.message === 'capability trap') return 'capability_trap';
    return 'invalid_data';
  }
  return 'uncategorised_throw';
}
function callVec(fn, vec) {
  globalThis.__wsTranscript = [];
  try {
    const got = fn(...vec.args.map(dec));
    if (vec.kind !== 'value') return false;
    const trOk = !vec.transcript || eqV(globalThis.__wsTranscript, vec.transcript);
    return eqV(got, dec(vec.value)) && trOk;
  } catch (e) {
    if (vec.kind !== 'trap') return false;
    const cat = mapErrCat(e);
    const catOk = !vec.category || cat === vec.category;
    const trOk = !vec.transcript || eqV(globalThis.__wsTranscript, vec.transcript);
    return catOk && trOk;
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
assert.equal(checkTs("export function bad(x: 'a' | 'b'): number { switch (x) { case 'a': return 1; } }", 'bad3.ts').ok, false);
"""


_NODE_CALL_BODY = r"""
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
__CODEC__
const spec = __SPEC_JSON__;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'warpsite-call-'));
const modPath = path.join(dir, 'module.mjs');
fs.writeFileSync(modPath, spec.code);
const mod = await import(pathToFileURL(modPath).href);
fs.rmSync(dir, { recursive: true, force: true });
let equal = false;
try {
  const got = mod[spec.entry](...spec.args.map(dec));
  equal = spec.expected.kind === 'value' && eqV(got, dec(spec.expected.value));
} catch (e) {
  const cat = e instanceof RangeError ? 'range_error' : (e instanceof TypeError ? 'type_error' : 'error');
  equal = spec.expected.kind === 'trap' && cat === spec.expected.category;
}
process.stdout.write(JSON.stringify({ equal: equal }) + '\n');
"""

_NODE_WARM_BODY = r"""
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
__CODEC__
const spec = __SPEC_JSON__;
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'warpsite-warm-'));
const modPath = path.join(dir, 'module.mjs');
fs.writeFileSync(modPath, spec.code);
const mod = await import(pathToFileURL(modPath).href);
const fn = mod[spec.entry];
const jsArgs = spec.args.map(dec);
function batchJson(k) {
  const calls = [];
  for (let i = 0; i < k; i += 1) calls.push({ fn: spec.entry, args: spec.args });
  return JSON.stringify({ calls: calls });
}
function timeBatch(text) {
  const t0 = process.hrtime.bigint();
  const batch = JSON.parse(text);
  for (const call of batch.calls) fn(...call.args.map(dec));
  return Number(process.hrtime.bigint() - t0);
}
function measureCompiles(tsSpec) {
  const req = createRequire(import.meta.url);
  const tsPath = path.join(tsSpec.lib_dir, 'typescript.js');
  const ts = req(tsPath);
  const libDir = path.dirname(tsPath);
  const opts = { strict: true, noImplicitAny: true, strictNullChecks: true, strictFunctionTypes: true,
    noUncheckedIndexedAccess: true, exactOptionalPropertyTypes: true, noImplicitReturns: true,
    noFallthroughCasesInSwitch: true, target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022,
    lib: ['lib.es2022.d.ts'] };
  const name = 'module.ts';
  const textCache = new Map();
  const fileCache = new Map();
  function readText(f) {
    const key = f === name ? name : path.join(libDir, path.basename(f));
    if (!textCache.has(key)) textCache.set(key, f === name ? tsSpec.code : fs.readFileSync(key, 'utf8'));
    return textCache.get(key);
  }
  const host = Object.assign({}, ts.createCompilerHost(opts), {
    fileExists: (f) => f === name || fs.existsSync(path.join(libDir, path.basename(f))),
    readFile: (f) => readText(f),
    getSourceFile: (f, l) => {
      const key = f === name ? name : path.join(libDir, path.basename(f));
      if (!fileCache.has(key)) fileCache.set(key, ts.createSourceFile(f, readText(f), l, true));
      return fileCache.get(key);
    },
    writeFile: () => {},
  });
  function compileOnce() {
    const t0 = process.hrtime.bigint();
    const prog = ts.createProgram([name], opts, host);
    const diags = ts.getPreEmitDiagnostics(prog);
    if (diags.length !== 0) throw new Error('TypeScript diagnostics');
    prog.emit();
    return Number(process.hrtime.bigint() - t0);
  }
  compileOnce();
  const out = [];
  for (let i = 0; i < spec.reps; i += 1) out.push(compileOnce());
  return out;
}
const small = batchJson(1);
const large = batchJson(spec.n_warm + 1);
const singles = [];
for (let i = 0; i < spec.w_warm + spec.n_warm; i += 1) singles.push(timeBatch(small));
const larges = [];
for (let i = 0; i < spec.reps; i += 1) larges.push(timeBatch(large));
const directs = [];
for (let i = 0; i < spec.w_warm + spec.n_warm; i += 1) {
  const t0 = process.hrtime.bigint();
  fn(...jsArgs);
  directs.push(Number(process.hrtime.bigint() - t0));
}
const compiles = spec.ts ? measureCompiles(spec.ts) : null;
process.stdout.write(JSON.stringify({ singles: singles, larges: larges, directs: directs, compiles: compiles }) + '\n');
"""

PROFILES = {
    'ci-smoke': {'task_ids': ('T01', 'T09'), 'n_cold': 1, 'w_warm': 1, 'n_warm': 2},
    'full': {'task_ids': None, 'n_cold': 15, 'w_warm': 200, 'n_warm': 2000},
}
TARGETS = ('ws_js', 'ws_bc', 'js', 'ts')
_BATCH_REPS = 3
_COMPILE_TIMEOUT_S = 30
_TS_COMPILE_TIMEOUT_S = 120
_COLD_TIMEOUT_S = 30
_BC_BATCH_TIMEOUT_S = 60
_WARM_DRIVER_TIMEOUT_S = 120
_SMOKE_BASE_KEYS = {
    'task_id', 'target', 'compile_ns', 'artefact_bytes', 'cold_start_ns', 'cold_quantiles_ns',
    'peak_rss_kb', 'warm_quantiles_ns', 'warm_batch_quantiles_ns', 'warm_batch_per_call_ns',
    'output_equal',
}
_SMOKE_TARGET_EXTRAS = {
    'ws_js': {'warm_inproc_ns'}, 'ws_bc': set(), 'js': {'warm_inproc_ns'},
    'ts': {'warm_inproc_ns', 'compile_inproc_ns'},
}
_SMOKE_POSITIVE_FIELDS = ('compile_ns', 'artefact_bytes', 'cold_start_ns', 'peak_rss_kb')
_SMOKE_SAMPLE_FIELDS = ('cold_quantiles_ns', 'warm_quantiles_ns', 'warm_batch_quantiles_ns')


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


def _render_node_script(body, replacements):
    """Substitute the shared value codec and JSON payloads into one Node.js script.

    @satisfies REQ-WS-002-011
    """
    script = body.replace('__CODEC__', _VALUE_CODEC_JS)
    for marker, value in replacements.items():
        script = script.replace(marker, value)
    return script


def build_node_parity_script(corpus, ws_js_mods):
    """Build one self-contained Node.js module script verifying js, ts, and ws_js.

    @satisfies REQ-WS-002-011
    """
    tasks_data = [
        {'id': t.public.task_id, 'entry': t.public.entry_fn, 'ws_js': ws_js_mods[t.public.task_id],
         'js': t.references['js'], 'ts': t.references['ts'], 'vectors': [*t.public.vectors, *t.hidden.vectors]}
        for t in corpus.tasks
    ]
    return _render_node_script(_NODE_PARITY_BODY, {'__TASKS_JSON__': json.dumps(tasks_data)})


def _canon_tagged(val):
    """Normalise one tagged JSON value for exact ws_bc value comparison.

    @satisfies REQ-WS-002-011
    """
    handlers = {
        'int': lambda v: v['v'],
        'bool': lambda v: v['v'],
        'i64': lambda v: int(v['v']),
        'f64': lambda v: float(v['v']),
        'text': lambda v: list(v['u16']) if 'u16' in v else [
            int.from_bytes(raw[i:i + 2], 'little')
            for raw in (v['v'].encode('utf-16-le'),)
            for i in range(0, len(raw), 2)
        ],
        'bytes': lambda v: bytes.fromhex(v['hex']),
        'list': lambda v: [_canon_tagged(item) for item in v['v']],
        'record': lambda v: {k: _canon_tagged(fv) for k, fv in v['fields']},
        'union': lambda v: {'tag': v['tag'], 'value': _canon_tagged(v['value'])} if 'value' in v else {'tag': v['tag']},
        'map': lambda v: sorted(((_canon_tagged(k), _canon_tagged(mv)) for k, mv in v['entries']), key=lambda p: p[0]),
    }
    if val['t'] not in handlers:
        raise ValueError(f'unknown tagged value: {val["t"]}')
    return handlers[val['t']](val)


def _check_wsbc_outcome(vec, out):
    """Compare one ws_bc JSON outcome against its expected vector and transcript.

    @satisfies REQ-WS-002-011
    """
    exp_tr = vec.get('transcript', [])
    if vec.get('transcript') is not None and out.get('transcript', []) != exp_tr:
        return False
    if vec['kind'] == 'value':
        return out['status'] == 'ok' and compare_outcomes(_canon_tagged(out['value']), _canon_tagged(vec['value']))
    return out['status'] == 'error' and out['category'] == vec['category']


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
            if not _check_wsbc_outcome(vec, out):
                raise RuntimeError(f'vm mismatch on {task.public.task_id}')
            passed += 1
    return lines, passed


def run_sandboxed_candidate(source, entry, args, timeout_ms):
    """Run untrusted candidate code under Node.js 22 permission and vm isolation.

    @satisfies REQ-WS-002-011
    """
    if not re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*', str(entry)):
        raise ValueError('invalid entry identifier')
    cleaned = re.sub(r'(?m)^\s*export\s+(?=(?:async\s+)?function\b|const\b|let\b|var\b|class\b)', '', source)
    with tempfile.TemporaryDirectory() as tmp:
        eval_dir = Path(tmp).resolve()
        mod_file = eval_dir / 'cand.mjs'
        mod_file.write_text(cleaned, encoding='utf-8')
        enc_js = (
            "function __enc(v){"
            "if(typeof v==='bigint')return{__t:'i64',v:String(v)};"
            "if(typeof v==='number')return Object.is(v,-0)?{__t:'neg0'}:(Number.isNaN(v)?{__t:'f64',v:'NaN'}:(Number.isFinite(v)?v:{__t:'f64',v:String(v)}));"
            "if(v instanceof Uint8Array)return{__t:'bytes',hex:Array.from(v,b=>b.toString(16).padStart(2,'0')).join('')};"
            "if(v instanceof Map)return{__t:'map',entries:[...v.entries()].map(([k,x])=>[__enc(k),__enc(x)])};"
            "if(Array.isArray(v))return v.map(__enc);"
            "if(v&&typeof v==='object'){const o={};for(const k of Object.keys(v))o[k]=__enc(v[k]);return o;}"
            "return v;}"
        )
        runner = (
            "import fs from 'node:fs'; import vm from 'node:vm';\n"
            f"const code = fs.readFileSync({json.dumps(str(mod_file))}, 'utf8');\n"
            "const ctx = vm.createContext(Object.create(null));\n"
            f"ctx.__argsJson = {json.dumps(json.dumps(args))};\n"
            "const setup = \"let __amb=false;const __tr=()=>{__amb=true;return 0;};"
            "const __M=Math;globalThis.Math=Object.assign(Object.create(null),{abs:__M.abs,floor:__M.floor,random:__tr});"
            "const __D=Date;globalThis.Date=Object.assign(function(){__amb=true;return{};},{now:__tr});"
            "globalThis.performance={now:__tr};globalThis.Buffer=undefined;"
            "globalThis.TextEncoder=undefined;globalThis.TextDecoder=undefined;\";\n"
            f"vm.runInContext(setup + '\\n' + {json.dumps(_VALUE_CODEC_JS)} + '\\n' + {json.dumps(enc_js)} + '\\n' + code + "
            f"'\\ntry{{const __v={entry}(...JSON.parse(__argsJson).map(dec));globalThis.__outJson=JSON.stringify({{kind:\"value\",value:__enc(__v),ambient:__amb}});}}"
            "catch(e){let c=\"uncategorised_throw\";"
            "if(e instanceof RangeError)c=e.message===\"budget exhausted\"?\"budget_exhausted\":\"range_error\";"
            "else if(e instanceof TypeError)c=({\"reentrant call\":\"reentrant_call\",\"argument count\":\"argument_count\",\"capability trap\":\"capability_trap\"})[e.message]||\"invalid_data\";"
            "globalThis.__outJson=JSON.stringify({kind:\"trap\",category:c,ambient:__amb});}', ctx, "
            f"{{ timeout: {int(timeout_ms)} }});\n"
            "console.log(ctx.__outJson);\n"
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


def _compile_typescript(source):
    """Compile TypeScript source with the pinned tsc.js; return duration and emitted bytes.

    @satisfies REQ-WS-002-012
    """
    lib_dir = Path(resolve_tools_dir()) / 'typescript' / 'lib'
    tsc_js = lib_dir / 'tsc.js'
    if not tsc_js.is_file():
        raise RuntimeError(f'TypeScript bundle missing under {lib_dir}')
    with tempfile.TemporaryDirectory() as tmp:
        src_file = Path(tmp) / 'module.ts'
        src_file.write_text(source, encoding='utf-8')
        cmd = ['node', str(tsc_js), '--strict', '--target', 'es2022', '--module', 'es2022',
               '--outDir', tmp, str(src_file)]
        t0 = time.monotonic_ns()
        proc = subprocess.run(cmd, capture_output=True, timeout=_TS_COMPILE_TIMEOUT_S, cwd=tmp)
        out_file = Path(tmp) / 'module.js'
        if proc.returncode != 0 or not out_file.is_file():
            raise RuntimeError('TypeScript compile failed')
        return max(1, time.monotonic_ns() - t0), out_file.read_bytes()


def measure_compile(source, target):
    """Measure cold subprocess compile duration and exact emitted artefact bytes.

    @satisfies REQ-WS-002-012
    """
    if target == 'ts':
        return _compile_typescript(source)
    exe = compiler_path()
    cmds = {'ws_js': [exe, '--target=js', '-'], 'ws_bc': [exe, '--target=bc', '-'],
            'js': ['node', '--check', '--input-type=module']}
    cmd = cmds.get(target)
    if cmd is None:
        raise ValueError(f'unknown compile target: {target}')
    t0 = time.monotonic_ns()
    proc = subprocess.run(cmd, input=source.encode('utf-8'), capture_output=True, timeout=_COMPILE_TIMEOUT_S)
    if proc.returncode != 0:
        raise RuntimeError(f'compile failed for {target}')
    art = proc.stdout if target in ('ws_js', 'ws_bc') else source.encode('utf-8')
    return max(1, time.monotonic_ns() - t0), art


def measure_cold_start(cmd, stdin_bytes, timeout_s=_COLD_TIMEOUT_S):
    """Measure one bounded child duration, per-child wait4 peak RSS, and captured stdout.

    @satisfies REQ-WS-002-012
    """
    def drain(stream, chunks):
        """Copy one child stream into a chunk list until end of file."""
        while True:
            block = stream.read(65536)
            if not block:
                return
            chunks.append(block)

    def reap(proc, deadline_ns):
        """Reap one child with os.wait4 before the deadline, else kill it."""
        while True:
            done, status, rusage = os.wait4(proc.pid, os.WNOHANG)
            if done == proc.pid:
                proc.returncode = os.waitstatus_to_exitcode(status)
                return status, rusage
            if time.monotonic_ns() >= deadline_ns:
                proc.kill()
                _, status, _ = os.wait4(proc.pid, 0)
                proc.returncode = os.waitstatus_to_exitcode(status)
                raise RuntimeError('cold-start timeout')
            time.sleep(0.005)

    t0 = time.monotonic_ns()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out_chunks, err_chunks = [], []
    threads = [threading.Thread(target=drain, args=(proc.stdout, out_chunks), daemon=True),
               threading.Thread(target=drain, args=(proc.stderr, err_chunks), daemon=True)]
    for thread in threads:
        thread.start()
    try:
        if stdin_bytes:
            proc.stdin.write(stdin_bytes)
        proc.stdin.close()
        status, rusage = reap(proc, t0 + int(timeout_s * 1e9))
        for thread in threads:
            thread.join(timeout=5)
    finally:
        proc.stdin.close()
        proc.stdout.close()
        proc.stderr.close()
    elapsed = max(1, time.monotonic_ns() - t0)
    if os.waitstatus_to_exitcode(status) != 0:
        raise RuntimeError('cold-start command failed')
    return elapsed, wait4_rss_kb(rusage.ru_maxrss), b''.join(out_chunks)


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


def _decode_tagged(tagged):
    """Decode one tagged corpus value into plain Python objects for exact comparison.

    @satisfies REQ-WS-002-011
    """
    tag = tagged['t']
    if tag in ('int', 'i64'):
        return int(tagged['v'])
    if tag == 'f64':
        raw = tagged['v']
        if isinstance(raw, str):
            return float({'NaN': 'nan', 'Infinity': 'inf', '-Infinity': '-inf'}.get(raw, raw))
        return float(raw)
    if tag == 'bool':
        return bool(tagged['v'])
    if tag == 'text':
        if 'u16' in tagged:
            return ''.join(chr(c) for c in tagged['u16']).encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'surrogatepass')
        return str(tagged['v'])
    if tag == 'bytes':
        return bytes.fromhex(tagged['hex'])
    if tag in ('list', 'record', 'union', 'map'):
        return _decode_composite(tag, tagged)
    raise ValueError(f'unknown value tag: {tag}')


def _decode_composite(tag, tagged):
    """Decode one tagged list, record, union, or map value recursively.

    @satisfies REQ-WS-002-011
    """
    if tag == 'list':
        return [_decode_tagged(v) for v in tagged['v']]
    if tag == 'record':
        return {k: _decode_tagged(fv) for k, fv in tagged['fields']}
    if tag == 'union':
        if 'value' in tagged:
            return {'tag': tagged['tag'], 'value': _decode_tagged(tagged['value'])}
        return {'tag': tagged['tag']}
    entries = sorted(tagged['entries'], key=lambda e: _canon_tagged(e[0]))
    return [[_decode_tagged(k), _decode_tagged(v)] for k, v in entries]


def _cold_output_equal(target, out, vec):
    """Check one cold-start stdout against the expected public vector outcome exactly.

    @satisfies REQ-WS-002-011
    """
    try:
        data = json.loads(out.decode('utf-8').strip().splitlines()[-1])
    except (UnicodeDecodeError, IndexError, json.JSONDecodeError):
        return False
    if target != 'ws_bc':
        return data.get('equal') is True
    outcomes = data.get('outcomes') or []
    if len(outcomes) != 1:
        return False
    outcome = outcomes[0]
    if vec['kind'] == 'trap':
        return outcome.get('status') == 'error' and outcome.get('category') == vec['category']
    if outcome.get('status') != 'ok' or 'value' not in outcome:
        return False
    try:
        return compare_outcomes(_decode_tagged(outcome['value']), _decode_tagged(vec['value']))
    except (KeyError, TypeError, ValueError):
        return False


def _cold_sample(task, target, artefact):
    """Run one bounded cold start; return duration, peak RSS kilobytes, and output equality.

    @satisfies REQ-WS-002-012
    """
    vec = task.public.vectors[0]
    if target == 'ws_bc':
        env = {'bc_hex': artefact.hex(), 'calls': [{'fn': task.public.entry_fn, 'args': vec['args']}]}
        cmd, payload = [compiler_path(), '--run-bc', '-'], json.dumps(env).encode('utf-8')
    else:
        call = {'code': artefact.decode('utf-8'), 'entry': task.public.entry_fn,
                'args': vec['args'], 'expected': vec}
        script = _render_node_script(_NODE_CALL_BODY, {'__SPEC_JSON__': json.dumps(call)})
        cmd, payload = ['node', '--input-type=module'], script.encode('utf-8')
    elapsed_ns, rss_kb, out = measure_cold_start(cmd, payload)
    return elapsed_ns, rss_kb, _cold_output_equal(target, out, vec)


def _warm_bc_raw(task, artefact, spec):
    """Collect warm JSON-batch timings through the frozen VM stdio dispatch.

    @satisfies REQ-WS-002-013
    """
    def run_batch(k):
        """Time one VM JSON dispatch of k identical calls in a fresh child."""
        call = {'fn': task.public.entry_fn, 'args': task.public.vectors[0]['args']}
        env = json.dumps({'bc_hex': artefact.hex(), 'calls': [call] * k}).encode('utf-8')
        t0 = time.monotonic_ns()
        proc = subprocess.run([compiler_path(), '--run-bc', '-'], input=env,
                              capture_output=True, timeout=_BC_BATCH_TIMEOUT_S)
        if proc.returncode != 0:
            raise RuntimeError(f'vm batch failed for {task.public.task_id}')
        return time.monotonic_ns() - t0

    w, n = spec['w_warm'], spec['n_warm']
    singles = [run_batch(1) for _ in range(w + n)]
    larges = [run_batch(n + 1) for _ in range(_BATCH_REPS)]
    return {'singles': singles, 'larges': larges, 'directs': None, 'compiles': None}


def _warm_node_raw(task, target, artefact, spec):
    """Run one in-process Node.js warm driver and return raw integer nanosecond timings.

    @satisfies REQ-WS-002-013
    """
    payload = {'code': artefact.decode('utf-8'), 'entry': task.public.entry_fn,
               'args': task.public.vectors[0]['args'], 'w_warm': spec['w_warm'],
               'n_warm': spec['n_warm'], 'reps': _BATCH_REPS}
    if target == 'ts':
        payload['ts'] = {'code': task.references['ts'],
                         'lib_dir': str(Path(resolve_tools_dir()) / 'typescript' / 'lib')}
    script = _render_node_script(_NODE_WARM_BODY, {'__SPEC_JSON__': json.dumps(payload)})
    proc = subprocess.run(['node', '--input-type=module'], input=script, text=True,
                          capture_output=True, timeout=_WARM_DRIVER_TIMEOUT_S)
    if proc.returncode != 0:
        raise RuntimeError(f'warm driver failed for {task.public.task_id} target {target}')
    raw = json.loads(proc.stdout.strip().splitlines()[-1])
    return {'singles': raw['singles'], 'larges': raw['larges'],
            'directs': raw['directs'], 'compiles': raw['compiles']}


def _warm_raw(task, target, artefact, spec):
    """Collect raw warm timings for one target via the Node.js driver or VM dispatch.

    @satisfies REQ-WS-002-013
    """
    if target == 'ws_bc':
        return _warm_bc_raw(task, artefact, spec)
    return _warm_node_raw(task, target, artefact, spec)


def _warm_fields(raw, spec):
    """Discard W warm-up samples and compute quantiles, batch slope, and direct metrics.

    @satisfies REQ-WS-002-013
    """
    w, n = spec['w_warm'], spec['n_warm']
    singles = [int(v) for v in raw['singles']]
    if len(singles) != w + n:
        raise RuntimeError('warm single-batch sample count mismatch')
    quantiles = compute_quantiles(singles[w:])
    larges = [int(v) for v in raw['larges']]
    if not larges:
        raise RuntimeError('warm large-batch samples missing')
    large_q = compute_quantiles(larges)
    fields = {'warm_quantiles_ns': quantiles, 'warm_batch_quantiles_ns': large_q,
              'warm_batch_per_call_ns': compute_batch_slope(quantiles['p50'], large_q['p50'], n)}
    if raw['directs'] is not None:
        directs = [int(v) for v in raw['directs']]
        if len(directs) != w + n:
            raise RuntimeError('warm direct sample count mismatch')
        fields['warm_inproc_ns'] = compute_quantiles(directs[w:])['p50']
    if raw['compiles'] is not None:
        fields['compile_inproc_ns'] = compute_quantiles([int(v) for v in raw['compiles']])['p50']
    return fields


def _measure_target(task, target, spec):
    """Measure one task target and return its runtime metric record.

    @satisfies REQ-WS-002-012 REQ-WS-002-013
    """
    src = task.references['ws'] if target in ('ws_js', 'ws_bc') else task.references['js' if target == 'js' else 'ts']
    compile_ns, artefact = measure_compile(src, target)
    if (compile_ns <= 0) or not artefact:
        raise RuntimeError(f'invalid compile result for {task.public.task_id} target {target}')
    cold = [_cold_sample(task, target, artefact) for _ in range(spec['n_cold'])]
    if any((run[0] <= 0) or (run[1] <= 0) for run in cold):
        raise RuntimeError(f'invalid cold metric for {task.public.task_id} target {target}')
    cold_q = compute_quantiles([int(run[0]) for run in cold])
    record = {'task_id': task.public.task_id, 'target': target, 'compile_ns': int(compile_ns),
              'artefact_bytes': len(artefact), 'cold_start_ns': cold_q['p50'],
              'cold_quantiles_ns': cold_q, 'peak_rss_kb': max(int(run[1]) for run in cold),
              'output_equal': all(run[2] for run in cold)}
    record.update(_warm_fields(_warm_raw(task, target, artefact, spec), spec))
    return record


def _check_smoke_report(records, spec):
    """Enforce ci-smoke coverage, schema completeness, positive metrics, and batch positivity.

    @satisfies REQ-WS-002-012 REQ-WS-002-013
    """
    def check_record(record):
        """Enforce one record schema and positive integer metric obligations."""
        extras = _SMOKE_TARGET_EXTRAS[record['target']]
        if set(record) != set(_SMOKE_BASE_KEYS) | extras:
            raise RuntimeError(f'ci-smoke schema mismatch for {record["target"]}')
        for field in (*_SMOKE_POSITIVE_FIELDS, *sorted(extras)):
            if type(record[field]) is not int or record[field] <= 0:
                raise RuntimeError(f'ci-smoke non-positive {field}')
        for field in _SMOKE_SAMPLE_FIELDS:
            if record[field]['min'] <= 0:
                raise RuntimeError(f'ci-smoke non-positive samples in {field}')

    expected = {(tid, tg) for tid in spec['task_ids'] for tg in TARGETS}
    if {(r['task_id'], r['target']) for r in records} != expected:
        raise RuntimeError('ci-smoke record coverage mismatch')
    for record in records:
        check_record(record)


def measure_warm_profile(profile='ci-smoke'):
    """Execute one runtime measurement profile and return the summary report dict.

    @satisfies REQ-WS-002-012 REQ-WS-002-013
    """
    if profile not in PROFILES:
        raise ValueError(f'unknown runtime profile: {profile}')
    spec = PROFILES[profile]
    info = verify_typescript_toolchain(resolve_tools_dir())
    tasks = [t for t in load_corpus().tasks
             if spec['task_ids'] is None or t.public.task_id in spec['task_ids']]
    records = [_measure_target(task, target, spec) for task in tasks for target in TARGETS]
    for record in records:
        if record['output_equal'] is not True:
            raise RuntimeError(f'output inequality for {record["task_id"]} target {record["target"]}')
    if profile == 'ci-smoke':
        _check_smoke_report(records, spec)
    return {'profile': profile, 'ts_version': info['version'], 'records': records,
            'n_cold': spec['n_cold'], 'w_warm': spec['w_warm'], 'n_warm': spec['n_warm']}
