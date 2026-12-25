"""WS-000 sections 7, 8, 13, 14 and 16. Check observations against prior declarations."""
import hashlib
import ast
import contextlib
import sys
import textwrap
import re
from verification import ws000 as rules
import json
from pathlib import Path

from verification.standard import require
from verification.ws000 import REGISTER, decode_record, meaningful, launch_plan, version_state, priority


def contract():
    return decode_record(Path(REGISTER).read_bytes())


def membership(expected, observed):
    require(expected == observed and len(set(expected)) == len(expected) > 0,
            'incorrect test membership')


def check_assertions(entry, events):
    expected = entry['cases']
    require(len(expected) == entry['assertions'] == len(events), 'missing assertion')
    for case, event in zip(expected, events, strict=True):
        require(json.dumps(case['input'], sort_keys=True) == json.dumps(event['input'], sort_keys=True)
                and case['expected'] is event['expected'] is event['actual'], 'wrong assertion case')
        require(rules.visible(case['id']) and event.get('id') == case['id'], 'wrong assertion id')


def check_query(expected, assertions):
    require(list(assertions) == [expected], 'additional solver restriction')


def check_example(arguments, example):
    require(bool(arguments) and set(arguments.values()) == set(example), 'incomplete counterexample')


def check_tools(required, versions):
    require(set(versions) == set(required) and all(meaningful(v)
                                                 for v in versions.values()), 'missing tool version')


def launches(events, binary, plan=None):
    if plan is None:
        plan = contract()['launches']
    for item in [*events,*(dict(call,**binary) for call in plan)]:
        require(type(item) is dict and all(type(item.get(k)) is str for k in ('test','path','digest'))
                and all(type(item.get(k)) is int for k in ('position','status')), 'wrong compiler launch type')
    differences = sum(item != dict(call, **binary) for item, call in zip(events, plan))
    require(launch_plan(len(plan), len(events), differences), 'wrong compiler launch')


def observation(required, events):
    require(required and events == required,
            'missing regression observation')


def rejection(error):
    trace = error.__traceback__
    while trace:
        frame = trace.tb_frame
        module = frame.f_globals.get('__name__','')
        if module.startswith('verification.'):
            public = 'verification.' + module.split('.', 1)[1].split('_', 1)[0]
            return f'{public}.{frame.f_code.co_name}:{type(error).__name__}:{error}'
        trace = trace.tb_next
    return f'no target:{type(error).__name__}:{error}'


def witness(entry, arguments, example):
    values = {}
    require(set(arguments.values()) == example.keys() and len(arguments)==len(example)
            and set(arguments)=={p.rstrip('?') for p in entry['parameters']}, 'wrong witness names')
    for declaration in entry['parameters']:
        name = declaration.rstrip('?')
        value = example[arguments[name]]
        if declaration.endswith('?'):
            require(value in ('True','False'), 'wrong witness boolean')
            values[name] = value == 'True'
        else:
            require(type(value) is str and re.fullmatch(r'0|-?[1-9][0-9]*',value), 'wrong witness integer')
            values[name] = int(value)
    require(getattr(rules,entry['owner'])(*values.values()) is True, 'invalid witness')


FAULTS = (f'And(a > 0, a <= {2**256})', f'And(b > 0, b <= {2**256})',
          'c == a','d == b','e == a','f == b','g == 0','p')


def fault_label(index,label):
    require(' '.join(label.split()) == FAULTS[index], 'wrong fault label')


def check_auxiliary(plan, observed):
    require(plan == observed, 'unexpected auxiliary query')


def query_record(declared, saved):
    require(len(declared) == 3 and saved == declared, 'wrong retained queries')


def case_table(name, rows):
    size = 32 if name == 'transitions' else 8
    require(len(rows) == size, 'missing case table')
    for index,row in enumerate(rows):
        if name == 'transitions':
            flags = [('none','open','released','abandoned')[index // 8],
                     *[bool(index & bit) for bit in (4,2,1)]]
            require(type(row['state']) is int and all(type(v) is bool for v in row['flags'][1:])
                    and row == dict(flags=flags, state=version_state(*flags)), 'incorrect transition table')
        elif name == 'cases':
            flags = [bool(index & bit) for bit in (4,2,1)]
            i = priority(*flags)
            expected = [i if i < 4 else None, i == 4, ['eligibility',i], 'source unchanged']
            require(json.dumps(row,sort_keys=True)==json.dumps(dict(flags=flags,result=i,outcome=expected),sort_keys=True), 'incorrect priority table')
        else:
            require(set(row)=={'failed','input'},'single fault fields')
            fault_label(index,row['failed'])
            example = row['input']
            fault_parameters(example)
            a,b,c,d,e,f,g = (int(example[k]) for k in 'abcdefg')
            require(example['p'] in ('True','False'), 'invalid boolean')
            checks = [0<a<=2**256,0<b<=2**256,c==a,d==b,e==a,f==b,g==0,example['p']=='True']
            require(checks == [i != index for i in range(8)], 'incorrect single release fault')


def compiler_identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), digest=hashlib.sha256(path.read_bytes()).hexdigest())


