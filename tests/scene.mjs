// REQ-SCENE-001, REQ-SCENE-002 and REQ-SCENE-003.
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';

const source = readFileSync(new URL('../examples/scene.ws', import.meta.url));
const output = execFileSync(process.argv[2], ['--target=js','-'], {input:source});
const app = await import('data:text/javascript;base64,'+output.toString('base64'));
let count = 0;
for (const [name, valid, invalid] of [['select',2,-1],['filter',3,8],['highlight',2,4097]]) {
    let state = 0;
    const grant = {[name](value) {
        if (value === 6) return false;
        state = value;
        return true;
    }};
    assert.throws(() => app[name]({},valid), TypeError);
    assert.equal(state,0);
    ++count;
    assert.equal(app[name](grant,valid),true);
    assert.equal(state,valid);
    ++count;
    for (const value of [invalid,6]) {
        assert.equal(app[name](grant,value),false);
        assert.equal(state,valid);
        ++count;
    }
}
console.log('PASS scene contract',count);
