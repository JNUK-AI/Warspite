// REQ-HIST-001..005. Compile the actual profile against a single-use memory grant.
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';

const js = execFileSync(process.argv[2], ['examples/history.ws'], {encoding: 'utf8'});
const app = await import('data:text/javascript,' + encodeURIComponent(js));
const encode = text => new TextEncoder().encode(text);
// VG-01 inputs.json, case single, byte for byte.
const single = encode('{"observation_id":"OBS-1","escapes_total":3,"escapes_prevented":2}');
const root = {source: '.', build: '', config: '', history: ''};
const denied = {tag: 'Denied'};
const limit = {tag: 'Limit'};

function snapshot(grant, entries, calls) {
    let opened = false;
    let names;
    let files;
    return {
        open(request) {
            calls.push(request);
            names = undefined;
            if (opened) return denied;
            opened = true;
            if (!Object.keys(root).every(key => request[key] === grant[key])) return denied;
            const listed = Object.keys(entries ?? {}).filter(n => !n.includes('/') && n.endsWith('.json'));
            if (listed.length > 256 || listed.some(n => n.length > 4096)) return limit;
            names = listed.sort((a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b)));
            files = names.map(name => {
                const value = entries[name];
                if (value instanceof Uint8Array) return value.length > 1048576 ? limit : value.slice();
                return value;
            });
            return {tag: 'Names', value: [...names]};
        },
        read(index) {
            calls.push(index);
            if (!names || !Number.isInteger(index) || index < 0 || index >= names.length) return denied;
            const bytes = files[index];
            if (bytes === null) return denied;
            if (bytes instanceof Error) return {tag: 'Fault'};
            if (bytes === limit) return limit;
            return {tag: 'Data', value: bytes.slice()};
        }
    };
}

// Exhaust the Boolean abstraction of a single read. A missing permission check
// must produce a counterexample, and a permitted read must reach Data.
let witnesses = 0;
let mutants = 0;
for (let mask = 0; mask < 16; ++mask) {
    const [opened, granted, valid, allowed] = [1, 2, 4, 8].map(bit => Boolean(mask & bit));
    const host = snapshot(root, {'0.json': allowed ? single : null}, []);
    if (opened) host.open(granted ? root : {...root, source: '..'});
    const got = host.read(valid ? 0 : -1);
    const eligible = opened && granted && valid;
    assert.deepEqual(got, eligible && allowed ? {tag: 'Data', value: single} : denied);
    if (got.tag === 'Data') ++witnesses;
    if (eligible && got.tag !== 'Data') ++mutants;
}
assert.equal(witnesses, 1);
assert.equal(mutants, 1);
const once = snapshot(root, {'0.json': single}, []);
once.open(root);
assert.deepEqual(once.read(1), denied);
assert.deepEqual(once.open(root), denied);
assert.deepEqual(once.read(0), denied);

const changing = {'x.json': single.slice()};
const stable = snapshot(root, changing, []);
stable.open(root);
changing['x.json'].fill(0);
stable.read(0).value.fill(0);
assert.deepEqual(stable.read(0).value, single);

// Memory-only launcher. Never write test output to the process streams.
function launch(args, host, streams) {
    const reply = args.some(value => value.includes('\0'))
        ? {status: 2, line: '[FAIL] usage\n'} : app.probe(args, host);
    streams[reply.status === 0 ? 'stdout' : 'stderr'] = encode(reply.line);
    return reply.status;
}

let checks = 0;
function check(args, entries, status, message, expected, grant = root) {
    const calls = [];
    const streams = {};
    assert.equal(launch(args, snapshot(grant, entries, calls), streams), status);
    assert.deepEqual(calls, expected);
    const line = status ? '[FAIL] ' + message + '\n' : '[PASS] history readable\n';
    assert.deepEqual(streams, status ? {stderr: encode(line)} : {stdout: encode(line)});
    ++checks;
}

for (const bad of [[], [''], ['a\0b'], ['--help'], ['.', '-x'], ['.', 'b', 'c'], ['.', '--config'],
    ['.', '--history-dir'], ['.', '--history-dir', ''], ['.', '--config', '--history-dir'],
    ['.', '--config', 'a', '--config', 'b'], ['.', '--history-dir', 'a', '--config', 'b'],
    ['.', '--history-dir', 'a', '--history-dir', 'b'], ['x'.repeat(4097)], ['\ud800']]) {
    check(bad, null, 2, 'usage', []);
}
for (const field of Object.keys(root)) {
    check(['.'], null, 1, 'denied', [root], {...root, [field]: 'other'});
}
check(['.', '--history-dir', '../outside'], {}, 1, 'denied', [{...root, history: '../outside'}]);
const full = {source: '.', build: 'b', config: 'c', history: 'h'};
check(['.', 'b', '--config', 'c', '--history-dir', 'h'], null, 0, '', [full], full);
const boundary = {...root, source: 'x'.repeat(4096)};
check([boundary.source], {}, 0, '', [boundary], boundary);
check(['.'], {}, 0, '', [root]);
check(['.'], {'0.json': single, 'skip.txt': null, 'd/file.json': null}, 0, '', [root, 0]);
check(['.'], {'z.json': single, 'a.json': null}, 1, 'denied', [root, 0]);
check(['.'], {'z.json': null, '.a.json': encode('⚓')}, 1, 'denied', [root, 0, 1]);
check(['.'], {'x.json': new Error()}, 1, 'input', [root, 0]);
check(['.'], {'x.json': new Uint8Array([0xc0, 0x80])}, 1, 'encoding', [root, 0]);
check(['.'], {'x.json': new Uint8Array(1048577)}, 1, 'limit', [root, 0]);
check(['.'], Object.fromEntries(Array.from({length: 257}, (_, i) => [i+'.json', single])), 1, 'limit', [root]);

