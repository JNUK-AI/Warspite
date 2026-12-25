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
            return f'{module}.{frame.f_code.co_name}:{type(error).__name__}:{error}'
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


def launch_input(command,source):
    """REQ-WS-000-173. Capture input type and bytes before the process starts."""
    import stat
    if len(command)!=2 or str(command[1])=='-':
        return 'stream',source
    path=Path(command[1])
    try:
        info=path.lstat()
    except (FileNotFoundError,NotADirectoryError):
        return 'absent',source
    require(stat.S_ISREG(info.st_mode),'changed compiler input')
    return 'file',path.read_bytes()


def launch_values(command,source,result):
    """REQ-WS-000-173. Record both streams, including an empty diagnostic."""
    args=list(map(str,command[1:]))
    try:
        repeated=launch_input(command,source[1])
    except OSError as error:
        raise OSError(' '.join(map(str,command))+': '+str(error)) from error
    require(source==repeated,'changed compiler input')
    return dict(arguments=args,kind=source[0],input=byte_digest(source[1]),output=byte_digest(result.stdout),
                diagnostic=byte_digest(result.stderr),status=result.returncode)


def expression_tree(text):
    """REQ-WS-000-195. Read the limited set of ground operations in the search plan."""
    stack=[[]]
    for token in re.findall(r'[()]|[^\s()]+',text):
        if token=='(':
            stack.append([])
        elif token==')':
            require(len(stack)>1,'unexpected expression end')
            child=stack.pop()
            stack[-1].append(child)
        else:
            stack[-1].append(token)
    require(len(stack)==1 and len(stack[0])==1,'incomplete expression')
    return stack[0][0]


def ground(node,values):
    """REQ-WS-000-195. Evaluate the registered expressions without the solver."""
    if isinstance(node,str):
        return values[node] if node in values else int(node)
    op,*args=node
    if op=='let':
        bindings,body=args
        return ground(body,values|{key:ground(expr,values) for key,expr in bindings})
    operands=[ground(arg,values) for arg in args]
    if op=='and':
        return all(operands)
    if op=='or':
        return any(operands)
    if op=='not':
        only,=operands
        return not only
    return arithmetic(op,operands)


def arithmetic(op,operands):
    if op=='ite':
        condition,yes,no=operands
        return yes if condition else no
    if op=='-':
        return -operands[0] if len(operands)==1 else operands[0]-operands[1]
    if op=='+':
        return sum(operands)
    left,right=operands
    return {'=':left==right,'distinct':left!=right,'>=':left>=right,'<':left<right,
            '>':left>right,'<=':left<=right}[op]


def replay_receipt(number,expression,assignment,evaluated,calls):
    return dict(calls=calls,number=number,expression=byte_digest(expression.encode()),
                assignment=byte_digest(signature_of(assignment).encode()),evaluated=evaluated)


def expected_replays(register,solutions):
    """REQ-WS-000-195. Check the actual solution values independently."""
    plan=register['search_plan']
    numbers=[i for i,row in enumerate(plan,1) if i>=200 and row['outcome']==1]
    require(len(numbers)==84 and numbers==register['solution_numbers'],'replay plan')
    receipts=[]
    for number,example in zip(numbers,solutions,strict=True):
        row=plan[number-1]
        check_example({k:k for k in row['inputs']},example)
        values={}
        for k,kind in row['inputs'].items():
            token=example[k]
            values[k]={'True':True,'False':False}[token] if kind=='Bool' else int(token)
            require(str(values[k])==token,'incorrect solution type')
        require(ground(expression_tree(row['expression']),values) is True,'false solution')
        receipts.append(replay_receipt(number,row['expression'],example,True,['substitute','simplify']))
    return receipts


def check_solutions(results,register,pending=False):
    expected=expected_replays(register,results['solutions'])
    require(signature_of(results.get('replays'))==signature_of([] if pending else expected),'incorrect replay')


def report_fault(rows):
    """REQ-WS-000-152. Check the actual report positions and corrections."""
    events=rows[0]['events']
    if len(rows)==2:
        other=rows[1]['events']
        require(rows[0]['id']==rows[1]['id'] and events[::2]==other[::2] and
                events[1]['correction']!=other[1]['correction'],'different corrections')
        return 'different corrections'
    if len(events)==4 and events[1]['status']=='open':
        return 'misplaced opening'
    return 'events:'+str(len(events))


def record_input(raw):
    try:
        row=decode_record(raw)
        require(ordered_single(row),'record input')
        return '/'.join(row[k] for k in ('type','version','date'))
    except (ValueError,KeyError,TypeError) as exc:
        raise ValueError('record input') from exc


