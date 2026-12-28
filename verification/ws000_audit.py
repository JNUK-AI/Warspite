"""WS-000 draft, history, criteria and register checks."""
import ast
import hashlib
import json
import re
import tomllib
from pathlib import Path

from verification import ws000 as _w
from verification.standard import fields, require
from verification.ws000 import (
    ARCHIVE, COMPONENT, EIGHTH, ELEVENTH, FIFTH, FIRST, FOURTH, GUIDE, MODEL,
    NAMES, NINTH, PREVIOUS, PRIOR_DIGEST, PROOFS, REGISTER, SERIALS, SEVENTH,
    SIXTH, SECOND, TENTH, TESTS, THIRD, THIRTEENTH, TRACES, TWELFTH,
    FOURTEENTH, assignment_files, blocks, calendar_date, change, complete,
    content, coverage, decode_record, digest_number, duty_digest, evidence,
    extract, identifier, meaningful, priority, references, version,
    version_number,
)

from verification.ws000_review import person, visible

def register_history(root, entries):
    """Rebuild permanent ownership from all earlier issues.
    @satisfies REQ-WS-000-193 REQ-WS-000-178
    """
    owners, active, retired = {}, set(), set()
    for issue, path in [('0.1', FIRST), ('0.2', SECOND), ('0.3', THIRD), ('0.4', FOURTH), ('0.5', FIFTH), ('0.6', SIXTH), ('0.7', SEVENTH), ('0.8', EIGHTH), ('0.9', NINTH), ('0.10', TENTH), ('0.11', ELEVENTH), ('0.12', TWELFTH), ('0.13', THIRTEENTH), ('0.14', FOURTEENTH), ('0.15', PREVIOUS)]:
        raw = (root / path).read_bytes()
        row = entries[issue]
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == row['digest'], 'wrong previous digest')
        require(issue != '0.1' or digest == PRIOR_DIGEST, 'invalid initial digest')
        keys = {k for k, _ in extract(raw.decode(), 'WS-000').values()}
        require(keys == row['active'].keys(), 'invalid historical register')
        retired.update(active - keys)
        require(not keys & retired, 'retired identifier')
        for key, name in row['active'].items():
            require(owners.setdefault(key, name) == name, 'historical owner changed')
        active = keys
    return owners, active, retired


def change_header(text,register):
    """@satisfies REQ-WS-000-197"""
    record = text.split('**Change record**')[-1].split('| --- | --- |')[-1]
    rows = re.findall(r'^\| ([^|\n]+) \| ([^|\n]+) \|$', record, re.M)
    data = dict(rows)
    require(len(rows) == len(data) == 11 and data.get('Issue') == register['issue'] == '0.16'
            and data.get('Previous issue') == f'[0.15]({PREVIOUS})', 'incorrect revision')
    require(data['Compatibility'] in ('Compatible', 'Incompatible'), 'invalid compatibility')
    require(data['Compatibility']==register['compatibility'], 'incorrect compatibility')
    before = version_number(register['previous'])
    after = version_number(data['Issue'])
    state = _w.version_state('open', False, False, data['Compatibility'] == 'Incompatible')
    require(state == register['state'] == 2, 'incorrect transition state')
    require(before == (0, 15) and version(*before, *after, state), 'invalid pre-release sequence')
    for field in ('Reason', 'Change', 'Effect'):
        require(meaningful(data.get(field)),
                f'invalid {field.lower()}')
    return data


def replacement_example(entry,data):
    """@satisfies REQ-WS-000-193"""
    example = entry['difference']
    require(example.get('new_criterion') in entry['criterion_digests'],'missing new criterion')
    if example['old']=='unspecified':
        require(visible(example.get('missing_rule')),'missing rule for retirement')
    if example['old']=='accept' and example['new']=='reject':
        require(data['Compatibility']=='Incompatible','incorrect compatibility')
    require(example['old'] in ('accept','reject','unspecified')
            and example['new'] in ('accept','reject') and example['old']!=example['new']
            and example['criterion'] in entry['previous_criteria'], 'incorrect retirement')
    require(all(meaningful(example[k]) for k in ('input','old','new'))
            and example['old'] != example['new'] and entry['reason'] == example['input']
            and not entry['reason'].lower().startswith('no change'), 'incorrect retirement')


def previous_links(key,entry,previous_register,removed,owners):
    """@satisfies REQ-WS-000-178"""
    prior_key = entry.get('replaces',key)
    old_blocks = previous_register['entries'][prior_key]['criterion_digests']
    require(entry['previous_criteria'] == list(old_blocks), 'incorrect historical criteria')
    links = entry['changes']['correspondence']
    require(list(links)==list(entry['criterion_digests']),'incorrect correspondence order')
    if link_reason_needed(old_blocks,links):
        link_reasons(affected_links(old_blocks,links),entry.get('link_reasons',{}))
    require(entry['changes'] == block_changes(old_blocks, entry['criterion_digests'],links),
            'incorrect changes')
    require((prior_key in removed or prior_key == key) and owners[prior_key] == entry['owner'] and
            entry['affected'] == list(entry['criterion_digests']), 'replacement criteria')


