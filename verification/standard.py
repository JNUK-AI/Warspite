"""Check the Warspite-specific standard links before Vanguard validates SysML."""
import hashlib
import os
import re
import json
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(block):
    return dict(re.findall(r"'?(\w+)'?\s*=\s*\"([^\"]*)\"\s*;", block))


def strip_code_blocks(text):
    stripped = re.sub(r'```[\s\S]*?```\n?', '', text)
    return re.sub(r'\n{3,}', '\n\n', stripped)


def check_ws001_prose(text):
    from verification import ws000
    stripped = strip_code_blocks(text)
    prose_only = re.sub(r'^`REQ-WS-001-\d+`\n\n\*\*[^\n]+\*\*$', '', stripped, flags=re.M)
    for line in prose_only.splitlines():
        cleaned = line.replace('`shall`', '').replace('`must`', '')
        require(not re.search(r'\b(?:must|shall)\b', cleaned, re.I), 'uncontrolled obligation')
    ws000.prose(stripped)


def audit_ws001_criteria(text, register, rules):
    from verification import ws000
    entries = register['entries']
    require(set(entries) == {key for key, _ in rules.values()}, 'WS-001 register mismatch')
    owners, outputs = set(), set()
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, body in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = entries[key]
        require(entry['section'] == int(section) and entry['sentence'] == sentence,
                f'WS-001 mismatch for {key}')
        require(ws000.meaningful(entry['owner']) and ws000.meaningful(entry['output']),
                f'invalid WS-001 owner or output for {key}')
        owners.add(entry['owner'])
        outputs.add(entry['output'])
        section_kind = '22' if section == str(len(rules)) else section
        blocks = ws000.blocks(body, section_kind)
        digests = {f'{key}/{i}': hashlib.sha256(block.encode('utf-8')).hexdigest()
                   for i, block in enumerate(blocks, 1)}
        require(digests == entry['criterion_digests'], f'unregistered WS-001 criterion {key}')
    require(len(owners) == len(outputs) == len(rules), 'duplicate WS-001 owner or output')


def audit_ws001_change_record(text, register):
    section = text.partition('**Change record**')[2]
    rows = re.findall(r'^\| ([^|]+) \| ([^|]+) \|$', section, re.M)
    data = {k.strip(): v.strip() for k, v in rows if k.strip() not in ('Item', '---')}
    expected_keys = ['Issue', 'Previous issue', 'Previous digest', 'Change', 'Reason',
                     'Compatibility', 'Effect', 'Retained', 'Retired', 'Replacement', 'Additional']
    require([k.strip() for k, _ in rows if k.strip() not in ('Item', '---')] == expected_keys,
            'WS-001 change record fields')
    require(data['Issue'] == register['issue'] == '0.1', 'WS-001 change record issue')
    require(data['Previous issue'] == 'None' and data['Previous digest'] == 'None',
            'WS-001 change record predecessor')
    require(data['Compatibility'] == 'Compatible', 'WS-001 change record compatibility')
    added = re.findall(r'`(\d{3})`', data['Additional'])
    require(added == [f'{i:03d}' for i in range(1, len(register['entries']) + 1)],
            'WS-001 change record additions')


def audit_ws001_operations(register):
    from verification import ws000
    items = 'Input Execution Result Limit Error Verification'.split()
    specs = {'compile': ('0', '1', '2'), 'invoke': ('ok', 'type_error', 'range_error', 'budget_exhausted')}
    for operation, case_ids in specs.items():
        keys = [(operation, case_id, item) for case_id in case_ids for item in items]
        rows = [((operation, case_id, item), value, '')
                for case_id, row in register['operations'][operation].items()
                for item, value in row.items()]
        ws000.coverage(keys, rows)


def read_contract(spec_bytes, model, register_bytes):
    from verification import ws000
    require(b'\r' not in spec_bytes, 'WS-001 line ending')
    text = spec_bytes.decode('utf-8')
    header = '# `WS-001` · Warspite 0.1 language specification\n\n**Issue 0.1 · Draft**\n'
    require(text.startswith(header) and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    register = ws000.decode_record(register_bytes)
    require(register.get('document') == 'WS-001' and register.get('issue') == '0.1'
            and register.get('previous') is None, 'invalid WS-001 register header')
    require(hashlib.sha256(spec_bytes).hexdigest() == register.get('text'),
            'unregistered WS-001 source change')
    rules = ws000.references(text, model, 'WS-001', '0.1', 'WS-001.md')
    audit_ws001_criteria(text, register, rules)
    audit_ws001_change_record(text, register)
    audit_ws001_operations(register)
    check_ws001_prose(text)
    return set(rules.keys()), {key: clause for clause, (key, _) in rules.items()}


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def check_warspite_traces(root, refs, traces):
    tests = {}
    known = set()
    seen = set()
    for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces):
        trace = fields(block)
        key = trace['requirementId']
        require(key in refs and key not in seen, f'unexpected trace {key}')
        seen.add(key)
        require(trace['status'] in ('runtime', 'verified'), f'incomplete evidence {key}')
        source = trace['component']
        require(source.startswith('src/compiler/') and source.endswith(('.cpp', '.hpp', '.h')),
                f'add a Vanguard symbol audit for {source}')
        known.add(source)
        test = trace['runtimeTest']
        tests.setdefault(test, set()).add(key)
        known.add(test)
        if trace['status'] == 'verified':
            proof = trace['smtProof']
            require(re.fullmatch(r'verification/smt/\w+\.py', proof), f'missing SMT proof {key}')
            known.add(proof)
    require(seen == refs.keys(), f'missing traces {refs.keys() - seen}')
    require(known == {p for p in known if (root / p).is_file()}, 'missing inventory or evidence file')
    return tests, known


