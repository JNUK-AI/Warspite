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
    files = [Path(name) for name in ('WS-000.md', 'SPEC.md', 'CMakeLists.txt', 'Doxyfile',
                                      'vanguard.toml', 'verify.sh', 'test_ws000.py',
                                      'test_foundations.py', 'test_warspite.py')]
    for folder in ('models', 'src', 'verification', 'examples', 'tests', 'history'):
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
    if len(options)!=2 or options!=declared.split():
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
    'format':rb'WebKit format check passed \(3 files\)\.',
    'code-standards':rb'\[PASS\] Code standards check: python=16, cpp=3, cpp23_exemptions=0, findings=0',
    'doxygen':rb'Doxygen check passed: [1-9]\d* HTML files, [1-9]\d* XML files generated, 56 declarations 100% documented\.',
    'coverage':rb'Host test coverage passed: lines \d+/\d+ \([\d.]+%\), functions \d+/\d+ \([\d.]+%\), branches \d+/\d+ \([\d.]+%\)\.',
}


def valid_coverage(output):
    """REQ-WS-000-189. Check each denominator and the displayed percentage."""
    if not re.fullmatch(SUCCESS['coverage'],output):
        return False
    totals=re.findall(rb'(\d+)/(\d+) \(([\d.]+)%\)',output)
    for (actual,total,percent),(size,limit) in zip(totals,[(313,90),(30,95),(1004,30)],strict=True):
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
    expected=[b'[PASS] Sanitiser suite completeness verified (1/1 files)',builds[0],
              b'[PASS] run warspite_fuzz ('+options+b')',builds[1],b'[PASS] run warspite_host (ASan+UBSan)']
    if lines[:7]!=expected+[b'',b'build/warspite_fuzz '+options] or [v for v in lines if b'[PASS]' in v]!=expected:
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



def complete_run(folder,data,full):
    # REQ-WS-000-189. Archive diagnostics even on a separate check failure.
    inputs = data['inputs']
    if full:
        contracts.check_tools(contracts.contract()['tools'], data['versions'])
        data['compilations'] = compilations()
        data['independent'] = independent_results(folder,inputs)
        if snapshot()!=inputs:
            raise SystemExit('inputs changed during independent checks')
    (folder / 'proofs.json').write_bytes(proofs.read_bytes())
    (folder / 'WS-000.md').write_bytes(Path('WS-000.md').read_bytes())
    (folder / 'evidence.json').write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    write_receipt(folder,data)
    if full and not valid_run(data):
        raise SystemExit('incomplete run evidence')
    report.write_bytes((folder / 'evidence.json').read_bytes())
    evaluate()
    if full and not read_object(decision)['complete']:
        raise SystemExit('incomplete automatic checks')