def check_owners(register,previous_register,groups,owners,retired):
    """@satisfies REQ-WS-000-193"""
    kept,removed,replacements,_ = groups
    data = {'Compatibility':register['compatibility']}
    for key in register['entries']:
        entry = register['entries'][key]
        name = entry['owner']
        if key in kept:
            require(visible(entry.get('retention_basis')) and entry['retention_basis'].startswith(name+' ') and entry.get('retention_basis') == entry['reason'] and 'replaces' not in entry,
                    'incorrect retention')
        if key in replacements:
            replacement_example(entry,data)
        if key in replacements | kept:
            previous_links(key,entry,previous_register,removed,owners)
        require(meaningful(entry['reason']) and name in NAMES, 'missing owner or reason')
        old = owners.get(key)
        require(identifier(1, 0 if old is None else NAMES.index(old)+1,
                           NAMES.index(name)+1, key in retired), 'wrong owner')
    require({owners[k] for k in removed} == {register['entries'][k]['owner'] for k in replacements},
            'incorrect replacement')


def assertion_binding(tests,name,key):
    """@satisfies REQ-WS-000-194"""
    test = tests.get('test_'+name)
    require(test and ast.get_docstring(test) == key and any(
        isinstance(call, ast.Call) and ast.unparse(call.func) == 'w.'+name
        for call in ast.walk(test)), f'test binding {key}')
    direct = [stmt for stmt in test.body if isinstance(stmt, ast.Expr)
              and isinstance(stmt.value, ast.Call) and stmt.value.args
              and ast.unparse(stmt.value.func) in ('self.assertTrue', 'self.assertFalse')
              and isinstance(stmt.value.args[0], ast.Call)
              and ast.unparse(stmt.value.args[0].func) == 'w.'+name]
    require(direct, f'missing direct assertion for {key}')
    return test


def trace_binding(rows,key):
    """@satisfies REQ-WS-000-194"""
    links = [row for row in rows if row.get('requirementId') == key]
    require(len(links) == 1 and links[0].get('component') == COMPONENT
            and links[0].get('testCategories') == 'unit' and links[0].get('testTargets') == 'draft_unit'
            and links[0].get('runtimeTest') == TESTS, f'invalid trace {key}')
    require(links[0].get('smtProof') == PROOFS and links[0].get('status') == 'verified',
            f'missing decision proof {key}')
    return links


def history(root, text, rules, register):
    """@satisfies REQ-WS-000-178 REQ-WS-000-193 REQ-WS-000-197"""
    owners, previous, retired = register_history(root, register['history'])
    data = change_header(text,register)
    groups = []
    for field in ('Retained', 'Retired', 'Replacement', 'Additional'):
        keys = ['REQ-WS-000-'+n for n in re.findall(r'`(\d{3,})`', data.get(field, ''))]
        require(len(keys) == len(set(keys)), 'duplicate identifier in record')
        groups.append(set(keys))
    kept, removed, replacements, added = groups
    old_ids, new_ids = [re.findall(r'`(\d{3,})`', data[field]) for field in ('Retired', 'Replacement')]
    require(len(old_ids) == len(new_ids) and all(
        register['entries']['REQ-WS-000-'+new]['replaces'] == 'REQ-WS-000-'+old
        for old, new in zip(old_ids, new_ids)), 'wrong replacement order')
    active = {key for key, _ in rules.values()}
    require(len(active) == len(rules), 'duplicate identifier')
    require(not active.intersection(retired | removed), 'retired identifier')
    expected = register['entries'].keys()
    prior = register['history']['0.15']['digest']
    require(assignment_files(register['assignment_sources'],root/PREVIOUS,[]),'wrong previous digest')
    archive = (root/ARCHIVE).read_bytes().split(b'## verification/ws000-register.json\n\n',1)[1]
    payload = archive.split(b'~~~~~~~~\n',2)[1]
    require(hashlib.sha256(payload).hexdigest() == '0202ac0b501aefcb2976323f4cba7a08dd074aecec771b07e57073572dec4007', 'wrong archived register')
    previous_register = decode_record(payload)
    require(previous_register['text'] == prior, 'wrong previous digest')
    require(change(data.get('Previous digest'), f'`{prior}`', len(expected-active), len(active-expected)),
            'incorrect identifiers or previous digest')
    require(kept == active & previous and removed == previous-active and not replacements & added
            and replacements | added == active-previous
            and set(register['retired']) == retired | removed, 'incorrect change list')
    maximum = max(int(k.split('-')[-1]) for k in owners)
    require(all(int(k.split('-')[-1]) > maximum for k in active-previous), 'serial number reused')
    check_owners(register,previous_register,groups,owners,retired)


def affected_links(old,links):
    """@satisfies REQ-WS-000-178"""
    pairs = [(new,ref) for new,refs in links.items() for ref in refs]
    rank = {key:i for i,key in enumerate(old)}
    return {new for i,(new,ref) in enumerate(pairs) if len(links[new])>1 or any(
        i!=j and (i-j)*(rank[ref]-rank[other])<=0 for j,(_,other) in enumerate(pairs))}


def link_reasons(keys,reasons):
    """@satisfies REQ-WS-000-178"""
    require(set(keys)==reasons.keys() and all(map(meaningful,reasons.values())),'missing link reason')


def link_reason_needed(old,links):
    """@satisfies REQ-WS-000-178"""
    chain = [key for refs in links.values() for key in refs]
    return any(len(refs)>1 for refs in links.values()) or chain != [key for key in old if key in chain]


