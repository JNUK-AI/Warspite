// Linux adapter for the WS-01 History capability. Only the launcher owns descriptors.
import {constants, openSync, closeSync, opendirSync, fstatSync, readSync, writeSync} from 'node:fs';
import {spawnSync} from 'node:child_process';

const denied = Object.freeze({tag:'Denied'});
const fault = Object.freeze({tag:'Fault'});
const limit = Object.freeze({tag:'Limit'});
const maximum = 1048576;
const fields = ['source','build','config','history'];
const utf8 = new TextDecoder('utf-8', {fatal:true, ignoreBOM:true});
const descriptor = fd => '/proc/self/fd/' + fd;

// REQ-HIST-002. O_PATH pins the inode without opening devices or waiting on pipes.
// Node does not export the Linux O_PATH constant.
const pin = path => openSync(path, 0x200000 | constants.O_NOFOLLOW);

function failure(error) {
    return ['EACCES','EPERM','ELOOP'].includes(error.code) ? denied : fault;
}

function directory(request) {
    if (process.platform !== 'linux') return fault;
    const path = request.history || (request.build || request.source + '/build') + '/verification/history';
    const components = path.split('/');
    if (components.includes('..')) return denied;
    let fd = pin(path.startsWith('/') ? '/' : '.');
    try {
        for (const part of components) {
            if (!part || part === '.') continue;
            let next;
            try {
                next = pin(descriptor(fd) + '/' + part);
            } catch (error) {
                if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return [];
                throw error;
            }
            closeSync(fd);
            fd = next;
            const info = fstatSync(fd);
            if (info.isSymbolicLink()) return denied;
            if (!info.isDirectory()) return [];
        }
        return capture(fd);
    } finally {
        closeSync(fd);
    }
}

function contents(file) {
    const fd = openSync(descriptor(file), constants.O_RDONLY | constants.O_NONBLOCK);
    try {
        const size = fstatSync(fd).size;
        if (size > maximum) return limit;
        const data = new Uint8Array(size + 1);
        let count = 0;
        while (count < data.length) {
            const n = readSync(fd, data, count, data.length - count, null);
            if (!n) break;
            count += n;
        }
        if (count !== size) return fault;
        return {tag:'Data', value:data.subarray(0,size)};
    } finally {
        closeSync(fd);
    }
}

function capture(fd) {
    const listing = opendirSync(descriptor(fd), {encoding:'buffer'});
    const entries = [];
    try {
        for (let item; (item = listing.readSync());) {
            if (!item.name.subarray(-5).equals(Buffer.from('.json'))) continue;
            const name = utf8.decode(item.name);
            if (name.length > 4096) return limit;
            const file = pin(descriptor(fd) + '/' + name);
            let retained = false;
            try {
                const info = fstatSync(file);
                if (info.isSymbolicLink()) return denied;
                if (!info.isFile()) continue;
                if (entries.length === 256) return limit;
                entries.push({name, file, raw:item.name});
                retained = true;
            } finally {
                if (!retained) closeSync(file);
            }
        }
        entries.sort((a,b) => a.raw.compare(b.raw));
        return entries.map(({name,file}) => {
            try {
                return {name, result:contents(file)};
            } catch (error) {
                return {name, result:failure(error)};
            }
        });
    } finally {
        for (const entry of entries) closeSync(entry.file);
        listing.closeSync();
    }
}

// REQ-HIST-006. A closure confines the snapshot to one synchronous entry call.
function invoke(entry, grant, args) {
    let fresh = true;
    let files;
    const host = {
        open(request) {
            files = undefined;
            if (!fresh) return denied;
            fresh = false;
            if (!grant || !fields.every(k => typeof grant[k] === 'string' && grant[k] === request[k]))
                return denied;
            try {
                const snapshot = directory(grant);
                if (!Array.isArray(snapshot)) return snapshot;
                files = snapshot;
                return {tag:'Names', value:files.map(f => f.name)};
            } catch (error) {
                return failure(error);
            }
        },
        read(index) {
            if (!files || !Number.isInteger(index) || index < 0 || index >= files.length) return denied;
            const result = files[index].result;
            return result.tag === 'Data' ? {tag:'Data',value:result.value.slice()} : result;
        }
    };
    try {
        return entry(args, host);
    } finally {
        fresh = false;
        files = undefined;
    }
}

// REQ-HIST-001, REQ-HIST-004 and REQ-HIST-005. One write, even on failure.
export function runHistory(entry, grant, args, write = writeSync) {
    let reply;
    try {
        if (args.length > 6 || args.some(s => typeof s !== 'string' || s.includes('\0') || !s.isWellFormed() || s.length > 4096))
            reply = {status:2, line:'[FAIL] usage\n'};
        else reply = invoke(entry, grant, args);
    } catch (error) {
        const reason = error instanceof RangeError && error.message === 'budget exhausted' ? 'limit' : 'input';
        reply = {status:1, line:'[FAIL] ' + reason + '\n'};
    }
    try {
        const data = Buffer.from(reply.line);
        return write(reply.status === 0 ? 1 : 2, data) === data.length ? reply.status : 1;
    } catch {
        return 1;
    }
}

// REQ-HIST-007. Parse only the helper's typed response envelope in JavaScript.
export function historyCodec(executable) {
    return {decode(text) {
        if (!text.isWellFormed()) return fault;
        if (Buffer.byteLength(text) > maximum) return limit;
        const child = spawnSync(executable, [], {input:text, encoding:'utf8', maxBuffer:8*maximum, timeout:10000});
        if (child.status !== 0 || child.error) return fault;
        try {
            const result = JSON.parse(child.stdout);
            if (result.tag === 'Syntax') {
                const {offset,reason} = result.value;
                let prefix = utf8.decode(Buffer.from(text).subarray(0,offset));
                if (reason === 'Unexpected character in JSON input' && text[prefix.length] === '}')
                    prefix = prefix.replace(/,[ \t\r\n]*$/, '');
                result.value.position = [...prefix].length;
            }
            if (result.tag === 'Object') {
                for (const field of result.value)
                    if (field.value.tag === 'Integer') field.value.value = BigInt(field.value.value);
            }
            return result;
        } catch {
            return fault;
        }
    }};
}
