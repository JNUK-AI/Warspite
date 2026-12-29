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


def _check_single_verb(rules):
    verbs = ('accept', 'assign', 'clone', 'compute', 'confirm', 'consume', 'convert',
             'decode', 'define', 'emit', 'encode', 'enforce', 'exclude', 'execute',
             'give', 'isolate', 'limit', 'lower', 'permit', 'preserve', 'produce',
             'record', 'reject', 'replace', 'report', 'represent', 'run', 'select',
             'stop', 'test', 'translate', 'trap', 'validate', 'verify', 'write')
    coord = re.compile(r'\bshall\b[^.]*\band\s+(?:' + '|'.join(verbs) + r')\b', re.I)
    for clause, (key, sentence) in rules.items():
        require(not coord.search(sentence), f'coordinated verb in {key} (clause {clause})')


def _check_ws001_single_verb(rules):
    return _check_single_verb(rules)


def check_ws001_prose(text):
    from verification import ws000
    stripped = strip_code_blocks(text)
    prose_only = re.sub(r'^`REQ-WS-001-\d+`\n\n\*\*[^\n]+\*\*$', '', stripped, flags=re.M)
    for line in prose_only.splitlines():
        cleaned = line.replace('`shall`', '').replace('`must`', '')
        require(not re.search(r'\b(?:must|shall)\b', cleaned, re.I), 'uncontrolled obligation')
    id_row = r'^\| (?:Retained|Retired|Replacement|Additional) \| (?:`\d{3}`, )*`\d{3}` \|$'
    ws000.prose(re.sub(id_row, '', stripped, flags=re.M))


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


def _check_ws001_history_chain(root, register):
    from verification import ws000
    chain = []
    cur = register
    while isinstance(cur.get('previous'), dict):
        prev = cur['previous']
        prev_path = root / prev['path']
        prev_reg_path = root / prev['register']
        require(prev_reg_path.is_file(), 'WS-001 previous register missing')
        require(hashlib.sha256(prev_path.read_bytes()).hexdigest() == prev['digest'],
                'WS-001 previous digest mismatch')
        prev_reg = ws000.decode_record(prev_reg_path.read_bytes())
        require(prev_reg.get('text') == prev['digest'], 'WS-001 previous register digest mismatch')
        chain.append(prev_reg)
        cur = prev_reg
    chain.reverse()
    retired_all, owners, seen_serials = set(), {}, set()
    for hist in chain:
        hist_ids = set(hist['entries'])
        require(not (hist_ids & retired_all), 'WS-001 historical retired ID reuse')
        retired_all.update(hist.get('retired', []))
        seen_serials.update(int(k.split('-')[-1]) for k in hist_ids)
        for key, entry in hist['entries'].items():
            require(owners.setdefault(key, entry['owner']) == entry['owner'],
                    f'WS-001 owner changed {key}')
    return retired_all, owners, max(seen_serials)


def _check_ws001_partitions(register, old_register, data, section, history_state=None):
    retained = set(register['retained'])
    retired = set(register['retired'])
    repl = register['replacement']
    additional = set(register['additional'])
    old_ids = set(old_register['entries'])
    new_ids = set(register['entries'])
    retired_all = set() if history_state is None else history_state[0]
    max_seen = max(int(k.split('-')[-1]) for k in old_ids) if history_state is None else history_state[2]
    require('Each number has the prefix `REQ-WS-001-`.' in section,
            'WS-001 change record missing prefix')
    require(retained | retired == old_ids and not (retained & retired), 'WS-001 old ID partition')
    require(set(repl) == retired and len(set(repl.values())) == len(retired), 'WS-001 replacement map')
    blocked = old_ids | retired_all
    require(not (set(repl.values()) & blocked) and not (additional & blocked), 'WS-001 retired ID reuse')
    require(retained | set(repl.values()) | additional == new_ids, 'WS-001 new ID partition')
    require(all(int(k.split('-')[-1]) > max_seen for k in set(repl.values()) | additional),
            'WS-001 serial number reused')
    require(re.findall(r'`(\d{3})`', data['Retained']) == [k[-3:] for k in sorted(retained)],
            'WS-001 change record retained')
    old_serials = re.findall(r'`(\d{3})`', data['Retired'])
    new_serials = re.findall(r'`(\d{3})`', data['Replacement'])
    require(old_serials == [k[-3:] for k in register['retired']], 'WS-001 change record retired')
    require(len(old_serials) == len(new_serials)
            and {f'REQ-WS-001-{a}': f'REQ-WS-001-{b}' for a, b in zip(old_serials, new_serials)} == repl,
            'WS-001 change record replacement')
    require(re.findall(r'`(\d{3})`', data['Additional']) == [k[-3:] for k in sorted(additional)],
            'WS-001 change record additions')