def block_changes(old, new, links=None):
    """@satisfies REQ-WS-000-178"""
    matches = {b:[a for a in old if old[a]==new[b]] for b in new}
    if links is None:
        links = matches
    require(links.keys()==new.keys(),'incomplete correspondence')
    for key, refs in links.items():
        require(type(refs) is list and len(set(refs))==len(refs) and set(refs)<=old.keys(),
                'invalid correspondence')
        require(not matches[key] or set(refs).intersection(matches[key]),'wrong correspondence')
    reverse = {a:[b for b in new if a in links[b]] for a in old}
    return dict(correspondence=links,reverse=reverse,added=[b for b in new if not links[b]],
                removed=[a for a in old if not reverse[a]],
                changed=[[a,b] for b in new for a in links[b] if old[a]!=new[b]])


def criteria(text, register, rules):
    """Check the actual table and paragraph text against the independent register.
    @satisfies REQ-WS-000-162 REQ-WS-000-160"""
    require([list(pair) for pair in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text)]
            == register['references'], 'incorrect reference')
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, block in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = register['entries'][key]
        paragraphs = blocks(block,section)
        actual = {f'{key}/{i}':hashlib.sha256(part.encode()).hexdigest()
                  for i, part in enumerate(paragraphs, 1)}
        require(entry['section']==int(section), 'wrong proof section')
        require(actual == entry['criterion_digests'] and sentence == entry['sentence'],
                f'criterion changed without register update {key}')


def bindings(root, rules, register):
    """Bind each trace to a specific function call, proof and executable test.
    @satisfies REQ-WS-000-194 REQ-WS-000-195
    """
    traces = (root / TRACES).read_text()
    rows = [fields(block) for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces)]
    require(len(rows) == len(rules), 'incorrect trace count')
    tree = ast.parse((root / PROOFS).read_text())
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == 'verify']
    tests = {node.name: node for node in ast.walk(ast.parse((root / TESTS).read_text()))
             if isinstance(node, ast.FunctionDef)}
    require('test_boundary_examples' in tests,'missing boundary test')
    require(len(calls) == len(rules), 'proof binding count')
    for section, (key, _) in rules.items():
        number = int(section)
        entry = register['entries'][key]
        name = entry['owner']
        require(SERIALS[NAMES.index(name)] == int(key.split('-')[-1]) and entry['test'] == 'test_'+name, 'incorrect binding')
        links = trace_binding(rows,key)
        matching_calls = [node for node in calls if ast.literal_eval(node.args[0]) == number]
        require(len(matching_calls) == 1 and ast.unparse(matching_calls[0].args[1]) == 'rules.'+name
                and '@satisfies '+key in getattr(_w, name).__doc__, f'proof binding {key}')
        args = matching_calls[0].args[2].elts
        require(len(args) == len(entry['parameters']) and all(isinstance(a, ast.Name) for a in args)
                and len(set(a.id for a in args)) == len(args), f'proof domain {key}')
        test = assertion_binding(tests,name,key)
        proof_name = matching_calls[0].args[1].attr
        test_serial = int(ast.get_docstring(test).split('-')[-1])
        require(evidence(len(links), NAMES.index(name)+1, NAMES.index(proof_name)+1,
                         SERIALS.index(test_serial)+1), 'wrong link')


def verb_results(verb):
    """@satisfies REQ-WS-000-193. Historical source profiles in sections 3 of 0.10 and 0.11."""
    return tuple('accept' if verb==expected else 'reject' for expected in ('must','shall','shall'))


def comparison_record(root,register):
    """@satisfies REQ-WS-000-193"""
    rows = []
    for entry in register['entries'].values():
        if 'difference' in entry:
            example = entry['difference']
            rows.append("| `{criterion}` | {old} | `{new_criterion}` | {new} | {input} |".format(**example))
    limits=re.findall(r'Allow (\d+) seconds for the (?:complete proof|combined proof)',(root/GUIDE).read_text())
    require(limits==['180','90'],'incorrect guide limit')
    guide = (root/GUIDE).read_text().split('**Replacement comparisons**',1)[-1]
    actual = [line for line in guide.splitlines() if line.startswith('| `REQ-WS-000-')]
    require(rows == actual, 'incorrect comparison record')
    profiles = [verb_results(verb) for verb in ('must','shall')]
    for issue,results in zip(('0.10','0.11','0.12'),zip(*profiles),strict=True):
        archive = (root / {'0.10':TENTH,'0.11':ELEVENTH,'0.12':TWELFTH}[issue]).read_text()
        expected = ('must','shall')[results.index('accept')]
        require(all(' '+expected+' ' in sentence for _,sentence in extract(archive,'WS-000').values()),'verb comparison')
        require(f'For {issue}, {results[0]} `must` and {results[1]} `shall`.' in guide,'verb comparison')
    differences=[e['difference'] for e in register['entries'].values() if 'difference' in e]
    require(differences==register['replacement_plan'],'incorrect comparison record')
    for example in register['replacement_plan']:
        entry=register['entries'][example['new_criterion'].split('/')[0]]
        require(example==entry['difference'],'incorrect comparison record')


def replacement_order(text,register):
    """@satisfies REQ-WS-000-193"""
    record=change_header(text,register)
    for field,ref in [('Retired','criterion'),('Replacement','new_criterion')]:
        serials=re.findall(r'`(\d+)`',record[field])
        require(serials==[row[ref].split('/')[0][-3:] for row in register['replacement_plan']],'replacement order')