def ordered_single(row):
    return (set(row)=={'document','type','date','version'} and row['document']=='WS-000'
            and rules.calendar_date(row['date']) and rules.version_number(row['version'])>(0,0))


ASSIGNMENT='assignment/2.3/2026-01-01'
LATER='release/2.2/2026-01-02'
EARLIER='release/2.2/2025-12-31'
COVERAGE_ZERO='Host test coverage passed: lines 0/313 (0.0%), functions 0/30 (0.0%), branches 0/1004 (0.0%).'
REGRESSION_INPUTS={
    'test_12_p05':['Use '+v+'.=2' for v in ('5 kPa','12 mL','34 MPa','50 mm','2.5 kg','5 kg/m²','3 m/s²')],
    'test_12_p06':['coverage:0:0:'+COVERAGE_ZERO+'=False'],
    'test_12_p10':['misplaced opening','events:2','events:3','events:4'],
    'test_12_p11':['different corrections','events:2','events:3','events:4'],
    'test_12_p16':['garbage=False',ASSIGNMENT+' '+LATER+'=False',LATER+' '+ASSIGNMENT+'=False',
                   ASSIGNMENT+' '+EARLIER+'=True',EARLIER+' '+ASSIGNMENT+'=False']}


def regression_input(name,frame,observed,value,event):
    """REQ-WS-000-152. Observe calls at the decision boundary."""
    if event!='return':
        return
    if name in TRIALS:
        return trial_input(name,frame,observed,value)
    if name.startswith('test_13_'):
        return issue13_input(name,frame,observed,value)
    return issue12_input(name,frame,observed,value)


def issue12_input(name,frame,observed,value):
    function=frame.f_code.co_name
    args=frame.f_locals
    if name in ('test_12_p10','test_12_p11') and function=='assess':
        observed.append(report_fault(args['records']['defects']))
    elif name=='test_12_p05' and frame.f_code is rules.words.__code__:
        observed.append(args['original']+'='+str(value))
    elif name=='test_12_p06' and function=='check_status':
        observed.append('{name}:{status}:{actual}:'.format(**args)+args['output'].decode()+'='+str(value))
    elif name=='test_12_p16' and frame.f_code is rules.assignment_files.__code__:
        a,b=args['assignment'],args['releases'][0]
        pair='garbage' if a==b and a.read_bytes()==b'garbage' else record_input(a.read_bytes())+' '+record_input(b.read_bytes())
        observed.append(pair+'='+str(value))


def require_replay(calls,evaluated):
    """REQ-WS-000-195. The operations must occur once in order."""
    require(calls==['substitute','simplify'] and evaluated is True,'missing solver replay')


@contextlib.contextmanager
def observe_replay(z,expression,assignment):
    """REQ-WS-000-195. Inspect returns from the actual solver functions."""
    original=sys.getprofile()
    calls=[]
    outputs=[]
    def observe(frame,event,value):
        if event!='return':
            return
        args=frame.f_locals
        if frame.f_code is z.substitute.__code__:
            pairs=args['m']
            require(args['t'] is expression and len(pairs)==len(assignment) and
                    {str(k):str(v) for k,v in pairs}==assignment,'solver replay substitution')
            outputs.append(value)
            calls.append('substitute')
        elif frame.f_code is z.simplify.__code__:
            require(len(outputs)==1 and args['a'] is outputs[0] and z.is_true(value),'solver replay result')
            calls.append('simplify')
    sys.setprofile(observe)
    try:
        yield calls
    finally:
        sys.setprofile(original)
    require_replay(calls,True)


def check_ground(query,example):
    require(example.keys()==query['inputs'].keys(),'saved decision inputs')
    values={'true':True,'false':False}
    for k,kind in query['inputs'].items():
        token=example[k]
        require(type(token) is str,'saved decision type')
        values[k]={'True':True,'False':False}[token] if kind=='Bool' else int(token)
        require(str(values[k])==token,'saved decision value')
    require(ground(expression_tree(query['expression']),values) is True,'false saved decision')


def check_saved_decision(register,entry,row):
    """REQ-WS-000-199 REQ-WS-000-195. Replay each branch and both examples."""
    import inspect
    require(row['arguments']==argument_map(entry),'saved decision arguments')
    tree=ast.parse(inspect.getsource(getattr(rules,entry['owner'])))
    expr=next(item for item in ast.walk(tree.body[0].body[-1]) if isinstance(item,ast.Compare))
    require(row['removed']==ast.unparse(expr),'saved decision fault')
    plan=register['search_plan']
    start=entry['main_start']
    require([q['expression'] for q in plan[start:start+3]]==entry['queries'],'saved decision queries')
    for i,field in enumerate(('valid','counterexample'),1):
        check_ground(plan[start+i],row[field])
    for label,example in row['branches'].items():
        check_ground(plan[entry['branch_queries'][label]],example)


