"""WS-000 sections 1, 7, 9 and 10. Bind a completed run to its inputs."""
import hashlib
import fcntl
import tomllib
import shutil
import shlex
from verification import contracts, ws000 as rules
import json
import os
import platform
import subprocess
import sys
import uuid
import re
from pathlib import Path

from verification.ws000 import decode_record, audit_draft, reviewed, priority, stages

CHECKS = ['standard', 'ste100', 'regression', 'configure', 'compile', 'symbols',
          'sysml-verify', 'conformance']
EXTRA = ['instrument', 'rebuild', 'sanitised']
REPORTS = ('test_matrix_report.json','python_coverage_summary.json','sysml_verify_report.json',
           'traceability_matrix.md')
directory = Path('build/verification')
report = directory / 'ws000-evidence.json'
logs = directory / 'runs'
proofs = directory / 'ws000-proofs.json'
decision = directory / 'ws000-decision.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    files = [Path(name) for name in ('WS-000.md', 'WS-001.md', 'WS-002.md', 'SPEC.md', 'CMakeLists.txt', 'Doxyfile',
                                      'vanguard.toml', 'verify.sh', 'test_ws000.py',
                                      'test_foundations.py', 'test_warspite.py', 'test_benchmarks.py')]
    for folder in ('models', 'src', 'verification', 'examples', 'tests', 'history', 'benchmarks'):
        files.extend(path for path in Path(folder).rglob('*') if path.is_file()
                     and '__pycache__' not in path.parts and path.name != 'decisions.json')
    return {str(path): digest(path.read_bytes()) for path in sorted(files)}


def compiler_key(cache):
    """REQ-WS-000-189. A missing compiler is an evidence failure."""
    keys = [line.split('=',1)[1] for line in cache if line.startswith('CMAKE_CXX_COMPILER:') and '=' in line]
    if len(keys)!=1 or not keys[0]:
        raise ValueError('missing compiler identity')
    return keys[0]


def compilation_entry(entry,folder):
    source = Path('src/compiler/main.cpp').resolve()
    command = shlex.split(entry['command'])
    if (entry['file']!=str(source) or entry['directory']!=str(folder.resolve())
            or '-c' not in command or command[command.index('-c')+1]!=str(source)):
        raise ValueError('incorrect translation unit')
    compiler = compiler_key((folder/'CMakeCache.txt').read_text().splitlines())
    flags = ['-std=c++23','-Wall','-Wextra','-Wpedantic']
    if folder.name == 'sanitised':
        flags.extend([*contracts.contract()['instrumentation_options'],'-fno-omit-frame-pointer'])
    output = 'CMakeFiles/warspite.dir/src/compiler/main.cpp.o'
    if command != [compiler,*flags,'-o',output,'-c',str(source)] or entry.get('output') != output:
        raise ValueError('incorrect compiler command')
    return entry


def compilations():
    result = {}
    for directory_name in ('build','build/sanitised'):
        folder = Path(directory_name)
        entries = decode_record((folder/'compile_commands.json').read_bytes())
        if not isinstance(entries,list) or len(entries)!=1:
            raise ValueError('translation unit inventory')
        result[directory_name] = compilation_entry(entries[0],folder)
    return result


def versions(full=None):
    tools = decode_record(Path('verification/toolchain.lock').read_text())['tools']
    result = {'lock:'+key: data['version'] for key, data in tools.items()}
    result['python'] = platform.python_version()
    for name in ('node', 'doxygen', 'cmake'):
        result[name] = subprocess.check_output([name, '--version'], text=True).splitlines()[0]
    vg = Path(os.environ.get('VANGUARD_DIR', 'tools/vanguard')).resolve()
    result['vanguard_revision'] = subprocess.check_output(['git','-C',str(vg),'rev-parse','HEAD'],text=True).strip()
    if result['vanguard_revision'] != contracts.contract()['vanguard_revision']:
        raise ValueError('wrong Vanguard revision')
    result['vanguard'] = digest(b''.join(f.read_bytes() for f in [vg/'vanguard.py', *sorted((vg/'vanguard').glob('*.py'))]))
    for folder in ['build', 'build/sanitised'] if (full if full is not None else os.getenv('WARSPITE_SANITISE') == 'ON') else ['build']:
        cache = Path(folder, 'CMakeCache.txt').read_text().splitlines()
        compiler = compiler_key(cache)
        result[folder] = subprocess.check_output([compiler, '--version'], text=True).splitlines()[0]
    return result