def language_inventory(output):
    """@satisfies REQ-WS-000-194"""
    planned=set(re.findall(r'^## (\S+\.(?:py|sysml|cpp|hpp))$',Path(ARCHIVE).read_text(),re.M))
    planned.update(('SPEC.md','WS-000.md',GUIDE,'WS-001.md','verification/WS-001.md',
                    'models/sysml/warspite_architecture.sysml',
                    'verification/contracts_trials.py','verification/record_history.py',
                    'verification/ws000_audit.py','verification/ws000_review.py',
                    'verification/smt/i64_arithmetic.py','verification/smt/f64_finite.py',
                    'verification/smt/composite_snapshot.py','verification/smt/match_determinism.py',
                    'verification/smt/capability_boundary.py',
                    'verification/smt/collection_bounds.py','verification/smt/structural_equality.py',
                    'verification/smt/bytes_utf8.py',
                    'verification/smt/canonical_map.py',
                    'verification/smt/bytecode_verifier.py',
                    'verification/smt/backend_equivalence.py',
                    'src/compiler/runtime.hpp','src/compiler/runtime_collections.hpp',
                    'src/compiler/ir.hpp','src/compiler/bc_format.hpp',
                    'src/compiler/bc_flow.hpp','src/compiler/bc_verify.hpp',
                    'src/compiler/vm_values.hpp','src/compiler/vm_ops.hpp',
                    'src/compiler/vm_exec.hpp','src/compiler/vm_json_parse.hpp',
                    'src/compiler/vm_stdio.hpp','src/compiler/vm_out_json.hpp',
                    'src/compiler/lexer.hpp',
                    'src/compiler/types.hpp','src/compiler/expr.hpp',
                    'src/compiler/collections.hpp',
                    'src/compiler/calls.hpp','src/compiler/parser.hpp',
                    'tests/host/vm_verifier.hpp','tests/warspite_boundary.py',
                    'tests/warspite_gen.py','tests/warspite_oracle.py','tests/warspite_vm.py',
                    'WS-002.md','verification/WS-002.md',
                    'models/sysml/benchmark_requirements.sysml',
                    'models/sysml/scene_requirements.sysml', 'models/sysml/scene_verification.sysml',
                    'verification/scene-profile.md', 'models/sysml/history_requirements.sysml',
                    'models/sysml/history_verification.sysml','verification/history-profile.md', 'models/sysml/benchmark_verification.sysml',
                    'verification/smt/benchmark_isolation.py',
                    'verification/smt/outcome_taxonomy.py',
                    'verification/smt/runtime_statistics.py',
                    'benchmarks/corpus.py','benchmarks/tasks_ab.py',
                    'benchmarks/tasks_cd.py','benchmarks/tasks_ef.py',
                    'benchmarks/scorer.py','benchmarks/runtime.py',
                    'benchmarks/runner.py','test_benchmarks.py',
                    *(f'tests/ws000_cases_{c}.py' for c in 'abcde')))
    planned.discard('verification/smt/memory.py')
    plan=tomllib.loads(Path('vanguard.toml').read_text())['ste100']
    actual={path for path in plan['markdown_files'] if Path(path).is_file()}
    for entry in plan['comment_targets']:
        for ext in entry['extensions']:
            actual.update(str(p) for p in Path(entry['dir']).rglob('*'+ext))
    for roots,ext in [('sysml_doc_roots','.sysml'),('python_roots','.py')]:
        for root in map(Path,plan[roots]):
            actual.update(str(p) for p in ([root] if root.is_file() else root.rglob('*'+ext)))
    require(actual==planned and len(actual)==92,'language inventory')
    require(re.fullmatch(rb'ASD-STE100 check passed \(92 files, [1-9]\d* sentences checked\)\.',output.strip()),
            'language inventory')


def apply_reviewed_vanguard(expected):
    """Apply the reviewed assurance policies.
    @satisfies REQ-WS-000-194
    """
    expected['code_standards'].update(forbid_void_cast_calls=True,forbid_overflow_prone_ceil_div=True)
    expected['proofs'].update(bmc_overflow_check=True,bmc_unsigned_overflow_check=True,max_bmc_mutator_waivers=0)
    expected['sanitisers'].update(forbid_ndebug_in_sanitisers=True,require_unsigned_overflow_sanitiser=True,
                                  require_stateful_differential_fuzz=True,min_stateful_fuzz_runs=5000)
    expected['testing'].update(require_resilience_rollback_gates=True,min_resilience_fault_gates=1)
    for target in [*expected['sanitisers']['test_suites'],*expected['sanitisers']['fuzz_targets']]:
        flags=[flag.replace('address,undefined','address,undefined,unsigned-integer-overflow') for flag in target['flags']]
        idx=flags.index('-std=c++23')+1
        flags.insert(idx,'-stdlib=libc++')
        target['flags']=flags
    for target in expected['sanitisers']['fuzz_targets']:
        target['kind']='stateful_differential'
    for gate in expected['testing']['gates']:
        if gate['id']=='draft_resilience':
            gate['fault_injection']=True
    gates=expected['testing']['gates']
    index=next(i for i,gate in enumerate(gates) if gate['id']=='draft_system')
    gates.insert(index+1,{
        'id':'accessibility_svg_diagrams','category':'accessibility','driver':'svg_accessibility',
        'svg_roots':['docs/assets'],'require_aria':True,'check_cvd':True,'min_font_px':10.5,
        'min_text_contrast':4.5,'min_large_text_contrast':3.0,'min_ui_contrast':3.0,'min_cvd_delta':30.0,
        'allowed_palette':[
            '#0b121c','#0f1a28','#0a111a','#132539','#0e1b2a','#17324b','#112639',
            '#e6f4ff','#f0f8ff','#9ec2dc','#b4cfe2','#38bdf8','#f5b041','#8aa4bf',
        ],
    })
    expected['environment']={
        'provider':'oci','runtime':'podman','platform':'linux/amd64','require_for_release':False,
        'image':'localhost/warspite-verify@sha256:10e2e2115d7ccd0fb1af4c737fb5912a0879dfce48bed565bcea86662975a3d6',
        'resources':{'cpus':4,'memory_bytes':8000000000,'pids_limit':2048},
    }