// REQ-HIST-006 and REQ-HIST-007. The same compiled application calls the Linux host.
import * as fs from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runHistory, historyCodec} from '../examples/history-host.mjs';
const corpus = JSON.parse(fs.readFileSync(new URL('history/inputs.json', import.meta.url)));
const dir = fs.mkdtempSync(join(tmpdir(), 'warspite-history-'));
const path = name => join(dir, name);
const grant = {...root, history: dir};
const args = ['.', '--history-dir', dir];
const ok = '[PASS] history readable\n';

function invoke(entry, authority, argv, status, line) {
    const writes = [];
    assert.equal(runHistory(entry, authority, argv, (fd, data) => {
        writes.push([fd, data.toString()]);
        return data.length;
    }), status);
    assert.deepEqual(writes, [[status ? 2 : 1, line]]);
    ++checks;
}

function live(host) {
    assert.deepEqual(host.read(0), denied);
    assert.deepEqual(host.open(grant), {tag:'Names', value:['.a.json','z.json']});
    assert.deepEqual(host.read(-1), denied);
    assert.deepEqual(host.read(2), denied);
    fs.writeFileSync(path('z.json'), 'changed');
    host.read(1).value.fill(0);
    assert.deepEqual(host.read(1), {tag:'Data', value:single});
    assert.deepEqual(host.open(grant), denied);
    assert.deepEqual(host.read(0), denied);
}