def audit(root):
    models = root / 'models/sysml'
    clauses, refs = read_contract((root / 'WS-001.md').read_bytes(),
                                  (models / 'warspite_requirements.sysml').read_text(),
                                  (root / 'verification/ws001-register.json').read_bytes())
    inventory = tomllib.loads((root / 'verification/inventory.toml').read_text())['files']
    for path, links in inventory.items():
        require(links and set(links) <= clauses, f'invalid support references for {path}')
    from verification.ws000 import audit_draft
    drafting = audit_draft(root)
    known = set(inventory) | {'models/sysml/drafting_requirements.sysml',
                              'models/sysml/drafting_verification.sysml', 'verification/ws000.py',
                              'verification/smt/ws000.py', 'test_ws000.py', 'WS-001.md'}
    if (root / 'verification/editor-resolution.json').is_file():
        known.add('verification/editor-resolution.json')
    if (root / 'verification/reconciliation.json').is_file():
        known.add('verification/reconciliation.json')
    tests = {'test_ws000.py': drafting}
    trace_tests, trace_files = check_warspite_traces(
        root, refs, (models / 'warspite_verification.sysml').read_text())
    known.update(trace_files)
    tests.update(trace_tests)
    require(known == {p for p in known if (root / p).is_file()}, 'missing inventory or evidence file')
    audit_files(root, known)
    return tests


def informative_path(rel, suffix):
    if rel in {'.gitignore', '.gitmodules', 'models/sysml/warspite_requirements.sysml',
               'models/sysml/warspite_verification.sysml', 'models/sysml/warspite_architecture.sysml'}:
        return True
    if rel == 'tools/vanguard' or rel.startswith('tools/vanguard/'):
        return True
    if rel.startswith('docs/assets/') and suffix in {'.webp', '.svg', '.png'}:
        return True
    return suffix == '.md' and not rel.startswith('src/')


def audit_files(root, known):
    for folder in root.iterdir():
        if folder.name in {'.git', '.agents', '.aws', '.codex', 'build', '__pycache__'}:
            continue
        for path in folder.rglob('*') if folder.is_dir() else [folder]:
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            require(rel in known or informative_path(rel, path.suffix), f'untraced file {rel}')


def run():
    root = Path(__file__).resolve().parents[1]
    tests = audit(root)
    suite = unittest.TestSuite()
    for path, required in tests.items():
        entries = unittest.defaultTestLoader.loadTestsFromName(Path(path).stem)
        covered = set()
        for case in cases(entries):
            tags = set(re.findall(r'REQ-WS-\d+(?:-\d+)?', case.shortDescription() or ''))
            require(tags and tags <= required, f'invalid test trace {case.id()}')
            covered.update(tags)
            suite.addTest(case)
        require(covered == required, f'missing executable tests {required - covered}')
    if '--check' in sys.argv:
        print(f'[PASS] Standard references and inventory checked, {suite.countTestCases()} linked tests')
        return
    run_observed(suite)


def check_helper(executable, argv, test):
    if executable == 'node':
        tests = {'test_warspite.Tests.test_module'}
        tests.update('test_foundations.Foundations.test_' + name for name in
                     ('authority', 'storage', 'repeatability', 'budget'))
        require(test in tests and argv == ['node', '--input-type=module'], 'unexpected node command')
    else:
        require(test == 'test_ws000.Rules.test_no_detached_finalisation'
                and argv in [[sys.executable, '-B', '-m', 'verification.record', mode]
                             for mode in ('start', 'finish')], 'unexpected Python command')


def observe_module(modules, test, result, script):
    from verification import contracts
    key = test.split('.')[-1]
    contracts.module_input(script, contracts.contract()['scripts'][key])
    require(key not in modules, 'duplicate module test')
    modules[key] = result.stdout.splitlines()


def run_observed(suite):
    from verification import contracts
    observed, launches, modules = [], [], {}
    class Observed(unittest.TextTestResult):
        def startTest(self, case):
            super().startTest(case)
            observed.append(case.id())

    expected = Path(os.environ.get('WARSPITE_TEST_BINARY', 'build/warspite')).absolute()
    active = False

    def launch(event, args):
        require(active or event not in ('os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.fork'),
                'unsupported test process interface')
        if event != 'subprocess.Popen':
            return
        executable = os.fsdecode(args[0])
        require(active, 'unsupported test process interface')
        if executable in ('node', sys.executable):
            check_helper(executable, args[1], observed[-1])
            return
        require(Path(executable).absolute() == expected, 'unexpected test executable')
        launches.append(dict(contracts.compiler_identity(executable), test=observed[-1],
                             position=len(launches) + 1))

    execute = subprocess.run

    def track(*args, **kwargs):
        nonlocal active
        start = len(launches)
        source = contracts.launch_input(args[0], kwargs.get('input', b''))
        active = True
        try:
            result = execute(*args, **kwargs)
        finally:
            active = False
        if args and args[0][0] == 'node':
            observe_module(modules, observed[-1], result, kwargs['input'])
        if len(launches) != start:
            launches[start].update(contracts.launch_values(args[0], source, result))
        return result

    sys.addaudithook(launch)
    with patch.object(subprocess, 'run', track):
        result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    contracts.membership(contracts.contract()['tests']['all'], observed)
    contracts.launches(launches, contracts.compiler_identity(expected))
    print('WS-EXEC ' + json.dumps(dict(tests=observed, launches=launches, modules=modules)))
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()