def application_plan(expected):
    """@satisfies REQ-WS-000-194. Require measured probe executions."""
    expected["ste100"]["markdown_files"].extend(["verification/history-profile.md", "verification/scene-profile.md"])
    expected["testing"]["gates"].append({
        "id": "history_contract", "category": "integration", "driver": "command",
        "cmd": ["node", "tests/history.mjs", "{build_dir}/warspite"],
        "stdout_regex": "PASS history contract", "min_tests": 96,
        "tests_run_regex": "PASS history contract ([0-9]+)",
    })
    expected["testing"]["gates"].append({
        "id": "wsbc_compatibility", "category": "integration", "driver": "command",
        "cmd": ["node", "verification/wsbc/replay.mjs", "{build_dir}/warspite"],
        "stdout_regex": "PASS WSBC v1", "min_tests": 19,
        "tests_run_regex": "PASS WSBC v1 ([0-9]+)",
    })
    expected["testing"]["gates"].append({
        "id": "scene_contract", "category": "integration", "driver": "command",
        "cmd": ["node", "tests/scene.mjs", "{build_dir}/warspite"],
        "stdout_regex": "PASS scene contract", "min_tests": 12,
        "tests_run_regex": "PASS scene contract ([0-9]+)",
    })


def testing_plan(text):
    """@satisfies REQ-WS-000-194 REQ-WS-000-189. Pin the independent previous plan."""
    archive=Path(ARCHIVE).read_bytes().split(b'## vanguard.toml\n\n',1)[1]
    raw=archive.split(b'~~~~~~~~\n',2)[1]
    require(hashlib.sha256(raw).hexdigest()=='2b9a343c2550f6aa4a7a7fe8cfd17923ca25fb6583a3c16fe807573906deaeb3',
            'incorrect archived testing plan')
    expected=tomllib.loads(raw.decode().replace('min_tests = 332','min_tests = 373'))
    for gate in expected['testing']['gates']:
        if gate['id']=='compiler_ctest':
            gate['label']='compiler'
    expected['hooks']={
        'build_dir':'build',
        'pre_commit':{'gates':['format','ste100','code-standards','dag']},
        'commit_msg':{'gates':['commit-report']},
        'pre_push':{'gates':['sysml-verify']},
    }
    # Note: keep this adjacent to WS-000.md for test_13_f01.
    expected['ste100']['markdown_files'].extend(['WS-001.md','verification/WS-001.md','WS-002.md','verification/WS-002.md'])
    expected['ste100']['comment_targets'][1]['extensions'].append('.hpp')
    expected['format']['targets'][1]['extensions'].append('.hpp')
    expected['ste100']['python_roots'].extend(['tests','benchmarks','test_benchmarks.py'])
    expected['code_standards']['python_roots'].extend(['tests','benchmarks','test_benchmarks.py'])
    expected['traceability']['impl_roots'].append('benchmarks')
    expected['traceability']['python_symbol_roots'].append('benchmarks')
    expected['code_standards']['py_max_file_lines']=800
    expected['code_standards']['cpp_max_file_lines']=800
    expected['code_standards']['enforce_in_sysml_verify']=True
    expected['dag']={'sysml_file':'models/sysml/warspite_architecture.sysml'}
    expected['proofs']['timeout_s']=180
    expected['sanitisers']['require_all_fuzz_glob']='tests/fuzz/*.cpp'
    expected['sanitisers']['require_fuzz_assertions']=True
    apply_reviewed_vanguard(expected)
    b_scope=[f'benchmarks/{n}.py' for n in ('corpus','tasks_ab','tasks_cd','tasks_ef','scorer','runtime','runner')]
    bench_gates=[
        {'id':'benchmark_coverage','category':'coverage','driver':'python_coverage','scope_dirs':b_scope,
         'targets':['test_benchmarks'],'min_tests':8,'min_line_pct':85,'min_function_pct':90,'min_branch_pct':70,
         'min_file_line_pct':80,'min_file_function_pct':85,'min_file_branch_pct':60},
        {'id':'benchmark_system','category':'system','driver':'python_unittest','targets':['test_benchmarks'],'min_tests':8},
        {'id':'benchmark_runtime_smoke','category':'performance','driver':'command',
         'cmd':['{python}','-m','benchmarks.runner','--mode','runtime','--profile','ci-smoke'],
         'stdout_regex':r'\[PASS\] runtime ci-smoke','max_wall_s':30.0,'max_rss_kb':800000},
    ]
    gates=expected['testing']['gates']
    cov_idx=next(i for i,g in enumerate(gates) if g['id']=='draft_coverage')
    gates[cov_idx:cov_idx]=bench_gates
    application_plan(expected)
    for gate in gates:
        if gate['id']=='draft_coverage':
            gate['scope_dirs']=[f'verification/{n}.py' for n in ('ws000','ws000_audit','ws000_review','record','contracts','record_history','contracts_trials')]
            gate['min_file_line_pct'],gate['min_file_function_pct'],gate['min_file_branch_pct']=60,60,40
    require(json.dumps(tomllib.loads(text),sort_keys=True)==json.dumps(expected,sort_keys=True),'incorrect testing plan')