def _check_ws001_links(key, entry, old_entry):
    from verification import ws000_audit
    old_blocks = old_entry['criterion_digests']
    new_blocks = entry['criterion_digests']
    require(entry.get('previous_criteria') == list(old_blocks), f'WS-001 previous criteria {key}')
    require(entry.get('affected') == list(new_blocks), f'WS-001 affected criteria {key}')
    links = (entry.get('changes') or {}).get('correspondence')
    require(isinstance(links, dict) and list(links) == list(new_blocks),
            f'WS-001 correspondence order {key}')
    if ws000_audit.link_reason_needed(old_blocks, links):
        ws000_audit.link_reasons(ws000_audit.affected_links(old_blocks, links),
                                 entry.get('link_reasons', {}))
    require(entry['changes'] == ws000_audit.block_changes(old_blocks, new_blocks, links),
            f'WS-001 changes mismatch {key}')


def _check_ws001_retained(register, old_register):
    from verification import ws000
    for key in register['retained']:
        old_e, new_e = old_register['entries'][key], register['entries'][key]
        require(old_e['sentence'] == new_e['sentence']
                and old_e['criterion_digests'] == new_e['criterion_digests'],
                f'WS-001 retained mismatch {key}')
        require(old_e['owner'] == new_e['owner'], f'WS-001 owner changed {key}')
        basis = new_e.get('retention_basis', '')
        require(ws000.meaningful(basis) and basis.startswith(new_e['owner'] + ' ')
                and basis == new_e.get('reason') and 'replaces' not in new_e,
                f'WS-001 invalid retention basis {key}')
        _check_ws001_links(key, new_e, old_e)


def _check_ws001_single_replacement(old_id, new_id, old_e, entry):
    from verification import ws000
    require(old_e['owner'] == entry['owner'], f'WS-001 owner changed {new_id}')
    _check_ws001_links(new_id, entry, old_e)
    diff = entry.get('difference') or {}
    require(entry.get('replaces') == old_id, f'WS-001 missing replaces {new_id}')
    require(diff.get('criterion') in entry['previous_criteria']
            and diff.get('new_criterion') in entry['criterion_digests'],
            f'WS-001 invalid difference criteria {new_id}')
    require(diff.get('old') in ('accept', 'reject', 'unspecified')
            and diff.get('new') in ('accept', 'reject')
            and diff['old'] != diff['new'],
            f'WS-001 invalid difference polarity {new_id}')
    if diff['old'] == 'unspecified':
        require(ws000.meaningful(diff.get('missing_rule')), f'WS-001 missing rule {new_id}')
    require(ws000.meaningful(diff.get('input')) and entry.get('reason') == diff['input'],
            f'WS-001 invalid replacement reason {new_id}')
    return diff