def proof_section(entry, row):
    require(type(row['section']) is int and row['section']==entry['section'],'wrong proof section')


def fault_parameters(example):
    require(set(example)==set('abcdefgp') and all(type(v) is str for v in example.values()),
            'wrong fault parameters')
    require(all(re.fullmatch(r'0|-?[1-9][0-9]*',example[k]) for k in 'abcdefg'),'wrong fault integer')


def solver_call(limit, assumptions, expected):
    require(type(limit) is int and limit==expected==2000,'wrong solver limit')
    require(not assumptions,'undeclared solver assumption')


def comparisons(expected, actual):
    require(json.dumps(expected,sort_keys=True)==json.dumps(actual,sort_keys=True),
            'missing decision comparison')


def check_proofs(results, register):
    check_solutions(results,register)
    solver_version(results['solver_version'])
    comparisons(register['comparisons'],results['comparisons'])
    require(signature_of(results['search_log'])==signature_of(register['search_plan']),'wrong solver log')
    check_auxiliary(register['auxiliary'],results['auxiliary'])
    for table in ('cases','release_faults','transitions'):
        case_table(table, results[table])
    require(results['observations'].keys() == register['observations'].keys(), 'missing observations')
    for name, required in register['observations'].items():
        try:
            observation(required, results['observations'][name])
        except ValueError as exc:
            raise ValueError(f'{name}: {exc}, expected {required}, got {results["observations"][name]}') from exc
    membership(register['tests']['draft'], results['tests'])
    require(type(results['regressions']) is int and results['regressions'] == len(results['tests']), 'wrong regression count')
    require(results['proofs'].keys() == register['entries'].keys(), 'missing proof')
    for key, entry in register['entries'].items():
        row = results['proofs'][key]
        proof_section(entry,row)
        result_codes(row["actual"])
        result_codes(row["expected"])
        require(row['actual'] == row['expected'] == [-1, 1, 1] and row['function'] == entry['owner']
                and row['test'] == entry['test'] and row['removed'] and len(row['queries']) == 3,
                'incomplete proof result')
        query_record(entry['queries'], row['queries'])
        branches = {p[:-1]+'='+str(v) for p in entry['parameters'] if p.endswith('?') for v in (True,False)}
        require(row['branches'].keys() == branches, 'missing branch')
        for branch, example in row['branches'].items():
            param,value = branch.split('=')
            require(example[row['arguments'][param]] == value, 'wrong branch value')
        check_saved_decision(register,entry,row)
        witness(entry,row['arguments'],row['valid'])
        check_example(row['arguments'], row['counterexample'])
        check_assertions(entry, row['assertions'])
    require(signature_of(results.get('decision_replays'))==signature_of(decision_receipts(results,register)),
            'incomplete decision replay')


def signature_of(data):
    return json.dumps(data,sort_keys=True)


def result_codes(values):
    require(type(values) is list and len(values)==3 and all(type(v) is int for v in values),
            'proof result type')


def search_request(plan,index,request):
    require(0<=index<len(plan) and request=={k:v for k,v in plan[index].items() if k!='outcome'},
            'search sequence')


def compare_decision(case,target,inputs,expected):
    """WS-000 section 13. Return only the comparison that this call performed."""
    actual = target(*inputs)
    case.assertIs(actual,expected)
    return dict(target=target.__name__,inputs=inputs,actual=actual,expected=expected)


def comparison_source(source):
    import ast
    import textwrap
    calls = [ast.unparse(node.func) for node in ast.walk(ast.parse(textwrap.dedent(source)))
             if isinstance(node,ast.Call)]
    require('contracts.compare_decision' in calls and not any(s.startswith('self.assert') for s in calls),
            'missing decision call')


