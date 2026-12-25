"""Check the Warspite-specific standard links before Vanguard validates SysML."""
import re
import json
import subprocess
from unittest.mock import patch
import os
import sys
import tomllib
import unittest
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(block):
    return dict(re.findall(r"'?(\w+)'?\s*=\s*\"([^\"]*)\"\s*;", block))


def read_contract(spec, model):
    version = re.search(r'^# Warspite ([0-9.]+) ', spec)
    require(version, 'missing standard version')
    headings = re.findall(r'^#{2,3} (\d+(?:\.\d+)*)\.? ', spec, re.M)
    clauses = set(headings)
    require(len(clauses) == len(headings), 'duplicate standard clause')
    references = {}
    # Only the local, flat requirement profile is accepted. Vanguard checks syntax.

    blocks = re.findall(r"requirement def <'(REQ-WS-\d+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                        r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(blocks) == model.count('requirement def'), 'unsupported requirement format')
    for key, description, block in blocks:
        verbs = re.findall(r'\b(?:must|shall|should|may|might)\b', description.lower())
        require(verbs == ['shall'], f'{key} must contain exactly one mandatory verb (shall)')
        ref = fields(block)
        require(key not in references, f'duplicate {key}')
        require(ref.get('uri') == 'SPEC.md' and ref.get('standard') == 'Warspite'
                and ref.get('volume') == version[1] and ref.get('normType') == 'shall',
                f'{key} references the wrong standard, version or modality')
        require(ref.get('clause') in clauses, f'{key} missing standard clause')
        references[key] = ref['clause']
    leaves = {c for c in clauses if not any(h.startswith(c + '.') for h in clauses)}
    missing = leaves - set(references.values()) - {'8'}
    require(not missing, f'clauses without requirements {sorted(missing)}')
    return clauses, references


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def audit(root):
    models = root / 'models/sysml'
    clauses, refs = read_contract((root / 'SPEC.md').read_text(),
                                 (models / 'warspite_requirements.sysml').read_text())
    inventory = tomllib.loads((root / 'verification/inventory.toml').read_text())['files']
    for path, links in inventory.items():
        require(links and set(links) <= clauses, f'invalid support references for {path}')
    from verification.ws000 import audit_draft
    drafting = audit_draft(root)
    known = set(inventory) | {"models/sysml/drafting_requirements.sysml",
                              "models/sysml/drafting_verification.sysml", "verification/ws000.py",
                              "verification/smt/ws000.py", "test_ws000.py"}
    # REQ-WS-000-190. Optional for a draft, mandatory for permission.
    if (root/'verification/editor-resolution.json').is_file():
        known.add('verification/editor-resolution.json')
    # REQ-WS-000-196 and 201. Keep the actual settlement file in the snapshot.
    if (root/'verification/reconciliation.json').is_file():
        known.add('verification/reconciliation.json')
    tests = {"test_ws000.py": drafting}
    seen = set()
    traces = (models / 'warspite_verification.sysml').read_text()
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
    audit_files(root,known)
    return tests


def informative_path(rel, suffix):
    if rel in {'.gitignore', '.gitmodules', 'models/sysml/warspite_requirements.sysml',
               'models/sysml/warspite_verification.sysml'}:
        return True
    if rel == 'tools/vanguard' or rel.startswith('tools/vanguard/'):
        return True
    if rel.startswith('docs/assets/') and suffix in {'.webp', '.svg', '.png'}:
        return True
    return suffix == '.md' and not rel.startswith('src/')


def audit_files(root,known):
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


def check_helper(executable,argv,test):
    if executable=='node':
        tests = {'test_warspite.Tests.test_module'}
        tests.update('test_foundations.Foundations.test_'+name for name in
                     ('authority','storage','repeatability','budget'))
        require(test in tests and argv==['node','--input-type=module'],'unexpected node command')
    else:
        require(test=='test_ws000.Rules.test_no_detached_finalisation'
                and argv in [[sys.executable,'-B','-m','verification.record',mode]
                             for mode in ('start','finish')],'unexpected Python command')


def observe_module(modules,test,result,script):
    from verification import contracts
    key = test.split('.')[-1]
    contracts.module_input(script,contracts.contract()['scripts'][key])
    require(key not in modules, 'duplicate module test')
    modules[key] = result.stdout.splitlines()


def run_observed(suite):
    from verification import contracts
    observed, launches = [], []
    modules = {}
    class Observed(unittest.TextTestResult):
        def startTest(self, case):
            super().startTest(case)
            observed.append(case.id())

    expected = Path(os.environ.get('WARSPITE_TEST_BINARY', 'build/warspite')).absolute()
    active = False

    def launch(event, args):
        require(active or event not in ('os.system','os.exec','os.posix_spawn','os.spawn','os.fork'),
                'unsupported test process interface')
        if event != 'subprocess.Popen':
            return
        executable = os.fsdecode(args[0])
        require(active, 'unsupported test process interface')
        if executable in ('node',sys.executable):
            check_helper(executable,args[1],observed[-1])
            return
        require(Path(executable).absolute() == expected, 'unexpected test executable')
        launches.append(dict(contracts.compiler_identity(executable), test=observed[-1],
                             position=len(launches)+1))

    execute = subprocess.run

    def track(*args, **kwargs):
        nonlocal active
        start = len(launches)
        source=contracts.launch_input(args[0],kwargs.get('input',b''))
        active = True
        try:
            result = execute(*args, **kwargs)
        finally:
            active = False
        if args and args[0][0]=='node':
            observe_module(modules,observed[-1],result,kwargs['input'])
        if len(launches) != start:
            launches[start].update(contracts.launch_values(args[0],source,result))
        return result

    sys.addaudithook(launch)
    with patch.object(subprocess, "run", track):
        result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    contracts.membership(contracts.contract()['tests']['all'], observed)
    contracts.launches(launches, contracts.compiler_identity(expected))
    print('WS-EXEC ' + json.dumps(dict(tests=observed, launches=launches, modules=modules)))
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()