def _check_ws001_replacements(root, register, old_register, data):
    _check_ws001_retained(register, old_register)
    breaking = False
    plan = []
    for old_id, new_id in register['replacement'].items():
        diff = _check_ws001_single_replacement(
            old_id, new_id, old_register['entries'][old_id], register['entries'][new_id])
        if diff['old'] == 'accept' and diff['new'] == 'reject':
            breaking = True
        plan.append(diff)
    require((data['Compatibility'] == 'Incompatible') == breaking,
            'WS-001 compatibility mismatch')
    require(register.get('replacement_plan') == plan, 'WS-001 replacement plan mismatch')
    guide = (root / 'verification/WS-001.md').read_text().split('**Replacement comparisons**', 1)[-1]
    actual = [line for line in guide.splitlines() if line.startswith('| `REQ-WS-001-')]
    expected = ['| `{criterion}` | {old} | `{new_criterion}` | {new} | {input} |'.format(**d) for d in plan]
    require(actual == expected, 'WS-001 comparison record mismatch')


def audit_ws001_transition(root, register, old_register, data, section):
    history_state = _check_ws001_history_chain(root, register)
    _check_ws001_partitions(register, old_register, data, section, history_state)
    _check_ws001_replacements(root, register, old_register, data)


def audit_ws001_change_record(root, text, register):
    from verification import ws000
    section = text.partition('**Change record**')[2]
    rows = re.findall(r'^\| ([^|]+) \| ([^|]+) \|$', section, re.M)
    data = {k.strip(): v.strip() for k, v in rows if k.strip() not in ('Item', '---')}
    expected_keys = ['Issue', 'Previous issue', 'Previous digest', 'Change', 'Reason',
                     'Compatibility', 'Effect', 'Retained', 'Retired', 'Replacement', 'Additional']
    require([k.strip() for k, _ in rows if k.strip() not in ('Item', '---')] == expected_keys,
            'WS-001 change record fields')
    require(data['Issue'] == register['issue'] == '0.6', 'WS-001 change record issue')
    require(data['Compatibility'] == register['compatibility']
            and data['Compatibility'] in ('Compatible', 'Incompatible'),
            'WS-001 change record compatibility')
    prev = register['previous']
    require(prev and data['Previous issue'] == f"[{prev['issue']}]({prev['path']})"
            and data['Previous digest'] == f"`{prev['digest']}`", 'WS-001 change record predecessor')
    old_register = ws000.decode_record((root / prev['register']).read_bytes())
    audit_ws001_transition(root, register, old_register, data, section)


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