try {
    fs.writeFileSync(path('z.json'), single);
    fs.writeFileSync(path('.a.json'), '{}');
    fs.writeFileSync(path('bad.JSON'), Buffer.from([255]));
    fs.mkdirSync(path('nested.json'));
    fs.writeFileSync(path('nested.json/x.json'), Buffer.from([255]));
    let expired;
    invoke((_, host) => {
        live(host);
        return {status:0, line:ok};
    }, grant, args, 0, ok);
    for (let i = 0; i < 2; ++i) {
        invoke(app.probe, grant, [], 2, '[FAIL] usage\n');
        invoke(app.probe, undefined, args, 1, '[FAIL] denied\n');
        for (const key of Object.keys(grant))
            invoke(app.probe, {...grant,[key]:'other'}, args, 1, '[FAIL] denied\n');
        invoke((argv, host) => {
            expired = host;
            return app.probe(argv, host);
        }, grant, args, 0, ok);
        assert.deepEqual(expired.read(0), denied);
        invoke((_, host) => {
            expired = host;
            host.open(grant);
            throw new Error('private data');
        }, grant, args, 1, '[FAIL] input\n');
        assert.deepEqual(expired.read(0), denied);
        fs.symlinkSync('z.json', path('link.json'));
        invoke(app.probe, grant, args, 1, '[FAIL] denied\n');
        fs.unlinkSync(path('link.json'));
        fs.writeFileSync(path('z.json'), Buffer.from([255]));
        invoke(app.probe, grant, args, 1, '[FAIL] encoding\n');
        fs.truncateSync(path('z.json'), 1048577);
        invoke(app.probe, grant, args, 1, '[FAIL] limit\n');
        fs.writeFileSync(path('z.json'), single);
    }
    fs.symlinkSync(dir, path('alias'));
    for (const history of [path('alias'), path('alias/sub'), dir + '/../other'])
        invoke(app.probe, {...grant,history}, ['.', '--history-dir',history], 1, '[FAIL] denied\n');
    invoke(app.probe, {...grant,history:path('z.json')}, ['.', '--history-dir',path('z.json')], 0, ok);
    invoke(app.probe, {...grant,config:'checked'}, ['.', '--config','checked','--history-dir',dir], 0, ok);
    invoke(app.probe, grant, ['.', '--config','unknown','--history-dir',dir], 1, '[FAIL] denied\n');
    fs.writeFileSync(path('z.json'), new Uint8Array(65537));
    invoke(app.probe, grant, args, 1, '[FAIL] limit\n');
    fs.writeFileSync(path('z.json'), single);
    let attempts = 0;
    assert.equal(runHistory(app.probe, grant, args, () => ++attempts), 1);
    assert.equal(attempts, 1);
    assert.equal(runHistory(app.probe, grant, args, () => { throw new Error(); }), 1);
    fs.mkdirSync(path('build/verification/history'), {recursive:true});
    fs.writeFileSync(path('build/verification/history/bad.json'), Buffer.from([255]));
    invoke(app.probe, {...root,source:dir}, [dir], 1, '[FAIL] encoding\n');
    invoke(app.probe, {...root,build:path('build')}, ['.',path('build')], 1, '[FAIL] encoding\n');
    invoke(app.probe, {...grant,build:path('build')}, ['.',path('build'),...args.slice(1)], 0, ok);
    for (let i = 0; i < 257; ++i) fs.writeFileSync(path(i+'.json'), '{}');
    invoke(app.probe, grant, args, 1, '[FAIL] limit\n');

    let executable = process.argv[3];
    if (!executable && (process.env.VICTORIOS_JSON_DIR || fs.existsSync('../victorios/userspace/libs/json'))) {
        execFileSync('sh', ['examples/build-history.sh', process.argv[2]], {timeout: 90000});
        executable = 'build/history-json';
    }
    const codec = executable && historyCodec(executable);
    for (const [name, files] of Object.entries(corpus)) {
        const history = path(name);
        const request = {...grant,history};
        const argv = ['.', '--history-dir', history];
        if (files) fs.mkdirSync(history);
        files?.forEach((text,i) => fs.writeFileSync(join(history,i+'.json'),text));
        for (let i = 0; i < 2; ++i) {
            invoke((a, host) => {
                const result = app.probe(a, host);
                files?.forEach((text,j) => assert.deepEqual(host.read(j), {tag:'Data',value:encode(text)}));
                return result;
            }, request, argv, 0, ok);
            const parser = codec || {decode(text) {
                assert.ok(files.includes(text));
                return name === 'malformed' ? {tag:'Syntax',value:{reason:'end',offset:65,position:65}} : {tag:'Skip'};
            }};
            const bad = name === 'malformed';
            invoke((a,h) => app.check(a,h,parser), request, argv, bad ? 1 : 0,
                bad ? '[FAIL] syntax\n' : '[PASS] history decoded\n');
        }
        assert.deepEqual(files && fs.readdirSync(history).map(f => fs.readFileSync(join(history,f),'utf8')),files);
    }
    if (codec) {
        const decoded = app.document(single, codec);
        assert.equal(decoded.tag,'Object');
        assert.deepEqual(decoded.value.map(f => f.value.value), ['OBS-1',3n,2n]);
        const comma = corpus.single[0].slice(0,-1) + ',}';
        const syntax = app.document(encode(comma),codec);
        assert.equal(syntax.tag,'Syntax');
        assert.equal(syntax.value.offset,66);
        assert.equal(syntax.value.position,65);
        assert.equal(app.document(encode('[]'),codec).tag,'Skip');
        const extra = app.document(encode('{"n":9007199254740993,"f":1.5,"b":true,"x":null}'),codec);
        assert.deepEqual(extra.value.map(f => f.value.value), [9007199254740993n,1.5,true,'null']);
        const bad = app.document(encode('{"id":"⚓",  }'),codec);
        assert.equal(bad.value.offset,14);
        assert.equal(bad.value.position,9);
        assert.equal(app.document(single,historyCodec(path('absent'))).tag,'Fault');
        const cli = (name, allowed, status, stdout, stderr) => {
            const history = path(name);
            const env = {...process.env, WARSPITE_HISTORY_GRANT: JSON.stringify({...grant, history:path(allowed)})};
            const result = spawnSync(process.execPath, ['examples/history-cli.mjs','.', '--history-dir',history],
                {env, encoding:'utf8',timeout:10000});
            assert.deepEqual([result.status,result.stdout,result.stderr],[status,stdout,stderr]);
        };
        cli('valid','valid',0,'[PASS] history decoded\n','');
        cli('valid','missing',1,'','[FAIL] denied\n');
        cli('malformed','malformed',1,'','[FAIL] syntax\n');
        assert.equal(app.document(new Uint8Array([255]),codec).tag,'Encoding');
    }
} finally {
    fs.rmSync(dir, {recursive:true,force:true});
}

// REQ-WS-001-115. A zero-instruction default must fall through to the continuation.
const fallback = `fn fallback(x: Option<int>) -> int {
  var result = 7;
  match x {
    Option::Some(n) { result = n; }
    else {}
  }
  return result;
}`;
const variants = [{tag:'None'},{tag:'Some', value:3}];
const oracle = await import('data:text/javascript,' + encodeURIComponent(
    execFileSync(process.argv[2], ['--target=js','-'], {input:fallback, encoding:'utf8'})));
assert.deepEqual(variants.map(x => oracle.fallback(x)),[7,3]);
const calls = [{t:'union',tag:'None'},{t:'union',tag:'Some',value:{t:'int',v:3}}]
    .map(x => ({fn:'fallback',args:[x]}));
const native = execFileSync(process.argv[2], ['--run','-'],
    {input:JSON.stringify({source:fallback,calls}), encoding:'utf8', timeout:3000});
assert.deepEqual(JSON.parse(native).outcomes, [7,3].map(v =>
    ({status:'ok',value:{t:'int',v},budget_used:2,transcript:[]})));
console.log('PASS history contract', checks + 2);