def signature(value):
    return digest(json.dumps(value, sort_keys=True).encode())


def commands():
    py = sys.executable
    vg = str(Path(os.environ.get('VANGUARD_DIR', 'tools/vanguard')).resolve() / 'vanguard.py')
    return {
        'standard': [py, '-m', 'verification.standard', '--check'],
        'ste100': [py, vg, 'ste100', '.'],
        'regression': [py, '-m', 'unittest', '-v', 'verification.test_standard'],
        'configure': ['cmake', '-S', '.', '-B', 'build', '-DWARSPITE_SANITISE=OFF','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'],
        'compile': ['cmake', '--build', 'build'],
        'symbols': ['doxygen', 'Doxyfile'],
        'sysml-verify': [py, vg, 'sysml-verify', '.', 'build'],
        'conformance': [py, '-m', 'verification.standard'],
        'instrument': ['cmake', '-S', '.', '-B', 'build/sanitised',
                       '-DWARSPITE_SANITISE=ON', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'],
        'rebuild': ['cmake', '--build', 'build/sanitised', '--clean-first'],
        'sanitised': [py, '-m', 'verification.standard'],
    }


def instrumentation():
    folder = Path('build/sanitised')
    entries = decode_record((folder / 'compile_commands.json').read_text())
    options = contracts.contract()['instrumentation_options']
    build = Path('CMakeLists.txt').read_text()
    declared, = re.findall(r'target_compile_options\(warspite PRIVATE (.*) -fno-omit-frame-pointer\)',build)
    if len(options)!=3 or options!=declared.split():
        raise ValueError('incorrect compiler option plan')
    if not entries or not all(option in item['command'].split()
                                                for item in entries for option in options):
        raise ValueError('missing sanitiser compiler options')
    binary = folder / 'warspite'
    symbols = subprocess.check_output(['nm', str(binary)], text=True)
    if '__asan_init' not in symbols or '__ubsan_handle_' not in symbols:
        raise ValueError('missing sanitiser instrumentation')
    return digest(binary.read_bytes())


def check_execution(output, name, binary, register):
    line, = [line for line in output.splitlines() if line.startswith(b'WS-EXEC ')]
    execution = decode_record(line[8:])
    if execution['modules'] != register['modules']:
        raise ValueError('incorrect module results')
    contracts.membership(register['tests']['all'], execution['tests'])
    observed = re.findall(r'^test_\w+ \(([^)]+)\)',output.decode(),re.M)
    contracts.membership(observed,execution['tests'])
    path = 'build/sanitised/warspite' if name == 'sanitised' else 'build/warspite'
    identity = dict(path=str(Path(path).resolve()), digest=binary)
    contracts.launches(execution['launches'], identity, register['launches'])


def assertion_log(results):
    lines = []
    by_test = {row['test']:(key,row) for key,row in results['proofs'].items()}
    for name in results['tests']:
        method = name.split('.')[-1]
        if method not in by_test:
            continue
        key,row = by_test[method]
        for index,event in enumerate(row['assertions'],1):
            item = dict(key=key,test=method,index=index,run=results['run'],**event)
            del item['id']
            lines.append(json.dumps(item,sort_keys=True))
    return ('\n'.join(lines)+'\n').encode()


def observation_log(results):
    rows = (dict(test=name,methods=results['observations'][name],
                 comparisons=results['comparisons'].get(name.split('.')[-1],[]))
            for name in results['tests'])
    return ''.join(json.dumps(row,sort_keys=True)+'\n' for row in rows).encode()


def observations_match(folder,results):
    return (folder/'observations.jsonl').read_bytes()==observation_log(results)


def search_bytes(events):
    rows = []
    for number,event in enumerate(events,1):
        request = {k:v for k,v in event.items() if k!='outcome'}
        rows.extend([dict(number=number,request=request),dict(number=number,outcome=event['outcome'])])
    return ''.join(json.dumps(row,sort_keys=True)+'\n' for row in rows).encode()


def trace_logs(folder,results):
    return (observations_match(folder,results)
            and (folder/'searches.jsonl').read_bytes()==search_bytes(results['search_log']))


def live_outputs(live,folder):
    names = {name:name for name in REPORTS}
    names.update({'ws000-proofs.json':'proofs.json','ws000-evidence.json':'evidence.json'})
    try:
        return all((live/name).read_bytes()==(folder/saved).read_bytes() for name,saved in names.items())
    except OSError:
        return False


def receipt_path(folder):
    return folder.parent/(folder.name+'.receipt.json')


def archive_files(folder):
    return {str(path.relative_to(folder)):digest(path.read_bytes()) for path in sorted(folder.rglob('*'))
            if path.is_file() and path.relative_to(folder).parts[0] not in ('reviews','recovery')}


def write_receipt(folder,data):
    files = archive_files(folder)
    if data.get('run'):
        required = {'proofs.json','evidence.json','WS-000.md','assertions.jsonl','observations.jsonl'}
        required.update(REPORTS)
        required.add('searches.jsonl')
        if not trace_logs(folder,data['results']):
            raise ValueError('inconsistent observation or search log')
        required.update('inputs/'+name for name in data['inputs'])
        required.update(stage['stage']+'.log' for stage in data['stages'])
        if not required <= files.keys():
            raise ValueError('missing archive output')
    with receipt_path(folder).open('x') as stream:
        json.dump(files,stream,sort_keys=True)


def receipt_matches(folder):
    try:
        return read_object(receipt_path(folder))==archive_files(folder)
    except (OSError,ValueError):
        return False


def archive_outputs(folder,data):
    """Compare the retained outputs with the supplied receipt without live build files."""
    try:
        return (receipt_matches(folder) and digest((folder/'WS-000.md').read_bytes()) == data['inputs']['WS-000.md']
                and signature(read_object(folder/'evidence.json')) == signature(data)
                and signature(read_object(folder/'proofs.json')) == signature(data['results'])
                and (folder/'assertions.jsonl').read_bytes() == assertion_log(data['results']))
    except (OSError,ValueError,KeyError,TypeError):
        return False


def archive_valid(folder,data):
    if not archive_outputs(folder,data):
        return False
    try:
        if not trace_logs(folder,data['results']):
            return False
        if [row['stage'] for row in data['stages']] != CHECKS+EXTRA:
            return False
        for row in data['stages']:
            if (row['run']!=data['run'] or type(row['status']) is not int or row['status']!=0
                    or row['input']!=signature(data['inputs'])
                    or digest((folder/(row['stage']+'.log')).read_bytes())!=row['output']):
                return False
        return all(digest((folder/'inputs'/name).read_bytes())==expected
                   for name,expected in data['inputs'].items())
    except (OSError,ValueError,KeyError,TypeError):
        return False


def correct_stages(data,plan,register):
    run = data['run']
    rows = data['stages']
    for name, stage in zip(plan, rows, strict=True):
        output = (logs/run/(name+'.log')).read_bytes()
        if name in ('conformance', 'sanitised'):
            check_execution(output, name, stage['binary'], register)
        if name == 'regression':
            ids = re.findall(r'^test_\w+ \(([^)]+)\)', output.decode(), re.M)
            contracts.membership(register['tests']['support'], ids)
        if (stage['stage'] != name or stage['run'] != run or stage['status'] != 0
                or stage['input'] != signature(data['inputs']) or stage["command"] != commands()[name]
                or stage['output'] != digest((logs/run/(name+'.log')).read_bytes())):
            return False
    return True


def valid_run(data):
    """Reject partial, stale, out-of-order and cross-run stage records."""
    try:
        run = data['run']
        if data['inputs'] != snapshot():
            return False
        if not re.fullmatch('[a-f0-9]{32}', run) or data['issue'] != '0.16':
            return False
        plan = CHECKS + EXTRA
        register = contracts.contract()
        contracts.check_tools(register['tools'], data['versions'])
        if data['versions'] != versions(full=True) or data['compilations']!=compilations():
            return False
        contracts.check_proofs(data['results'], register)
        if not archive_valid(logs/run,data):
            return False
        rows = data['stages']
        if data['results']['run'] != run or not stages(len(plan), len(rows), 0):
            return False
        if not correct_stages(data,plan,register):
            return False
        return matching_outputs(rows,data)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return False


def matching_outputs(rows,data):
    return (rows[CHECKS.index('compile')]['binary'] == rows[CHECKS.index('conformance')]['binary']
                == digest(Path('build/warspite').read_bytes())
                and rows[-1]['binary'] == rows[-2]['binary'] == instrumentation()
                and rows[-1]['binary'] != rows[CHECKS.index('conformance')]['binary']
                and rows[CHECKS.index('sysml-verify')]['proofs'] == signature(data['results']))


def check_commands():
    declared = contracts.contract()['commands']
    actual = {name: ['{python}' if v == sys.executable else '{vanguard}' if v.endswith('/vanguard.py') else v
                     for v in command] for name, command in commands().items()}
    if list(declared) != CHECKS + EXTRA or declared != actual:
        raise SystemExit('undeclared stage command')


def execute_stage(name,env,folder,inputs,rows):
    run = folder.name
    command = commands()[name]
    if name == 'sanitised':
        env['WARSPITE_TEST_BINARY'] = str(Path('build/sanitised/warspite').resolve())
    try:
        proc = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as exc:
        proc = subprocess.CompletedProcess(command,127,stdout=(str(exc)+'\n').encode())
    (folder/(name+'.log')).write_bytes(proc.stdout)
    if proc.returncode:
        failure = dict(run=run, stage=name, command=command, status=proc.returncode,
                       input=signature(inputs), output=digest(proc.stdout), completed=rows)
        (folder/'failure.json').write_text(json.dumps(failure, indent=2)+'\n')
    sys.stdout.buffer.write(proc.stdout)
    sys.stdout.buffer.flush()
    if proc.returncode:
        raise SystemExit(f'{name} failed with status {proc.returncode}')
    if name=='ste100':
        rules.language_inventory(proc.stdout)
    row = dict(stage=name, run=run, input=signature(inputs), command=command,
               output=digest(proc.stdout), status=proc.returncode)
    record_tests(row,proc.stdout,folder,rows)
    return row


def record_tests(row,output,folder,rows):
    name = row['stage']
    if name in ('conformance', 'sanitised', 'regression'):
        if not re.search(rb'Ran [1-9]\d* tests? in .+?\s+OK\s*$', output.partition(b'WS-EXEC ')[0]):
            raise SystemExit('missing test results')
    if name in ('rebuild', 'sanitised'):
        row['binary'] = instrumentation()
    if name in ('compile', 'conformance'):
        row['binary'] = digest(Path('build/warspite').read_bytes())
    if name in ('conformance', 'sanitised'):
        try:
            check_execution(output, name, row['binary'], contracts.contract())
        except (ValueError, KeyError, TypeError) as error:
            failure = dict(**row, reason=str(error), completed=rows)
            (folder/'failure.json').write_text(json.dumps(failure, indent=2)+'\n')
            raise SystemExit(f'{name}: {error}') from error


def archive_inputs(folder):
    inputs = snapshot()
    for source in inputs:
        dest = folder/'inputs'/source
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        if digest(dest.read_bytes()) != inputs[source]:
            raise SystemExit('changed input during archive')
    return inputs


INDEPENDENT = ('format','doxygen','code-standards','coverage','sanitisers')


def independent_command(name):
    program = commands()['ste100'][:2]
    return program+[name,'.']+(['build'] if name in ('coverage','sanitisers','doxygen') else [])


FUZZ_ARGS = ['-runs=5000','-max_len=512','-seed=9','-timeout=5']


def fuzz_complete(output):
    """REQ-WS-000-194. Check a fresh execution of the Vanguard target."""
    lines = output.splitlines()
    commands = [line for line in lines if b'-runs=' in line]
    plan = ' '.join(FUZZ_ARGS).encode()
    full = [b'[PASS] run warspite_fuzz ('+plan+b')', b'build/warspite_fuzz '+plan]
    summaries = [line for line in lines if line.startswith(b'Done ')]
    return (commands in (full,[b'-runs=5000 -max_len=512']) and len(summaries)==1
            and re.fullmatch(rb'Done 5000 runs in \d+ second\(s\)', summaries[0]) is not None)


def fuzz_arguments():
    targets = tomllib.loads(Path('vanguard.toml').read_text())['sanitisers']['fuzz_targets']
    if len(targets)!=1 or targets[0]['run_args']!=FUZZ_ARGS:
        raise ValueError('wrong fuzz workload')
    return targets[0]['run_args']


def fuzz_evidence():
    command = ['build/warspite_fuzz',*fuzz_arguments()]
    run = subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
    return b'\n'+(' '.join(command)+'\n').encode()+run.stdout+f'\nexit={run.returncode}\n'.encode()


def correct_operation(name,command):
    """REQ-WS-000-189. Compare against the independently specified invocation."""
    operations={'format':['format','.'], 'doxygen':['doxygen','.','build'],
                'code-standards':['code-standards','.'], 'coverage':['coverage','.','build'],
                'sanitisers':['sanitisers','.','build']}
    tool=Path(os.environ.get('VANGUARD_DIR','tools/vanguard')).resolve()/'vanguard.py'
    return name in operations and command==[sys.executable,str(tool),*operations[name]]


SUCCESS = {
    'format':rb'WebKit format check passed \(22 files\)\.',
    'code-standards':rb'\[PASS\] Code standards check: python=50, cpp=22, cpp23_exemptions=0, findings=0',
    'doxygen':rb'Doxygen check passed: [1-9]\d* HTML files, [1-9]\d* XML files generated, 421 declarations 100% documented\.',
    'coverage':rb'Host test coverage passed: lines \d+/\d+ \([\d.]+%\), functions \d+/\d+ \([\d.]+%\), branches \d+/\d+ \([\d.]+%\)\.',
}


COVERAGE_BASELINES = {
    'ci-clang22': ((4979, 90), (314, 95), (11681, 30)),
}


def valid_coverage(output, profile='ci-clang22'):
    """REQ-WS-000-189. Check each denominator and the displayed percentage."""
    if not re.fullmatch(SUCCESS['coverage'],output) or profile not in COVERAGE_BASELINES:
        return False
    totals=re.findall(rb'(\d+)/(\d+) \(([\d.]+)%\)',output)
    for (actual,total,percent),(size,limit) in zip(totals,COVERAGE_BASELINES[profile],strict=True):
        if int(total)!=size or not size*limit<=int(actual)*100<=size*100:
            return False
        if percent!=f'{int(actual)*100/size:.1f}'.encode():
            return False
    return True


def valid_sanitiser_run(output):
    """REQ-WS-000-189. Require both complete executions."""
    lines=output.splitlines()
    builds=[b'[PASS] build warspite_fuzz (libFuzzer+ASan+UBSan)',b'[PASS] build warspite_host (ASan+UBSan)']
    options=b'-runs=5000 -max_len=512 -seed=9 -timeout=5'
    expected=[b'[PASS] Sanitiser test suites completeness verified (1/1 files)',
              b'[PASS] Fuzz targets completeness verified (1/1 files)',
              b'[PASS] Stateful differential fuzz policy verified (1 target(s), min_runs=5000)',
              builds[0],
              b'[PASS] run warspite_fuzz ('+options+b')',builds[1],b'[PASS] run warspite_host (ASan+UBSan)']
    if lines[:9]!=expected+[b'',b'build/warspite_fuzz '+options] or [v for v in lines if b'[PASS]' in v]!=expected:
        return False
    if re.search(rb'ERROR:|runtime error:|SUMMARY:|ABORTING|DEADLYSIGNAL|skipped|segmentation fault|killed|fatal signal|failure|check failed|detected memory leaks',output,re.I):
        return False
    if [line for line in lines if line.startswith(b'INFO: Seed:')]!=[b'INFO: Seed: 9']:
        return False
    return (b'[PASS] run warspite_fuzz (' in output and b'[PASS] run warspite_host (ASan+UBSan)' in output and
            output.count(b'exit=')==1 and fuzz_complete(output) and output.endswith(b'exit=0\n'))


def check_status(name,status,actual,output):
    """REQ-WS-000-189. The process and the recorded result must agree."""
    if type(actual) is not int or type(status) is not int or actual!=0 or status!=actual:
        return False
    if b'[FAIL]' in output or not output.strip():
        return False
    if name=='coverage':
        return valid_coverage(output.strip())
    if name=='sanitisers':
        return valid_sanitiser_run(output)
    return name in SUCCESS and re.fullmatch(SUCCESS[name],output.strip()) is not None


def independent_results(folder,inputs,completed=None):
    results = {}
    for name in INDEPENDENT:
        command = independent_command(name)
        try:
            if completed is not None and (not inputs or (name=='coverage' and 'compile' not in completed)):
                raise ValueError('missing prerequisite for '+name)
            if not correct_operation(name,command):
                raise ValueError('incorrect independent operation')
            proc = subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180)
            actual = proc.returncode
            status,output = proc.returncode,proc.stdout
            if name=='sanitisers' and actual==0:
                output += fuzz_evidence()
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
            actual = 127
            status,output = 127,str(exc).encode()
        (folder/(name+'.status')).write_text(str(actual))
        (folder/(name+'.log')).write_bytes(output)
        results[name] = dict(run=folder.name,input=signature(inputs),status=status,command=command,output=digest(output))
        print('Independent Vanguard check',name,status,flush=True)
    return results