def issue13_input(name,frame,observed,value):
    """REQ-WS-000-152. Capture the fault and the observed decision together."""
    args=frame.f_locals
    target=frame.f_code.co_name
    if name in ('test_13_p09','test_13_p11') and target=='assess':
        events=args['records']['defects'][0]['events']
        observed.append(signature_of([events[0],events[2] if len(events)>2 else None,value['priority']]))
    elif name in ('test_13_p19','test_13_p20') and target=='check_status':
        observed.append(signature_of([args['name'],args['status'],args['actual'],byte_digest(args['output']),value]))
    else:
        diagnostic_input(name,frame,observed,value)


def diagnostic_input(name,frame,observed,value):
    args=frame.f_locals
    target=frame.f_code.co_name
    if name=='test_13_p18' and target=='parse_submission':
        raw=args['raw']
        observed.append(signature_of([raw.hex() if raw is not None else None,value]))
    elif name=='test_13_p12' and frame.f_code is rules.person.__code__ and not value:
        observed.append(signature_of([args['name'],value]))
    elif name=='test_13_f08' and target=='check_solutions':
        changed_examples(args,observed)


def changed_examples(args,observed):
    observed.append(signature_of([(n,example) for n,example,prior in zip(args['register']['solution_numbers'],
        args['results']['solutions'],args['register']['replay_examples'],strict=True) if example!=prior]))


REGRESSION_INPUTS.update({'test_13_f08': ['[[277, {"consistent": "True", "files_match": "True", "replayed": "True"}]]', '[]'],
 'test_13_p09': ['[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, null, 4]',
                 '[{"date": "2026-01-01", "reviewer": "", "status": "open"}, {"date": "2026-01-02", "reviewer": "fixture-technical", "status": "reopened"}, 3]',
                 '[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, null, 3]',
                 '[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, {"date": "2026-01-02", "reviewer": "fixture-technical", "status": "reopened"}, 4]'],
 'test_13_p11': ['[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, null, 4]',
                 '[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, {"date": "2026-01-01", "reviewer": "fixture-technical", "status": "reopened"}, 3]',
                 '[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, null, 4]',
                 '[{"date": "2026-01-01", "reviewer": "fixture-technical", "status": "open"}, {"date": "2026-01-02", "reviewer": "fixture-technical", "status": "reopened"}, 4]'],
 'test_13_p12': ['["fixture-technical\\ufe0f", false]', '["\\u3164", false]', '["\\u3164", false]', '["\\u3164", false]', '["\\u3164", false]'],
 'test_13_p18': ['[null, [{}, {"category": "read", "offset": null}]]',
                 '["7b", [{}, {"category": "syntax", "offset": 1}]]',
                 '["ff", [{}, {"category": "encoding", "offset": 0}]]',
                 '["5b5d", [{}, {"category": "type", "offset": null}]]',
                 '["7b2261223a312c2261223a327d", [{}, {"category": "duplicate", "offset": null}]]',
                 '["7b", [{}, {"category": "syntax", "offset": 1}]]',
                 '["7b7d", [{}, null]]'],
 'test_13_p19': ['["sanitisers", 0, 0, "8e2738e7109d029e7171fca7fa278c9c25f3fe4759c5db714b6cc0679813c17f", true]',
                 '["sanitisers", 0, 0, "77908a33396b5eaadc29af72d3e7d44e5d87fb44e7f6c5a00b6fc60fa99a08a3", false]',
                 '["sanitisers", 0, 0, "406bb9c97f9a2ed45c865ca25dcbae3031e5cc3e0b3e29656aea7fd195f72762", false]'],
 'test_13_p20': ['["sanitisers", 0, 0, "9c7180c092c9b9a80626ab5c0d11a1910de44f8a0168f07da9927fd8d4c9f7b8", false]']})


def review_assertions(name,source):
    if name.startswith('test_13_') and name in REGRESSION_INPUTS:
        for call in ast.walk(ast.parse(textwrap.dedent(source))):
            if isinstance(call,ast.Call) and getattr(call.func,'attr','').startswith('assert'):
                require(not all(isinstance(arg,ast.Constant) for arg in call.args),'constant review assertion')