def direct_assertions(source,target,count=None):
    """REQ-WS-000-152. Each observed target must be the direct assertion argument."""
    tree = ast.parse(textwrap.dedent(source))
    calls = [node for node in ast.walk(tree) if isinstance(node,ast.Call)]
    targets = [node for node in calls if ast.unparse(node.func)==target]
    direct = [node.args[0] for node in calls if node.args and
              ast.unparse(node.func) in ('self.assertTrue','self.assertFalse')]
    require(targets and all(node in direct for node in targets)
            and (count is None or len(targets)==count),'missing direct assertion')


@contextlib.contextmanager
def solver_boundary(function, solver=None, setter=None):
    """REQ-WS-000-199. Observe the actual Python solver entry below the request wrapper."""
    previous = sys.getprofile()
    calls = []
    settings = []

    def observe(frame,event,value):
        if event=='call' and setter and frame.f_code is setter.__code__:
            args = frame.f_locals
            settings.append(setting(solver,args['self'],args['args'],args['keys']))
        if event=='call' and frame.f_code is function.__code__:
            if solver is not None:
                require(frame.f_locals['self'] is solver,'wrong solver')
                final_state(solver.expected,[a.sexpr() for a in solver.assertions()],settings)
            calls.append(frame.f_locals['assumptions'])
            require(len(calls)==1,'multiple solver calls')
            require(not calls[0],'undeclared solver assumption')
        if previous:
            previous(frame,event,value)

    sys.setprofile(observe)
    try:
        yield
        require(len(calls)==1,'missing solver calls')
    finally:
        sys.setprofile(previous)


def final_state(expected, assertions, settings):
    '''REQ-WS-000-199. Forbid reconfiguration inside the checked interval.'''
    check_query(expected,assertions)
    require(settings == [2000] and type(settings[0]) is int, 'wrong solver limit')


def solver_version(reported):
    '''REQ-WS-000-194'''
    lock = decode_record(Path(__file__).with_name('toolchain.lock').read_bytes())
    require(reported == lock['tools']['z3']['version'], 'wrong solver version')


def live_order(files,observed):
    '''REQ-WS-000-152'''
    require([name for name in files for _ in range(2)] == observed, 'live file order')


def description_count(value,actual,expected):
    '''REQ-WS-000-152'''
    require(type(value) is int and value == actual == expected == 21, 'missing description count')
    return f'words:{actual}:{expected}'


def module_results(test,observed,register):
    '''REQ-WS-000-173'''
    require(observed and observed == register['modules'][test], 'missing module assertions')

def setting(solver, receiver, args, keys):
    """REQ-WS-000-199. Bind configuration to the actual solver instance."""
    require(receiver is solver,'wrong solver receiver')
    require(not args and keys.keys()=={'timeout'},'unexpected solver settings')
    require(type(keys['timeout']) is int and keys['timeout']==2000,'wrong solver limit')
    return keys['timeout']


@contextlib.contextmanager
def version_boundary(function):
    """REQ-WS-000-194. Observe the version returned by the running tool."""
    calls = []
    previous = sys.getprofile()

    def observe(frame,event,value):
        if frame.f_code is function.__code__ and event=='return':
            calls.append(value)
        if previous:
            previous(frame,event,value)

    sys.setprofile(observe)
    try:
        yield calls
    finally:
        sys.setprofile(previous)


def version_observation(reported,observed):
    require(observed==[reported],'missing version observation')
    solver_version(reported)


REVIEW_CALLS = {
    'test_11_p10':'self.refused_report(False)',
    'test_11_p11':'self.refused_report(True)',
    'test_11_p15':'self.linked_inventory(False)',
    'test_11_p16':'self.linked_inventory(True)',
}


def review_case(name,source):
    """REQ-WS-000-152. Bind the active expression to its planned call."""
    if name in TRIALS:
        tree=ast.parse(textwrap.dedent(source))
        require(byte_digest(ast.dump(tree).encode())==TRIALS[name],'incorrect review trial '+name)
    review_assertions(name,source)
    if name not in (*REVIEW_CALLS,'test_08_r02_description','test_09_p01','test_10_obligation_verb'):
        return
    method=ast.parse(textwrap.dedent(source)).body[0]
    statements=[ast.unparse(n) for n in method.body]
    if name in REVIEW_CALLS:
        require(statements[1:]==[REVIEW_CALLS[name]],'review case helper')
    elif name=='test_08_r02_description':
        require(statements[2:]==['self.assertEqual(w.words(text), 21)','w.prose(text)'],'review case count')
    elif name=='test_09_p01':
        expected=[f'self.assertEqual(submit({n}), {p})' for n,p in [(4,3),(2,3),(3,3),(4,4)]]
        helper=next(n for n in method.body if isinstance(n,ast.FunctionDef))
        require(statements[-4:]==expected and ast.unparse(helper.body[0]).startswith('proposal = self.bind('),
                'review case history')
    else:
        loops=[n for n in ast.walk(method) if isinstance(n,ast.For)]
        require(len(loops)==1 and ast.unparse(loops[0].iter)=="('must', 'must not', 'shall shall', 'should')"
                and "w.references(source, model," in ast.unparse(loops[0]),'review case verbs')


