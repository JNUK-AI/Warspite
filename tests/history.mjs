// REQ-HIST-001..005. Compile the actual profile against a single-use memory grant.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';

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
console.log('PASS history contract', checks);