def argument_map(entry):
    """REQ-WS-000-199. The model assigns variables in parameter order within each sort."""
    names={False:iter('abcdefg'),True:iter('pqr')}
    return {key.rstrip('?'):next(names[key.endswith('?')]) for key in entry['parameters']}


def verify_plan(register,prior):
    """REQ-WS-000-194, 199. Check the independent prefix and approved extension before any search."""
    require(signature_of(register['boundary_examples'])==signature_of(prior['boundary_examples']),'boundary inventory')
    plan=register['search_plan']
    require(plan[:301]==prior['search_plan'] and len(plan)==325 and
            byte_digest(signature_of(plan).encode())=='40599cdcd4dc411742f7ad42bd69b62ad519aa682bb5d53e210c8169099ba833',
            'incorrect search plan')
    for key,entry in register['entries'].items():
        previous=prior['entries'][entry.get('replaces',key)]
        require(signature_of(entry['branch_queries'])==signature_of(previous['branch_queries']),'incorrect branch plan')
        require(type(entry['main_start']) is int and entry['main_start']==previous['main_start']
                and entry['parameters']==previous['parameters'] and entry['queries']==previous['queries'],'incorrect decision plan')


def decision_receipts(results,register):
    """REQ-WS-000-195. Match each observed operation pair to its own registered query."""
    receipts=[]
    def add(group,index,example):
        expr=register['search_plan'][index]['expression']
        receipt=replay_receipt(index+1,expr,example,True,['substitute','simplify'])
        receipts.append(dict(receipt,group=group))
    for key,entry in register['entries'].items():
        row=results['proofs'][key]
        for offset,group in enumerate(('valid','counterexample'),1):
            add(group,entry['main_start']+offset,row[group])
        for branch,index in entry['branch_queries'].items():
            add('branch',index,row['branches'][branch])
    for i,row in enumerate(results['release_faults']):
        add('single',122+2*i,row['input'])
    return sorted(receipts,key=lambda item:item['number'])


def trial_input(name,frame,observed,value):
    """REQ-WS-000-152. Record operands at the named boundary, independently of the assertion count."""
    args=frame.f_locals
    function=frame.f_code.co_name
    if function=='parse_submission' and name in ('test_14_f06','test_14_p19'):
        observed.append(signature_of([args['raw'].hex(),value]))
    elif name=='test_14_p05' and frame.f_code is rules.words.__code__:
        observed.append(signature_of([args['original'],value]))
    elif name=='test_14_p18' and function=='check_status':
        observed.append(signature_of([args['name'],args['status'],args['actual'],byte_digest(args['output']),value]))
    elif name=='test_14_p16' and frame.f_code is rules.person.__code__ and not value:
        observed.append(signature_of([args['name'],value]))
    if function=='history_step':
        observe_history(args,observed,value)


def observe_history(args,observed,result):
    rows=args['rows']
    events=[(item['id'],len(item['events']),item['events'][::2]) for item in rows]
    observed.append(signature_of([events,result['priority'],result['pending'],result['discarded'],result['settled']]))



TRIALS={
    'test_14_f06':'e738ea9ad25820b4bd0d14075163d20c1e75c0ddb7d052aee9bcbed7d865bce7',
    'test_14_p05':'6612d30ceec3a2d487a8942fc4154acefae022654c6af38b36a1c936a6fd1096',
    'test_14_p11':'671156243ebe53ea5b4c27f6dab9b65855e02520fda072e69744604b48a306be',
    'test_14_p12':'fd396d7bccd0856a21121a9bb1f21f4aedf4aba97f82fc7c2f15fb23d46106b2',
    'test_14_p14':'bd00d89229fc953b927dcc819f57fa597750d680a66677e0f696172b754ad5f5',
    'test_14_p16':'2d86643ffa251097b7588e27af111e48221f276af7b2cb5b003eced20e1a0ef0',
    'test_14_p18':'e6c02bc190e45f4e7ee9d3576fda3103376a86dcdaa215d68997dc9b4db7d31a',
    'test_14_p19':'bff6887eee78ba00d3917bfcbb7fca2340411a8183b46fabcbd99c2777bfff25',
}


def trial_declarations():
    result=contract()['trial_inputs']
    require(set(result)==set(TRIALS) and byte_digest(signature_of(result).encode())==
            "56f35f8b8738495a4a1f50049a6175e7ff919ff9363478286678e86bc927403e",'incorrect trial declarations')
    return result


REGRESSION_INPUTS.update(trial_declarations())