def audit_draft(root: Path):
    """Check the exact issue before the proof run. No release authority.
    @satisfies REQ-WS-000-048 REQ-WS-000-162 REQ-WS-000-196
    """
    testing_plan(Path("vanguard.toml").read_text())
    raw_bytes = (root / 'WS-000.md').read_bytes()
    require(b'\r' not in raw_bytes, 'criterion line ending')
    text = raw_bytes.decode('utf-8')
    require(text.startswith('# `WS-000` · How to write and change Warspite standards\n\n'
                            '**Issue 0.16 · Draft**\n') and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    raw = extract(text, 'WS-000')
    require(set(raw) == {str(i) for i in range(1, len(SERIALS)+1)}, 'wrong clause set')
    register = decode_record((root / REGISTER).read_bytes())
    history(root, text, raw, register)
    comparison_record(root,register)
    replacement_order(text,register)
    content(text)
    rules = references(text, (root / MODEL).read_text(), 'WS-000', '0.16', 'WS-000.md')
    criteria(text, register, rules)
    bindings(root, rules, register)
    for entry in register['entries'].values():
        cases = entry['cases']
        require(type(entry['assertions']) is int,'wrong assertion count')
        require(len({case['id'] for case in cases}) == len(cases) == entry['assertions'] > 0
                and all(meaningful(case['id']) for case in cases), 'invalid assertion identifiers')
    require(hashlib.sha256(raw_bytes).hexdigest() == register['text'], 'unregistered source change')
    for operation, cases in {'version':range(6), 'release':range(1,5)}.items():
        items = 'Input Execution Result Limit Error Verification'.split()
        keys = [(operation, str(i), item) for i in cases for item in items]
        coverage(keys, [((operation, case, item), value, '')
                        for case, row in register['operations'][operation].items()
                        for item, value in row.items()])
    validate_operations(register['operations'],register['examples'])
    validate_limits(register)
    archive=(root/ARCHIVE).read_bytes().split(b'## verification/ws000-register.json\n\n',1)[1]
    prior=decode_record(archive.split(b'~~~~~~~~\n',2)[1])
    for key,entry in register['entries'].items():
        require(json.dumps(entry['cases'],sort_keys=True)==json.dumps(
            prior['entries'][entry.get('replaces',key)]['cases'],sort_keys=True),'permanent case')
    from verification.contracts import verify_plan
    verify_plan(register,prior)
    validate_release_samples(register)
    validate_outputs(register)
    validate_conflicts(register)
    return {key for key, _ in rules.values()}


def correction_matches(register,item):
    """@satisfies REQ-WS-000-190"""
    entries=register['entries']
    old=item.get('previous_criteria',[])
    refs=item.get('criteria',[])
    links={k:v for e in entries.values() for k,v in e['changes']['correspondence'].items()}
    changed={b for e in entries.values() for _,b in e['changes']['changed']}
    if refs!=[ref for ref in links if ref in refs] or not set(refs)<=links.keys() or old!=[a for b in refs for a in links[b]]:
        return False
    parts=re.split(r'^## (\d+)\. [^\n]+\n',Path('WS-000.md').read_text(),flags=re.M)
    texts={body.split('`')[1]+'/'+str(i):part for sec,body in zip(parts[1::2],parts[2::2],strict=True)
           for i,part in enumerate(blocks(body,sec),1)}
    return bool(changed.intersection(refs)) and item.get('correction')=='\n\n'.join(texts[b] for b in refs if b in changed)


def validate_conflicts(register):
    """@satisfies REQ-WS-000-190"""
    old = {ref for e in register['entries'].values() for ref in e.get('previous_criteria',[])}
    current = {ref for e in register['entries'].values() for ref in e['criterion_digests']}
    for conflict in register['conflicts']:
        require(correction_matches(register,conflict),'unresolved conflict')
        previous = set(conflict.get('previous_criteria',[]))
        require(len(previous)>=2 and previous<=old and conflict.get('criteria')
                and set(conflict['criteria'])<=current and conflict.get('source')==register['history']['0.15']['digest']
                and conflict.get('corrected')==register['text'] and person(conflict.get('editor'))
                and meaningful(conflict.get('correction')) and conflict.get('resolution')=='corrected',
                'unresolved conflict')
    check_proposal(register,old,current)


def check_proposal(register,old,current):
    """@satisfies REQ-WS-000-190"""
    proposal = register['draft_conflict']
    require(proposal['source']==register['history']['0.15']['digest'] and proposal['corrected']==register['text']
            and proposal['previous_criteria']==['REQ-WS-000-191/14','REQ-WS-000-191/16']
            and set(proposal['previous_criteria'])<=old and set(proposal['criteria'])<=current
            and proposal['criteria']==['REQ-WS-000-201/14','REQ-WS-000-201/16']
            and correction_matches(register,proposal) and proposal['status']=='pending editor decision',
            'incorrect draft conflict')


def draft_resolution(source,corrected,decision):
    """Compare a separate resolution with two revisions of the same issue.
    @satisfies REQ-WS-000-190"""
    old,new = extract(source.decode(),'WS-000'),extract(corrected.decode(),'WS-000')
    require(source!=corrected and old.keys()==new.keys() and
            source.splitlines()[2]==corrected.splitlines()[2],'different issue')
    require(person(decision['editor']) and meaningful(decision['correction'])
            and decision['resolution']=='corrected','unresolved conflict')
    affected = []
    orders=[]
    for raw,field,refs in [(source,'source','previous_criteria'),(corrected,'corrected','criteria')]:
        parts = re.split(r'^## (\d+)\. [^\n]+\n',raw.decode(),flags=re.M)
        rules = extract(raw.decode(),'WS-000')
        keys = {rules[sec][0]+'/'+str(i):block for sec,body in zip(parts[1::2],parts[2::2],strict=True)
                for i,block in enumerate(blocks(body,sec),1)}
        require(hashlib.sha256(raw).hexdigest()==decision[field] and set(decision[refs])<=keys.keys()
                and len(set(decision[refs]))>=(2 if field=='source' else 1),'conflict revision')
        affected.append({ref:keys[ref] for ref in decision[refs]})
        orders.append([k for k in keys if k in decision[refs]])
    before,after = affected
    require(decision['criteria']==decision['previous_criteria'] and len(after)==len(decision['criteria']), 'unrelated correction')
    require(orders==[list(before),list(after)],'incorrect source order')
    require(any(text != before[key] for key,text in after.items()),'unchanged conflict')
    require(decision['correction']=='\n\n'.join(t for k,t in after.items() if t!=before[k]),'correction text')


OUTPUTS = {'document': 'Source reference', 'identifier': 'Identifier decision', 'obligation': 'Requirement sentence', 'complete': 'Operation table', 'writing': 'Language check', 'matching': 'Source link', 'evidence': 'Evidence link', 'proof': 'Proof result', 'change': 'Change record', 'release': 'Eligibility decision', 'version': 'Version selection', 'partition': 'Case result', 'executed': 'Assertion record', 'domain': 'Solver log', 'appointed': 'Appointment decision', 'stages': 'Run receipt', 'authority': 'Conflict resolution', 'closure': 'Accepted events', 'duty': 'Duty decision', 'language': 'Passage decision', 'launch_plan': 'Launch comparison', 'audit': 'Audit copy'}


def validate_outputs(register):
    """@satisfies REQ-WS-000-160 REQ-WS-000-202"""
    for row in register['entries'].values():
        require(meaningful(row['output']),'missing first output')
    key = 'REQ-WS-000-048'
    entry = register['entries'][key]
    example = register['encoding'][4]['record'][key]
    require(example['output']==entry['output'] and example['action']==entry['sentence']
            and example['criteria']==dict.fromkeys(entry['criterion_digests'],'approve')
            and type(example['count']) is int and example['count']==1 and meaningful(example['reason']),
            'wrong duty example')
    require(all(row['output']==OUTPUTS[row['owner']] for row in register['entries'].values()),'owner output')


def validate_limits(register):
    """@satisfies REQ-WS-000-194"""
    limits = register['limits']
    boundary_targets(register,limits)
    names = [case['id'] for row in register['entries'].values() for case in row['cases']]
    names.extend(register['boundary_examples'])
    require(all(map(visible,names)),'case name')
    require(len(names)==len(set(names)),'duplicate case')
    require(visible(limits['solver_time'].get('exclusion')) and
            visible(limits['version_components'].get('upper_exclusion')),'boundary exclusion')
    for key,limit in [('review_integer',2**63-1),('passage_bytes',len(Path('WS-000.md').read_bytes()))]:
        row = limits[key]
        require(type(row['lower']) is int and type(row['upper']) is int
                and all(type(v) is int for v in row['values']) and row==dict(lower=0,upper=limit,test='test_08_boundary',values=[-1,0,1,limit-1,limit,limit+1])
                and 'test_ws000.Rules.test_08_boundary' in register['tests']['draft'],'incorrect boundary')
    table = {case['id']:case for entry in register['entries'].values() for case in entry['cases']}
    range_cases(limits,table)
    adjacent_cases(register,limits,table)


def boundary_targets(register,limits):
    """@satisfies REQ-WS-000-194"""
    for row in limits.values():
        for field in ('lower','upper','count','milliseconds'):
            if field in row:
                require(type(row[field]) is int, 'incorrect boundary')
    targets = {'reference':'document','instruction_words':'writing','description_words':'writing',
               'paragraph_sentences':'writing','single_case':'partition','reviewers':'boundary_examples',
               'version_components':'boundary_examples','digest_digits':'boundary_examples'}
    owners = {entry['owner']:entry['cases'] for entry in register['entries'].values()}
    for key,target in targets.items():
        row = limits[key]
        cases = ({c['id'] for c in owners[target]} if target in owners else register['boundary_examples'].keys())
        require(row['test']=='test_'+target and set(row['cases'])<=cases
                and 'test_ws000.Rules.'+row['test'] in register['tests']['draft'],'wrong boundary target')


def range_cases(limits,table):
    """@satisfies REQ-WS-000-194"""
    for name, field, upper, flag in [('instruction_words','words',20,True),
                                     ('description_words','words',25,False),
                                     ('paragraph_sentences','sentences',6,None),
                                     ('reference','recorded',2**256,None)]:
        row = limits[name]
        require(row['lower'] == 1 and row['upper'] == upper, 'incorrect boundary')
        for case_id, value in zip(row['cases'],(0,1,2,upper-1,upper,upper+1),strict=True):
            case = table[case_id]
            inputs = case['input']
            require(inputs[field] == value and (flag is None or inputs['instruction'] is flag)
                    and case['expected'] is (1 <= value <= upper), 'wrong boundary case')


def adjacent_cases(register,limits,table):
    """@satisfies REQ-WS-000-194"""
    require(set(limits) == {'reference','instruction_words','description_words','paragraph_sentences',
                            'digest_digits','single_case','reviewers','version_components','solver_time','review_integer','passage_bytes'},
            'boundary inventory')
    for name, field, count in [('digest_digits','digits',64),('reviewers','count',2),
                               ('version_components','minor',0),('single_case','cases',1)]:
        for case_id, value in zip(limits[name]['cases'],range(count-1,count+2),strict=True):
            case = table.get(case_id) or register['boundary_examples'][case_id]
            require(type(case['input'][field]) is int and case['input'][field]==value
                    and case['expected'] is (value==count or (name=='version_components' and value>0)),
                    'incorrect boundary example')
    require(limits['digest_digits']['count'] == 64 and limits['single_case']['count'] == 1
            and limits['reviewers']['count'] == 2 and limits['version_components']['lower'] == 0
            and limits['solver_time']['milliseconds'] == 2000, 'incorrect boundary')


def check_version_fields(state,row):
    """@satisfies REQ-WS-000-128"""
    labels = (
        'No assignment, base 0.0.',
        'Revision of an open assignment.',
        'New draft before a release.',
        'Compatible new draft after release.',
        'Incompatible new draft after release.',
        'Incorrect syntax, state or base.',
    )
    require(row['Input']==labels[state]+' The base is a pair of nonnegative integers unless the input is incorrect.'
            and row['Execution']=='Read assignment history. Select the state before arithmetic.'
            and row['Limit']=='No machine bound. Reject negative components or a zero base outside state 0.'
            and row['Error']=='Reject syntax before state and state before arithmetic. Preserve history.','version operation fields')


def validate_operations(operations, examples):
    """@satisfies REQ-WS-000-128"""
    formulas = ['0.1', 'major.minor', 'major.(minor+1)', 'major.(minor+1)', '(major+1).0', 'error']
    require(set(examples)==set(map(str,range(6))), 'version example count')
    for state, formula in enumerate(formulas):
        row = operations['version'][str(state)]
        check_version_fields(state,row)
        sample = examples[str(state)]
        base, result = sample['base'], sample['result']
        for pair in ([base,result] if state < 5 else [base]):
            require(type(pair) is list and len(pair)==2 and all(type(v) is int for v in pair),
                    'version example type')
        if state == 5:
            require(result == 'error' and base == [1,2] and _w.version_state('released',True,True,False)==5
                    and row['Verification']=='Reject a revision of a released issue.', 'version example error')
        else:
            require(version(*base,*result,state) and row['Verification'] ==
                    f'Test {base[0]}.{base[1]} for {result[0]}.{result[1]}.', 'version example mismatch')
        require(row['Result'] == formula + ' with unchanged input history', 'version operation result')
    check_release_operations(operations)


def check_release_operations(operations):
    """@satisfies REQ-WS-000-128"""
    for number in range(1, 5):
        row = operations['release'][str(number)]
        require(row['Execution']=='Read evidence first. On success, record the submission and valid events before publication. Apply section 10.'
                and row['Limit']=='One complete run, two different reviewers, zero open defects. Reject any shortfall.'
                and row['Error']=='Preserve the source. On history failure, deny permission without a new event. On publication failure, keep the saved history.',
                'release operation fields')
        actual = priority(number == 1, number == 2, number == 3)
        action = 'Block permission.' if actual < 4 else 'Permit the editor to issue the record.'
        require(row['Result'] == f'Write priority {actual}. {action}' and
                row['Verification'].endswith(f'Expect priority {actual}.'), 'release operation result')


def validate_release_samples(register):
    """@satisfies REQ-WS-000-128"""
    labels = ['bad evidence','good evidence and bad reviews',
              'good evidence and reviews with an open or lost defect','complete evidence, approvals and closure']
    require(set(register['release_examples'])==set('1234'),'release example count')
    for index,label in enumerate(labels,1):
        sample = register['release_examples'][str(index)]
        require(set(sample)=={'flags','source','history','permission'},'release operation fields')
        flags = sample['flags']
        require(type(flags) is list and len(flags)==3 and all(type(v) is bool for v in flags),
                'release flag type')
        result = priority(*flags)
        row = register['operations']['release'][str(index)]
        require(result==index and flags==[index==i for i in (1,2,3)]
                and row['Input']=='File records and history with '+label
                and row['Verification']==f'Test {label}. Expect priority {result}.'
                and sample['permission'] is (result==4) and sample['source']=='unchanged'
                and sample['history']==('unchanged' if result==1 else 'retain submission'),
                'release operation result')