def independent_pass(data):
    results = data.get('independent',{})
    if set(results)!=set(INDEPENDENT):
        return False
    for name,row in results.items():
        path = logs/data['run']/(name+'.log')
        expected = dict(run=data['run'],input=signature(data['inputs']),status=0,
                        command=independent_command(name),output=digest(path.read_bytes()))
        actual = json.loads(path.with_suffix('.status').read_text())
        if not correct_operation(name,row['command']):
            return False
        if not check_status(name,row['status'],actual,path.read_bytes()) or signature(expected)!=signature(row):
            return False
    return True


def editor_clear(register,path=Path('verification/editor-resolution.json'),editor=None):
    """REQ-WS-000-190. A proposal alone gives no release authority."""
    if path.is_symlink() or not path.is_file():
        return False
    try:
        resolution = read_object(path)
        proposal = register['draft_conflict']
        expected = {k:v for k,v in proposal.items() if k!='status'}
        return (rules.person(resolution.get('editor')) and (editor is None or editor==resolution['editor']) and
                all(c['editor']==resolution['editor'] for c in register['conflicts']) and
                resolution==dict(expected,editor=resolution['editor'],resolution='corrected'))
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return False


def release_stop(independent,editor):
    if not independent:
        return 1
    return 0 if editor else 2


