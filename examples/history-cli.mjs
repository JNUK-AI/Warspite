// Trusted Linux launcher. Only the embedding process supplies the grant.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {check} from '../build/history.mjs';
import {historyCodec, runHistory} from './history-host.mjs';

let grant;
try {
    grant = JSON.parse(process.env.WARSPITE_HISTORY_GRANT);
} catch {
    // A missing or malformed grant never authorises a request.
}
const codec = historyCodec(fileURLToPath(new URL('../build/history-json', import.meta.url)));
let args = process.argv.slice(2);
try {
    // Node replaces invalid argument bytes before exposing process.argv.
    new TextDecoder('utf-8', {fatal:true}).decode(readFileSync('/proc/self/cmdline'));
} catch {
    args = [];
}
process.exitCode = runHistory((argv, host) => check(argv, host, codec), grant, args);