def read_contract(root, spec_bytes, model, register_bytes):
    from verification import ws000
    require(b'\r' not in spec_bytes, 'WS-001 line ending')
    text = spec_bytes.decode('utf-8')
    header = '# `WS-001` · Warspite 0.6 language specification\n\n**Issue 0.6 · Draft**\n'
    require(text.startswith(header) and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    register = ws000.decode_record(register_bytes)
    require(register.get('document') == 'WS-001' and register.get('issue') == '0.6'
            and isinstance(register.get('previous'), dict), 'invalid WS-001 register header')
    require(hashlib.sha256(spec_bytes).hexdigest() == register.get('text'),
            'unregistered WS-001 source change')
    rules = ws000.references(text, model, 'WS-001', '0.6', 'WS-001.md')
    _check_ws001_single_verb(rules)
    audit_ws001_criteria(text, register, rules)
    audit_ws001_change_record(root, text, register)
    audit_ws001_operations(register)
    check_ws001_prose(text)
    return set(rules.keys()), {key: clause for clause, (key, _) in rules.items()}


def _audit_ws002_change_record(text, register):
    section = text.partition('**Change record**')[2]
    rows = re.findall(r'^\| ([^|]+) \| ([^|]+) \|$', section, re.M)
    data = {k.strip(): v.strip() for k, v in rows if k.strip() not in ('Item', '---')}
    expected_keys = ['Issue', 'Previous issue', 'Previous digest', 'Change', 'Reason',
                     'Compatibility', 'Effect', 'Retained', 'Retired', 'Replacement', 'Additional']
    require([k.strip() for k, _ in rows if k.strip() not in ('Item', '---')] == expected_keys,
            'WS-002 change record fields')
    require(data['Issue'] == register['issue'] == '0.1', 'WS-002 change record issue')
    require(data['Previous issue'] == 'None' and data['Previous digest'] == 'None'
            and register['previous'] is None, 'WS-002 initial issue predecessor')
    require(data['Compatibility'] == register['compatibility'] == 'Compatible',
            'WS-002 change record compatibility')
    require(data['Retained'] == data['Retired'] == data['Replacement'] == 'None'
            and register['retired'] == [], 'WS-002 initial issue partition')
    require('Each number has the prefix `REQ-WS-002-`.' in section,
            'WS-002 change record missing prefix')
    expected_serials = [f'{i:03d}' for i in range(1, 17)]
    require(re.findall(r'`(\d{3})`', data['Additional']) == expected_serials,
            'WS-002 change record additions')


def read_ws002_contract(spec_bytes, model, register_bytes):
    from verification import ws000
    require(b'\r' not in spec_bytes, 'WS-002 line ending')
    text = spec_bytes.decode('utf-8')
    header = '# `WS-002` · Warspite controlled artificial intelligence and runtime benchmark specification\n\n**Issue 0.1 · Draft**\n'
    require(text.startswith(header) and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    register = ws000.decode_record(register_bytes)
    require(register.get('document') == 'WS-002' and register.get('issue') == '0.1'
            and register.get('previous') is None, 'invalid WS-002 register header')
    require(hashlib.sha256(spec_bytes).hexdigest() == register.get('text'),
            'unregistered WS-002 source change')
    rules = ws000.references(text, model, 'WS-002', '0.1', 'WS-002.md')
    _check_single_verb(rules)
    entries = register['entries']
    require(set(entries) == {key for key, _ in rules.values()}, 'WS-002 register mismatch')
    owners, outputs = set(), set()
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, body in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = entries[key]
        require(entry['section'] == int(section) and entry['sentence'] == sentence,
                f'WS-002 mismatch for {key}')
        require(ws000.meaningful(entry['owner']) and ws000.meaningful(entry['output']),
                f'invalid WS-002 owner or output for {key}')
        owners.add(entry['owner'])
        outputs.add(entry['output'])
        blks = ws000.blocks(body, '22' if section == '16' else section)
        digests = {f'{key}/{i}': hashlib.sha256(b.encode('utf-8')).hexdigest()
                   for i, b in enumerate(blks, 1)}
        require(digests == entry['criterion_digests'], f'unregistered WS-002 criterion {key}')
    require(len(owners) == len(outputs) == len(rules), 'duplicate WS-002 owner or output')
    _audit_ws002_change_record(text, register)
    ops = register['operations']
    specs = {'cli': ('0', '1', '2'), 'prompt': ('valid', 'leaked'),
             'classify': ('pass_all', 'compile_reject', 'public_fail', 'hidden_trap', 'silent_wrong_answer')}
    items = 'Input Execution Result Limit Error Verification'.split()
    for op, case_ids in specs.items():
        ws000.coverage([(op, c, i) for c in case_ids for i in items],
                       [((op, c, i), v, '') for c, r in ops[op].items() for i, v in r.items()])
    require(register['limits']['tasks'] == 12 and register['limits']['max_attempts'] == 3, 'WS-002 limits mismatch')
    stripped = strip_code_blocks(text)
    prose_only = re.sub(r'^`REQ-WS-002-\d+`\n\n\*\*[^\n]+\*\*$', '', stripped, flags=re.M)
    for line in prose_only.splitlines():
        require(not re.search(r'\b(?:must|shall)\b', line.replace('`shall`', '').replace('`must`', ''), re.I),
                'uncontrolled obligation')
    id_row = r'^\| (?:Retained|Retired|Replacement|Additional) \| (?:`\d{3}`, )*`\d{3}` \|$'
    ws000.prose(re.sub(id_row, '', stripped, flags=re.M))
    return set(rules.keys()), {key: clause for clause, (key, _) in rules.items()}


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def check_traces(root, refs, traces, prefix='src/compiler/', exts=('.cpp', '.hpp', '.h')):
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
        require(source.startswith(prefix) and source.endswith(exts),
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


def check_warspite_traces(root, refs, traces):
    return check_traces(root, refs, traces, 'src/compiler/', ('.cpp', '.hpp', '.h'))


def check_profile_models(root):
    """Verify application profile Markdown files match their SysML requirement sentences."""
    pat = re.compile(
        r"requirement def <'(REQ-(?:HIST|SCENE)-\d+)'>\s+\w+\s*\{\s*doc /\* ([^*]+) \*/"
        r"\s*@NormativeRef\s*\{([^}]*)\}", re.S)
    for model_name in ('history_requirements.sysml', 'scene_requirements.sysml'):
        model_path = root / 'models/sysml' / model_name
        if not model_path.is_file():
            continue
        for req_id, doc_text, ref_block in pat.findall(model_path.read_text(encoding='utf-8')):
            meta = fields(ref_block)
            uri = meta.get('uri', '')
            require(bool(uri) and (root / uri).is_file(), f'missing profile URI for {req_id}')
            profile_text = (root / uri).read_text(encoding='utf-8')
            expected = f'`{req_id}`\n\n**{doc_text.strip()}**'
            require(expected in profile_text, f'profile mismatch for {req_id} in {uri}')


def audit(root):
    check_profile_models(root)
    models = root / 'models/sysml'
    clauses, refs = read_contract(root, (root / 'WS-001.md').read_bytes(),
                                  (models / 'warspite_requirements.sysml').read_text(),
                                  (root / 'verification/ws001-register.json').read_bytes())
    b_clauses, b_refs = read_ws002_contract((root / 'WS-002.md').read_bytes(),
                                           (models / 'benchmark_requirements.sysml').read_text(),
                                           (root / 'verification/ws002-register.json').read_bytes())
    inv_doc = tomllib.loads((root / 'verification/inventory.toml').read_text())
    inventory = inv_doc['files']
    for path, links in inventory.items():
        require(links and set(links) <= clauses, f'invalid support references for {path}')
    b_inventory = inv_doc.get('ws002_files', {})
    for path, links in b_inventory.items():
        require(links and set(links) <= b_clauses, f'invalid WS-002 support references for {path}')
    from verification.ws000 import audit_draft
    drafting = audit_draft(root)
    known = set(inventory) | set(b_inventory) | {'models/sysml/drafting_requirements.sysml',
                                                 'models/sysml/drafting_verification.sysml', 'verification/ws000.py',
                                                 'verification/smt/ws000.py', 'test_ws000.py', 'WS-001.md', 'WS-002.md'}
    if (root / 'verification/editor-resolution.json').is_file():
        known.add('verification/editor-resolution.json')
    if (root / 'verification/reconciliation.json').is_file():
        known.add('verification/reconciliation.json')
    tests = {'test_ws000.py': drafting}
    trace_tests, trace_files = check_warspite_traces(
        root, refs, (models / 'warspite_verification.sysml').read_text())
    known.update(trace_files)
    tests.update(trace_tests)
    b_tests, b_files = check_traces(
        root, b_refs, (models / 'benchmark_verification.sysml').read_text(), 'benchmarks/', ('.py',))
    known.update(b_files)
    tests.update(b_tests)
    require(known == {p for p in known if (root / p).is_file()}, 'missing inventory or evidence file')
    audit_files(root, known)
    return tests


def informative_path(rel, suffix):
    if rel in {'.gitignore', '.gitmodules', 'models/sysml/warspite_requirements.sysml',
               'models/sysml/warspite_verification.sysml', 'models/sysml/warspite_architecture.sysml',
               'models/sysml/benchmark_requirements.sysml', 'models/sysml/benchmark_verification.sysml'}:
        return True
    if rel == 'tools/vanguard' or rel.startswith('tools/vanguard/'):
        return True
    if rel.startswith('docs/assets/') and suffix in {'.webp', '.svg', '.png'}:
        return True
    return suffix == '.md' and not rel.startswith('src/')


def audit_files(root, known):
    for folder in root.iterdir():
        if folder.name in {'.git', '.agents', '.aws', '.codex', '.cache', 'build', '__pycache__'}:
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
        tests = {'test_warspite.Tests.test_module', 'test_warspite.Tests.test_02_runtime_types',
                 'test_warspite.Tests.test_03_runtime_capabilities',
                 'test_warspite.Tests.test_04_runtime_collections',
                 'test_warspite.Tests.test_05_runtime_bytes_maps'}
        tests.update('test_foundations.Foundations.test_' + name for name in
                     ('authority', 'storage', 'repeatability', 'budget', '06_bytecode_vm'))
        tests.add('test_benchmarks.BenchmarkTests.test_07_four_target_benchmarks')
        performance = 'test_benchmarks.BenchmarkTests.test_15_runtime_native_smoke'
        tests.add(performance)
        commands = [['node', '--input-type=module']]
        if test == performance:
            commands.append(['node', '--check', '--input-type=module'])
        require(test in tests and argv in commands, 'unexpected node command')
    else:
        require(test == 'test_ws000.Rules.test_no_detached_finalisation'
                and argv in [[sys.executable, '-B', '-m', 'verification.record', mode]
                             for mode in ('start', 'finish')], 'unexpected Python command')


def observe_module(modules, test, result, script, digests):
    from verification import contracts
    key = test.split('.')[-1]
    require(key not in modules, 'duplicate module test')
    modules[key] = result.stdout.splitlines()
    digests[key] = contracts.byte_digest(script)
    contracts.module_input(script, contracts.contract()['scripts'][key])


def cold_tracker(runtime, contracts, launches, observed, active):
    """Track real cold-start children while preserving their measurement interface."""
    execute = runtime.measure_cold_start

    def track(*args, **kwargs):
        start = len(launches)
        source = contracts.launch_input(args[0], args[1])
        active[0] = True
        try:
            result = execute(*args, **kwargs)
        finally:
            active[0] = False
        if len(launches) != start:
            completed = subprocess.CompletedProcess(args[0], 0, stdout=result[2], stderr=b'')
            launches[start].update(contracts.launch_values(args[0], source, completed))
        return result

    return track


def run_observed(suite):
    from verification import contracts
    from benchmarks import runtime
    observed, launches, modules, script_digests = [], [], {}, {}
    class Observed(unittest.TextTestResult):
        def startTest(self, case):
            super().startTest(case)
            observed.append(case.id())
    expected = Path(os.environ.get('WARSPITE_TEST_BINARY', 'build/warspite')).absolute()
    active = [False]
    def launch(event, args):
        require(active[0] or event not in ('os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.fork'),
                'unsupported test process interface')
        if event != 'subprocess.Popen':
            return
        executable = os.fsdecode(args[0])
        require(active[0], 'unsupported test process interface')
        if executable in ('node', sys.executable):
            check_helper(executable, args[1], observed[-1])
            return
        require(Path(executable).absolute() == expected, 'unexpected test executable')
        launches.append(dict(contracts.compiler_identity(executable), test=observed[-1],
                             position=len(launches) + 1))

    execute = subprocess.run

    def track(*args, **kwargs):
        start = len(launches)
        source = contracts.launch_input(args[0], kwargs.get('input', b''))
        active[0] = True
        try:
            result = execute(*args, **kwargs)
        finally:
            active[0] = False
        key = observed[-1].split('.')[-1]
        if args and args[0][0] == 'node' and key in contracts.contract()['scripts']:
            observe_module(modules, observed[-1], result, kwargs['input'], script_digests)
        if len(launches) != start:
            launches[start].update(contracts.launch_values(args[0], source, result))
        return result

    sys.addaudithook(launch)
    cold = cold_tracker(runtime, contracts, launches, observed, active)
    with patch.object(subprocess, 'run', track), patch.object(runtime, 'measure_cold_start', cold):
        result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    print('WS-EXEC ' + json.dumps(dict(tests=observed, launches=launches, modules=modules,
                                      script_digests=script_digests)))
    contracts.membership(contracts.contract()['tests']['all'], observed)
    contracts.launches(launches, contracts.compiler_identity(expected))
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()