def failed_run(folder,inputs,rows):
    """REQ-WS-000-189. No diagnostic can change the failure decision."""
    publish(json.dumps(dict(run=folder.name,priority=1,eligible=False,complete=False)))
    diagnostics=independent_results(folder,inputs,{row['stage'] for row in rows})
    (folder/'diagnostics.json').write_text(json.dumps(diagnostics,indent=2))


def run_checks():
    """Only the process that executes the commands can assemble the report."""
    for path in (report, decision, proofs, *(directory/name for name in REPORTS)):
        path.unlink(missing_ok=True)
    run = uuid.uuid4().hex
    folder = logs / run
    folder.mkdir(parents=True)
    Path('build/docs').mkdir(parents=True, exist_ok=True)
    inputs = archive_inputs(folder)
    rows = []
    env = dict(os.environ, WS_RUN=run)
    env.pop('WARSPITE_TEST_BINARY', None)
    plan = CHECKS + (EXTRA if env.get('WARSPITE_SANITISE') == 'ON' else [])
    try:
        check_commands()
        for name in plan:
            row = execute_stage(name,env,folder,inputs,rows)
            if name == 'sysml-verify':
                results = decode_record(proofs.read_text())
                if results['run'] != run:
                    raise SystemExit('wrong proof run')
                row['proofs'] = signature(results)
                for filename in REPORTS:
                    shutil.copyfile(directory/filename,folder/filename)
            rows.append(row)
            if snapshot() != inputs:
                raise SystemExit(f'Inputs changed during {name}')
        data = dict(issue='0.16', run=run, inputs=inputs, stages=rows, versions=versions(),
                    asan_options=env.get('ASAN_OPTIONS', ''), results=results)
        complete_run(folder,data,'sanitised' in plan)
    
    
    except (SystemExit,OSError,ValueError,KeyError,TypeError) as exc:
        failure=folder/'failure.json'
        if not failure.exists():
            failure.write_text(json.dumps(dict(run=run,completed=rows,error=str(exc))))
        failed_run(folder,inputs,rows)
        raise




SETTLEMENTS = Path('verification/reconciliation.json')

from verification.record_history import (  # noqa: E402,F401
    approval_dates, assess, assess_state, atomic_copy, baseline_matches,
    basis_digest, check_copy_path, check_format, checked_copy, closure_authority,
    compare_submission, complete_run, conflicting_inputs, decision_inputs,
    defect_history, discard_early, evaluate, evaluate_locked, event_rows,
    extension_limit, extensions, indexed_reviews, inventory_files, locations,
    parse_submission, pending_reports, prerequisites, previous_dispositions,
    previous_reports, publish, read_object, recover_sequence, recovery_openings,
    recovery_reports, repair_copy, repeat_decision, report_prefix, report_state,
    resolved, retained_reviews, review_inventory, review_number, save_review,
    selected_report, settlement, settlement_date, settlements, stored_decision,
    submission_object, valid_move, valid_reports, verify_outcome,
)


if __name__ == '__main__':
    mode, = sys.argv[1:]
    directory.mkdir(parents=True, exist_ok=True)
    if mode == 'run':
        run_checks()
    elif mode == 'review':
        if not evaluate():
            sys.exit(1)
    else:
        sys.exit('Expected run or review. Separate start and finish operations are prohibited.')
