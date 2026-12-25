"""Run the C++ compiler for tests and Vanguard proof probes."""
import os
import subprocess
from pathlib import Path


class Invalid(Exception):
    """The compiler rejected a module."""


def compiler_path():
    executable = Path(__file__).resolve().parents[1] / 'build' / 'warspite'
    return Path(os.environ.get('WARSPITE_TEST_BINARY', executable))


def compile_source(source):
    executable = compiler_path()
    run = subprocess.run([executable, '-'], input=source.encode('utf-8'),
                         capture_output=True, timeout=10)
    if run.returncode == 1 and run.stderr.startswith(b'-:') and not run.stdout:
        raise Invalid(run.stderr.decode('utf-8'))
    if run.returncode:
        raise RuntimeError(f'compiler exited {run.returncode} {run.stderr}')
    return run.stdout.decode('utf-8')


# REQ-WS-000-173. Report a result only after the assertion returns.
ASSERTIONS = """
import original from 'node:assert/strict';
const assert = new Proxy(original, {
  get(target, name) {
    return (...args) => {
      target[name](...args);
      const operands = args.map(x => typeof x === 'function' || x instanceof RegExp ? String(x) : x);
      console.log(JSON.stringify([name, ...operands]));
    };
  }
});
"""