def read_object(path):
    data = decode_record(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError('expected an object')
    return data


def review_inventory():
    path = logs/'review-index.json'
    check_copy_path(path)
    if path.exists():
        return read_object(path)
    # Only the empty, pre-inventory review records from earlier issues can migrate.
    initial = {}
    for file in logs.glob('*/reviews/*.json'):
        row = read_object(file)
        if row.get('inventory_version') or row['review_record'].get('defects') or row['review_record'].get('reviews'):
            raise ValueError('missing review inventory')
        initial[str(file.relative_to(logs))] = digest(file.read_bytes())
    return initial


def inventory_files(area):
    files = {}
    for folder in logs.glob('*/'+area):
        if folder.is_symlink() or not folder.is_dir() or folder.parent.is_symlink():
            raise ValueError('incorrect audit directory')
        for path in folder.iterdir():
            if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1 or not re.fullmatch('[0-9a-f]{64}[.]json',path.name):
                raise ValueError('unexpected audit entry')
            files[str(path.relative_to(logs))] = digest(path.read_bytes())
    return files


def indexed_reviews(area):
    recovery = logs/'recovery-index.json'
    check_copy_path(recovery)
    expected = review_inventory() if area=='reviews' else (read_object(recovery) if recovery.exists() else {})
    actual = inventory_files(area)
    if not rules.audit(len(expected),len(actual),int(actual!=expected)):
        raise ValueError('review inventory mismatch')
    for name in sorted(expected):
        path = logs/name
        outcome = read_object(path)
        if signature(outcome) != path.stem:
            raise ValueError('modified history')
        checked_copy(outcome,archived=True)
        yield outcome


def retained_reviews():
    yield from indexed_reviews('reviews')
    yield from indexed_reviews('recovery')


def recovery_openings(known,outcome):
    """A recovery copy cannot supply closure authority. Keep reports pending."""
    rows = outcome['review_record'].get('defects',[])
    if not isinstance(rows,list):
        return
    for row in rows:
        if not isinstance(row,dict) or not rules.person(row.get('id')):
            continue
        recover_sequence(known.setdefault(row['id'],[]),row)


def recover_sequence(prior,row):
    events = row.get('events')
    if not isinstance(events,list):
        return
    for i,event in enumerate(events):
        if i%2 or not isinstance(event,dict) or event.get('status') not in ('open','reopened'):
            continue
        if i<len(prior) and prior[i]==event:
            continue
        if i>len(prior):
            # An intervening closure needs a new decision. Keep the later report in recovery.
            continue
        if i<len(prior):
            raise ValueError('unresolved recovery sequence')
        prefix = dict(id=row['id'],events=events[:i+1])
        if not rules.valid_events(prefix,None,None,prior,(rules.date.min,rules.date.max)):
            raise ValueError('incorrect recovery prefix')
        prior.append(event)
def defect_history():
    """Only validated prefixes advance the history. Retain identifiers even after refusal."""
    known = {}
    for outcome in indexed_reviews('reviews'):
        for key, events in outcome.get('accepted',{}).items():
            prior = known.setdefault(key,[])
            common = min(len(prior),len(events))
            if prior[:common] != events[:common]:
                raise ValueError('inconsistent accepted events')
            if len(events) > len(prior):
                known[key] = events
        if 'accepted' not in outcome and outcome['review_record'].get('defects'):
            raise ValueError('earlier history requires review')
    for outcome in indexed_reviews('recovery'):
        recovery_openings(known,outcome)
    return known


def recovery_reports():
    for outcome in indexed_reviews('recovery'):
        rows = outcome.get('review_record',{}).get('defects',[])
        for row in rows if isinstance(rows,list) else []:
            if isinstance(row,dict) and isinstance(row.get('events'),list):
                yield row


def pending_reports():
    # REQ-WS-000-201. Preserve a valid reopening even if the closure before it
    # still needs a separate decision. An edit cannot replace an accepted prefix.
    for key,pos,events in valid_reports(list(recovery_reports())):
        yield dict(id=key,events=events[:pos+1])
    for outcome in indexed_reviews('reviews'):
        rows=outcome.get('pending',{})
        if isinstance(rows,dict):
            for key,events in rows.items():
                yield dict(id=key,events=events)
        else:
            yield from rows


def report_prefix(events,position):
    event=events[position]
    if not isinstance(event,dict) or set(event)!={'status','reviewer','date'}:
        return False
    rules.calendar_date(event['date'])
    return event['status']==('reopened' if position else 'open') and rules.person(event['reviewer'])


def event_rows(rows):
    if isinstance(rows,list):
        for row in rows:
            if isinstance(row,dict) and isinstance(row.get('events'),list):
                yield row


def valid_reports(rows,accepted=None):
    """REQ-WS-000-201. A closure cannot change the identity of a report."""
    for row in event_rows(rows):
        events,key=row['events'],row.get('id')
        if not rules.person(key):
            continue
        prefix=(accepted or {}).get(key,[])
        events=prefix+events[len(prefix):]
        for pos in range(len(prefix)+len(prefix)%2,len(events),2):
            try:
                if report_prefix(events,pos):
                    yield key,pos,events
            except (ValueError,TypeError,KeyError):
                continue


SETTLEMENTS=Path('verification/reconciliation.json')


def settlements():
    # REQ-WS-000-201. The evidence includes the file before a technical decision.
    fields={'id','position','selected','copies','date','editor','reason'}
    try:
        check_copy_path(SETTLEMENTS)
        rows=decode_record(SETTLEMENTS.read_bytes())
        if not isinstance(rows,list) or any(not isinstance(row,dict) or set(row)!=fields for row in rows):
            return []
        return rows
    except (OSError,ValueError,TypeError):
        return []


def settlement_date(day,appointment,latest,approval):
    return max(map(rules.calendar_date,[appointment,latest]))<=rules.calendar_date(day)<=rules.calendar_date(approval)


def previous_reports(known):
    for row in pending_reports():
        events=row['events']
        key=row['id']
        if len(events)>len(known.get(key,[])) and len(events)%2:
            yield key,len(events)-1,events


def conflicting_inputs(key,pos,choices):
    copies,decisions,members=set(),set(),set()
    for outcome in retained_reviews():
        record=outcome['review_record']
        for name,index,events in valid_reports(record.get('defects')):
            token=signature(events[index])
            if (name,index)==(key,pos) and token in choices:
                copies.add(digest(bytes.fromhex(outcome['submission_hex'])))
                decisions.add(outcome.get('decision_refs',{}).get('technical'))
                members.add(token)
    return sorted(copies),decisions,members


def selected_report(out,key,pos,choices):
    # REQ-WS-000-201. The current proposal has no vote in the earlier set.
    accepted=out['accepted'].get(key,[])
    technical=out.get('decision_refs',{}).get('technical')
    copies,prior,members=conflicting_inputs(key,pos,choices)
    if not technical or technical in prior or len(accepted)<=pos+1:
        return None
    if len(members)<2 or members!=set(choices) or signature(accepted[pos]) not in members:
        return None
    return dict(id=key,position=pos,copies=copies,selected=accepted[pos],editor=out['review_record']['editor'])


def settlement(out,key,pos,choices):
    record=out['review_record']
    rows=[r for r in settlements() if (r['id'],r['position'])==(key,pos)]
    if len(rows)!=1:
        return False
    expected=selected_report(out,key,pos,choices)
    if not expected:
        return False
    row=rows[0]
    decision=next(r for r in record['reviews'] if r['role']=='technical')
    appointment=next(a for a in record['appointments'] if a['role']=='technical')
    latest=max(events[pos]['date'] for events in choices.values())
    try:
        expected.update(reason=row['reason'],date=row['date'])
        if (signature(expected)!=signature(row) or not rules.person(row['reason'])
                or not settlement_date(row['date'],appointment['date'],latest,decision['date'])):
            return False
    except (KeyError,ValueError,TypeError):
        return False
    out['settled'].append(row)
    return True


def previous_dispositions():
    result={}
    for old in indexed_reviews('reviews'):
        for item in old.get('discarded',[]):
            if 'event' in item:
                token=(item['id'],item['position'],signature(item['event']))
                saved=result.setdefault(token,dict(item,copies=[]))
                saved['copies']=sorted(set(saved['copies']+item['copies']))
    return result


def discard_early(out,groups,current,raw):
    # REQ-WS-000-198. Keep the original copy references after a later repair.
    discarded=previous_dispositions()
    for (key,pos),choices in sorted(groups.items()):
        prefix=out['accepted'].get(key,out['prior'].get(key,[]))[:pos]
        for token,events in list(choices.items()):
            if prefix and events[pos]['date']<prefix[-1]['date']:
                copies,_,_=conflicting_inputs(key,pos,{token})
                if (key,pos,token) in current:
                    copies.append(digest(raw))
                discarded[key,pos,token]=dict(id=key,position=pos,event=events[pos],
                    copies=sorted(set(copies)),reason='before closure')
                del choices[token]
    out['discarded']=[discarded[k] for k in sorted(discarded)]


def report_state(out,known,raw):
    rows=out['review_record'].get('defects')
    groups={}
    for key,pos,events in previous_reports(known):
        groups.setdefault((key,pos),{})[signature(events[pos])]=events
    current=set()
    for key,pos,events in valid_reports(rows,known):
        token=signature(events[pos])
        groups.setdefault((key,pos),{})[token]=events
        current.add((key,pos,token))
    discard_early(out,groups,current,raw)
    for (key,pos),choices in sorted(groups.items()):
        accepted=out['accepted'].get(key,known.get(key,[]))
        if len(choices)>1 and not settlement(out,key,pos,choices):
            out['accepted'][key]=known.get(key,[])
            accepted=out['accepted'][key]
        if pos>=len(accepted):
            for events in choices.values():
                out['pending'].append(dict(id=key,events=accepted+events[len(accepted):pos+1]))


def approval_dates(records,known):
    cutoff=min(r['date'] for r in records['reviews'])
    return all(event['date']<=cutoff for events in known.values() for event in events[1::2])


def closure_authority(record,baseline,end):
    if end % 2:
        return None, rules.date.min, rules.date.max
    if not rules.authorised(record) or not rules.decision_fields(record) or not rules.valid_duties(record) or not rules.bound_events(record):
        raise ValueError('missing closure authority')
    technical, = [r for r in record['reviews'] if r['role']=='technical']
    appointment, = [a for a in record['appointments'] if a['role']=='technical']
    if (technical['decision']!='approve' or technical['text']!=baseline['text']
            or technical['evidence']!=baseline['evidence']
            or technical['duties']!=rules.duty_digest(record['duties'])):
        raise ValueError('wrong closure approval')
    cutoff = min(rules.calendar_date(d['date']) for d in record['reviews'])
    return technical['name'],rules.calendar_date(appointment['date']),cutoff


def extension_limit(prior,events):
    # A decision for several new closures cannot be replayed as separate approvals.
    if len(events)//2-len(prior)//2>1:
        return len(prior)+1+(1-len(prior)%2)
    return len(events)+1


def extensions(baseline,record,known):
    accepted = {}
    rows = record.get('defects')
    if not isinstance(rows,list):
        return accepted
    for row in rows:
        if not isinstance(row,dict) or not rules.person(row.get('id')):
            continue
        key = row['id']
        prior = known.get(key,[])
        accepted[key] = prior
        if (set(row) != {'id','events'} or not isinstance(row['events'],list)
                or sum(isinstance(d,dict) and d.get('id')==key for d in rows)!=1):
            continue
        stop = extension_limit(prior,row['events'])
        for end in range(len(prior)+1,stop):
            prefix = dict(id=key,events=row['events'][:end])
            try:
                reviewer,start,stop = closure_authority(record,baseline,end)
                if not rules.valid_events(prefix,reviewer,baseline['evidence'],accepted[key],(start,stop)):
                    break
                accepted[key] = prefix['events']
            except (KeyError,TypeError,ValueError,AttributeError):
                break
    return accepted


def locations(record):
    """Derive identities from the source even when the report has no decision."""
    rows = record.get('language_decisions')
    names = record.get('uncertain')
    names = names if isinstance(names,list) else []
    sources = {}
    for loc in [*names,*(rows if isinstance(rows,dict) else {})]:
        if not isinstance(loc,str):
            continue
        try:
            source,span = loc.rsplit('@',1)
            start,end = map(int,span.split('-'))
            filename = 'WS-000.md' if source.startswith('REQ-WS-000-') else source
            if filename not in ('WS-000.md',rules.MODEL,rules.TRACES,'verification/WS-000.md'):
                continue
            checksum = digest(Path(filename).read_bytes())
            row = dict(source=source,digest=checksum,start=start,end=end)
            if rules.passage_bytes(loc,row).strip():
                sources[checksum+':'+loc] = filename
        except (OSError,KeyError,TypeError,ValueError,AttributeError,IndexError):
            continue
    return sources


def resolved(records,sources):
    required = {}
    for prior in retained_reviews():
        for key in prior.get('passage_keys',[]):
            required[key] = prior['sources'][key]
    covered = set(sources)
    for key,filename in sources.items():
        row = records['language_decisions'][key.split(':',1)[1]]
        links = row.get('previous',[])
        if not isinstance(links,list):
            return False
        for previous in links:
            if not valid_move(previous,key,filename,required,row):
                return False
            covered.add(previous)
    return required.keys() <= covered


def valid_move(previous,key,filename,required,row):
    if not isinstance(previous,str) or required.get(previous)!=filename:
        return False
    checksum = previous.split(':',1)[0]
    if checksum==key.split(':',1)[0] or not rules.meaningful(row.get('reason')):
        return False
    copies = list(logs.glob('*/inputs/'+filename))
    if filename=='WS-000.md':
        copies.append(Path(rules.PREVIOUS))
    return any(path.is_file() and digest(path.read_bytes())==checksum for path in copies)


def assess(baseline,records):
    return assess_state(baseline,records)


def assess_state(baseline,records,raw=None):
    sources = locations(records)
    outcome = dict(**baseline,eligible=False,priority=2,review_record=records,
                   accepted={},passage_keys=sorted(sources),sources=sources,inventory_version=4,pending=[],discarded=[],settled=[])
    approved = reviewed(baseline,records,approvals_only=True)
    complete = False
    defects = False
    try:
        if approved:
            outcome['appointment_refs'] = {a['role']:rules.appointment_ref(a) for a in records['appointments']}
            outcome['decision_refs'] = {d['role']:rules.duty_digest(d) for d in records['reviews']}
        known = defect_history()
        outcome['prior'] = known
        outcome['accepted'] = extensions(baseline,records,known)
        report_state(outcome,known,raw if raw is not None else json.dumps(records).encode())
        complete = approved and approval_dates(records,known) and resolved(records,sources)
        if complete:
            defects = not reviewed(baseline,records,known) or bool(outcome['pending'])
    except (OSError,KeyError,ValueError,TypeError,AttributeError):
        complete,defects = approved,True
        outcome['damaged'] = True
        outcome.update(accepted={},pending=[],discarded=[],settled=[])
    outcome['basis']=dict(review=complete,defects=defects)
    outcome['basis_digest']=basis_digest(outcome)
    outcome['priority']=priority(False,not complete,defects)
    outcome['eligible']=outcome['priority']==4
    return outcome


def atomic_copy(path,payload):
    temporary = path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_bytes(payload)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def review_number(token):
    if not token.isdecimal() or len(token)>19 or int(token)>9223372036854775807:
        raise ValueError('number')
    return int(token)


def basis_digest(out):
    fields=('passed','text','evidence','review_record','basis','prior','pending','damaged','sources',
            'appointment_refs','decision_refs','settled','discarded')
    if out.get('inventory_version')==4:
        fields+=('accepted','passage_keys','inventory_version')
    return signature({field:out.get(field) for field in fields})


def parse_submission(raw):
    """REQ-WS-000-203. Report positions in bytes when the decoder supplies a position."""
    if raw is None:
        return {},dict(category='read',offset=None)
    try:
        decoded=json.loads(raw.decode(),object_pairs_hook=rules.unique_fields,parse_constant=rules.reject_constant,
                           parse_float=review_number,parse_int=review_number)
        json.dumps(decoded,ensure_ascii=False).encode()
    except UnicodeEncodeError:
        return {},dict(category='surrogate',offset=None)
    except UnicodeDecodeError as exc:
        return {},dict(category='encoding',offset=exc.start)
    except json.JSONDecodeError as exc:
        return {},dict(category='syntax',offset=len(exc.doc[:exc.pos].encode()))
    except ValueError as exc:
        category='duplicate' if str(exc).startswith('duplicate field') else 'syntax'
        return {},dict(category='number' if str(exc)=='number' else category,offset=None)
    if not isinstance(decoded,dict):
        return {},dict(category='type',offset=None)
    return decoded,None


def stored_decision(outcome):
    """REQ-WS-000-203. Check the recorded decision before use of the history."""
    basis=outcome['basis']
    allowed=basis['review'] and not outcome.get('editor_blocked',False)
    result=priority(False,not allowed,basis['defects'])
    if type(outcome['priority']) is not int or outcome['priority']!=result or outcome['eligible'] is not (result==4):
        raise ValueError('incorrect decision result')


def decision_inputs(outcome,decoded):
    if outcome['text']==digest(Path('WS-000.md').read_bytes()):
        sources=locations(decoded)
        if sources!=outcome['sources'] or sorted(sources)!=outcome['passage_keys']:
            raise ValueError('incorrect location')
    if outcome['basis_digest']!=basis_digest(outcome):
        if outcome.get('accepted') and not decoded.get('defects'):
            raise ValueError('incorrect accepted extension')
        raise ValueError('incorrect decision result')
    if outcome['basis']['review'] and not rules.eligible(outcome,decoded.get('reviews',[]),[]):
        raise ValueError('incorrect decision result')


def submission_object(outcome):
    # A standalone object has no trusted inventory. Rebuild from the earlier state.
    checked_copy(outcome)
    repeat_decision(outcome)


def check_format(outcome,archived):
    version=outcome.get('inventory_version')
    if archived and ('inventory_version' not in outcome or (type(version) is int and version==1)) and not any(outcome['review_record'].values()) and outcome['priority']==2 and not outcome['eligible']:
        return False
    if type(version) is not int or version not in ((2,3,4) if archived else (4,)):
        raise ValueError('incorrect inventory version')
    return True


def checked_copy(outcome,archived=False):
    current=check_format(outcome,archived)
    if 'submission_hex' not in outcome and not current:
        return
    raw=bytes.fromhex(outcome['submission_hex']) if 'submission_hex' in outcome else None
    decoded,error=parse_submission(raw)
    if current:
        stored_decision(outcome)
    if current and error!=outcome.get('input_error'):
        raise ValueError('missing submission or incorrect input error')
    if error and (outcome['priority']!=2 or outcome['eligible']):
        raise ValueError('incorrect submission object')
    if signature(decoded)!=signature(outcome['review_record']):
        raise ValueError('incorrect submission object')
    if outcome.get('inventory_version') in (3,4):
        decision_inputs(outcome,decoded)


def verify_outcome(outcome,submission):
    """REQ-WS-000-203. Repeat the decision under the same inventory lock."""
    if outcome.get('inventory_version')!=4 or (submission is None and 'input_error' not in outcome):
        raise ValueError('missing submission')
    if outcome.get('submission_hex')!=(None if submission is None else submission.hex()):
        raise ValueError('incorrect submission bytes')
    submission_object(outcome)


def repeat_decision(outcome):
    base={k:outcome[k] for k in ('passed','text','evidence')}
    raw=bytes.fromhex(outcome['submission_hex']) if 'submission_hex' in outcome else None
    expected=assess_state(base,outcome['review_record'],raw)
    if outcome.get('editor_blocked'):
        expected.update(priority=2,eligible=False)
    for field in ('accepted','prior','pending','damaged','discarded','settled'):
        if signature(outcome.get(field))!=signature(expected.get(field)):
            raise ValueError('incorrect accepted extension')
    for field in ('eligible','priority','basis','appointment_refs','decision_refs'):
        if signature(outcome.get(field))!=signature(expected.get(field)):
            raise ValueError('incorrect decision result')


def compare_submission(path,submission):
    if submission is not None and read_object(path).get('submission_hex')!=submission.hex():
        raise ValueError('incorrect submission bytes')
    checked_copy(read_object(path))


def check_copy_path(path):
    """REQ-WS-000-203. Refuse aliases before writing or restoring a copy."""
    if any(parent.is_symlink() for parent in path.parents):
        raise ValueError("unexpected audit entry")
    if path.is_symlink() or (path.exists() and path.stat().st_nlink!=1):
        raise ValueError('unexpected audit entry')


def save_review(folder,outcome,submission=None):
    history = folder/('recovery' if outcome.get('damaged') else 'reviews')
    if history.is_symlink() or folder.is_symlink():
        raise ValueError('unexpected audit entry')
    history.mkdir(exist_ok=True)
    target = history/(signature(outcome)+'.json')
    raw = (json.dumps(outcome,indent=2,sort_keys=True)+'\n').encode()
    index = logs/('recovery-index.json' if outcome.get('damaged') else 'review-index.json')
    check_copy_path(index)
    inventory = read_object(index) if index.exists() else ({} if outcome.get('damaged') else review_inventory())
    name = str(target.relative_to(logs))
    check_copy_path(target)
    if target.exists():
        compare_submission(target,submission)
        if digest(target.read_bytes())!=inventory.get(name):
            raise ValueError('modified history')
        return
    if name in inventory:
        raise ValueError('missing history')
    verify_outcome(outcome,submission)
    inventory[name] = digest(raw)
    if submission is not None and outcome.get('submission_hex')!=submission.hex():
        raise ValueError('incorrect submission bytes')
    checked_copy(outcome)
    atomic_copy(target,raw)
    compare_submission(target,submission)
    atomic_copy(index,json.dumps(inventory,sort_keys=True).encode())


def repair_copy(folder,outcome):
    """Compare an interrupted write with an independently retained outcome before repair."""
    area = 'recovery' if outcome.get('damaged') else 'reviews'
    path = folder/area/(signature(outcome)+'.json')
    check_copy_path(path)
    raw = (json.dumps(outcome,indent=2,sort_keys=True)+'\n').encode()
    if path.read_bytes()!=raw:
        raise ValueError('incorrect repair copy')
    index = logs/('recovery-index.json' if area=='recovery' else 'review-index.json')
    check_copy_path(index)
    inventory = read_object(index) if index.exists() else {}
    name = str(path.relative_to(logs))
    actual = inventory_files(area)
    inventory.setdefault(name,digest(raw))
    if inventory!=actual:
        raise ValueError('incomplete repair')
    atomic_copy(index,json.dumps(inventory,sort_keys=True).encode())


def publish(payload):
    temporary = decision.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_text(payload)
        temporary.replace(decision)
    finally:
        temporary.unlink(missing_ok=True)


def baseline_matches(data,current):
    return (current == data['inputs']
            and re.fullmatch('[0-9a-f]{32}',data['run']) is not None
            and live_outputs(directory,logs/data['run'])
            and signature(data['results']) == signature(read_object(proofs))
            and valid_run(data) and data['results']['proofs'].keys() == audit_draft(Path('.')))


def prerequisites(data):
    try:
        if not independent_pass(data):
            return 1
        return release_stop(True,editor_clear(contracts.contract()))
    except (ValueError,OSError,KeyError,AttributeError,TypeError):
        return 1


def evaluate():
    """REQ-WS-000-203. Hold the lock until the replacement is complete."""
    with (directory/'review.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return evaluate_locked()


def evaluate_locked():
    """Evaluate in priority order. Never consult decisions after an evidence error."""
    decision.unlink(missing_ok=True)
    baseline = dict(text=None, evidence=None, passed=False)
    records = {}
    result = 1
    try:
        current = snapshot()
        raw = report.read_bytes()
        data = decode_record(raw)
        baseline.update(text=current['WS-000.md'], evidence=digest(raw))
        baseline['passed'] = baseline_matches(data,current)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        baseline['passed'] = False
    stop = prerequisites(data) if baseline['passed'] else 1
    if stop!=1:
        submission = None
        try:
            submission = Path('verification/decisions.json').read_bytes()
        except OSError:
            submission = None
        records,error=parse_submission(submission)
        outcome = assess_state(baseline,records,submission)
        if error:
            outcome['input_error']=error
        if stop==2 or not records.get('editor') or not editor_clear(contracts.contract(),editor=records['editor']):
            outcome.update(priority=2,eligible=False,editor_blocked=True)
        if submission is not None:
            outcome['submission_hex'] = submission.hex()
        result = outcome['priority']
        save_review(logs/data['run'],outcome,submission)
        outcome.pop('submission_hex',None)
    else:
        outcome = dict(**baseline,eligible=False,priority=1,review_record={},independent=False)
    outcome['complete'] = stop!=1
    payload = json.dumps(outcome,indent=2)+'\n'
    publish(payload)
    print('WS-000 release eligibility:', 'eligible for editor review' if result == 4 else 'blocked')
    return result == 4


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
