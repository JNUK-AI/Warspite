// REQ-WS-001-116, REQ-WS-001-117, REQ-WS-001-118, REQ-WS-001-119 and REQ-WS-001-131.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';

const corpus = JSON.parse(readFileSync(new URL('v1/corpus.json', import.meta.url)));
const [compiler, native] = process.argv.slice(2);
assert.equal(corpus.version, 1);
assert.equal(corpus.modules.length, 2);
assert.ok(compiler && (compiler !== '-' || native));
let checks = 0;

function run(host, args, input, expected = 0) {
    const result = spawnSync(host, args, {input, timeout:10000});
    assert.ifError(result.error);
    assert.equal(result.status, expected, String(result.stderr));
    if (expected) {
        assert.equal(result.stdout.length,0);
        assert.ok(result.stderr.length);
    } else {
        assert.equal(result.stderr.length,0);
    }
    ++checks;
    return result.stdout;
}

// WS-04. Observe the export's actual budget without changing any charge site.
async function loadObserved(source) {
    const emitted = run(compiler, ['--target=js', '-'], source).toString();
    const marker = 'const b = {left: 65536};';
    assert.ok(emitted.includes(marker));
    const instrumented = 'export let meter;\n' + emitted.replaceAll(marker, marker + ' meter = b;');
    return import('data:text/javascript;base64,' + Buffer.from(instrumented).toString('base64'));
}

function encode(value) {
    if (Number.isInteger(value)) return {t:'int', v:value};
    if (typeof value === 'string')
        return {t:'text', u16:Array.from({length:value.length}, (_, i) => value.charCodeAt(i))};
    if (value?.tag === 'None') return {t:'union', tag:'None'};
    assert.equal(value?.tag, 'Some');
    return {t:'union', tag:'Some', value:encode(value.value)};
}

function argument(item, app, transcript) {
    if (item.t === 'bytes') return Uint8Array.from(Buffer.from(item.hex, 'hex'));
    if (item.t === 'list') return item.v.map(v => argument(v, app, transcript));
    if (item.t === 'int' || item.t === 'bool') return item.v;
    assert.equal(item.t, 'cap');
    let index = 0;
    return {step(n) {
        const reply = item.ops.step[index++];
        if (reply.trap) throw new Error(reply.trap);
        if (reply.reenter) {
            const nested = reply.reenter;
            try {
                return app[nested.fn](...nested.args);
            } catch (error) {
                if (!nested.swallow) throw error;
                return nested.fallback.v;
            }
        }
        const result = reply.ok.v;
        transcript.push({cap:item.id, op:'step', args:[encode(n)], outcome:'ok', value:encode(result)});
        return result;
    }};
}

function observe(app, call) {
    const transcript = [];
    const args = call.args.map(arg => argument(arg, app, transcript));
    const previous = app.meter;
    let result;
    try {
        result = {status:'ok', value:encode(app[call.fn](...args))};
    } catch (error) {
        const known = new Map([['budget exhausted','budget_exhausted'], ['expected int','invalid_data'],
            ['reentrant call','reentrant_call'], ['capability trap','capability_trap']]);
        const category = known.get(error.message) ?? (error instanceof RangeError ? 'range_error' : null);
        if (!category) throw error;
        result = {status:'error', category};
    }
    assert.notEqual(app.meter, previous);
    return {...result, budget_used:65536-app.meter.left, transcript};
}

const categories = new Set();
for (const {source, bc_hex, calls, outcomes} of corpus.modules) {
    assert.equal(calls.length, outcomes.length);
    assert.ok(outcomes.length > 0);
    for (const outcome of outcomes) categories.add(outcome.category ?? 'ok');
    if (compiler !== '-') {
        assert.equal(run(compiler, ['--target=bc','-'], source).toString('hex'), bc_hex);
        const fromSource = run(compiler, ['--run','-'], JSON.stringify({source,calls}));
        assert.deepEqual(JSON.parse(fromSource), {outcomes});
        const app = await loadObserved(source);
        assert.deepEqual(calls.map(call => observe(app, call)), outcomes);
    }
    for (const host of [compiler,native].filter(value => value && value !== '-')) {
        const input = JSON.stringify({bc_hex,calls});
        const first = run(host, ['--run-bc','-'], input);
        assert.deepEqual(JSON.parse(first), {outcomes});
        assert.deepEqual(run(host, ['--run-bc','-'], input), first);
    }
}
assert.ok(categories.has('budget_exhausted') && categories.has('ok'));
assert.ok(corpus.modules.some(m => m.outcomes.some(o => o.transcript.length >= 2)));
assert.ok(corpus.rejected.length >= 7);
for (const {bc_hex} of corpus.rejected) {
    for (const host of [compiler,native].filter(value => value && value !== '-'))
        run(host, ['--run-bc','-'], JSON.stringify({bc_hex,calls:[]}), 1);
}
console.log('PASS WSBC v1', checks);