def verb_input(values):
    text=Path('WS-000.md').read_text()
    model=Path(rules.MODEL).read_text()
    pair=values['text'],values['model']
    if pair==(text,model):
        return 'matching'
    if pair==(text,model.replace('editor shall','editor must',1)):
        return 'wrong model'
    for verb in ('must','must not','shall shall','should'):
        if pair==(text.replace('editor shall give','editor '+verb+' give',1),model):
            return verb
    raise ValueError('unexpected review inputs')


def review_input(name,frame,observed,event,value=None):
    """REQ-WS-000-152. Inspect the actual inputs before the decision."""
    if name in REGRESSION_INPUTS:
        regression_input(name,frame,observed,value,event)
    if event!="call":
        return
    if name=='test_10_obligation_verb' and frame.f_code is rules.references.__code__:
        observed.append(verb_input(frame.f_locals))
    elif name in ('test_09_p01','test_11_p10','test_11_p11') and frame.f_code.co_name=='assess':
        rows=frame.f_locals['records']['defects']
        events=rows[0]['events']
        if name=='test_09_p01':
            observed.append('events:'+str(len(events)))
        else:
            observed.append(refusal_cause(rows,events))
    elif name in ('test_11_p15','test_11_p16') and frame.f_code.co_name=='check_copy_path':
        path=frame.f_locals['path']
        if path.exists() and path.name.endswith('-index.json'):
            observed.append(link_type(path))


def refusal_cause(rows,events):
    if len(rows)==2 and rows[0]==rows[1]:
        return 'duplicate'
    require(len(rows)==1,'wrong refusal')
    if len(events)==2:
        return 'short'
    require(len(events)==4 and events[1]['correction']=='','wrong correction')
    return 'correction'


def link_type(path):
    import stat
    info=path.lstat()
    if stat.S_ISLNK(info.st_mode):
        return 'symbolic'
    require(stat.S_ISREG(info.st_mode) and info.st_nlink>1,'incorrect link type')
    return 'hard'


def review_sequence(name,observed):
    expected={'test_09_p01':['events:4','events:2','events:3','events:4'],
              'test_10_obligation_verb':['matching','must','must not','shall shall','should','wrong model'],
              'test_11_p10':['correction','short'],'test_11_p11':['duplicate','short'],
              'test_11_p15':['symbolic']*4,'test_11_p16':['hard']*4}
    expected.update(REGRESSION_INPUTS)
    require(observed==expected.get(name,[]),f'wrong review inputs {name} {observed}')


@contextlib.contextmanager
def solver_lifetime(setter):
    """REQ-WS-000-199. Start before construction, including base class calls."""
    previous=sys.getprofile()
    receivers=[]

    def observe(frame,event,value):
        if event=='call' and frame.f_code is setter.__code__:
            values=frame.f_locals
            receiver=values['self']
            setting(receiver,receiver,values['args'],values['keys'])
            receivers.append(receiver)
            require(len(receivers)==1,'multiple solver settings')
        if previous:
            previous(frame,event,value)

    sys.setprofile(observe)
    try:
        yield receivers
        require(len(receivers)==1,'missing solver settings')
    finally:
        sys.setprofile(previous)


def byte_digest(value):
    return hashlib.sha256(value.encode() if isinstance(value,str) else value).hexdigest()


def module_input(script,expected):
    """REQ-WS-000-173. Check code as well as operands."""
    require(byte_digest(script)==expected,'wrong module input')




from verification.contracts_trials import (  # noqa: E402,F401
    ASSIGNMENT, COVERAGE_ZERO, EARLIER, LATER, REGRESSION_INPUTS, TRIALS,
    argument_map, arithmetic, check_ground, check_saved_decision, check_solutions,
    decision_receipts, diagnostic_input, expected_replays, expression_tree, ground,
    issue12_input, issue13_input, launch_input, launch_values, observe_history,
    observe_replay, ordered_single, record_input, regression_input, replay_receipt,
    report_fault, require_replay, review_assertions, trial_declarations, trial_input,
    verify_plan, changed_examples,
)
