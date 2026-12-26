"""WS-000 replay, launch, plan and trial checks."""
import ast
import contextlib
import hashlib
import json
import re
import stat
import sys
import textwrap
from pathlib import Path

from verification import ws000 as rules
from verification.standard import require
from verification.ws000 import decode_record


def _c():
    from verification import contracts
    return contracts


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
    return dict(arguments=args,kind=source[0],input=_c().byte_digest(source[1]),output=_c().byte_digest(result.stdout),
                diagnostic=_c().byte_digest(result.stderr),status=result.returncode)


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
    return dict(calls=calls,number=number,expression=_c().byte_digest(expression.encode()),
                assignment=_c().byte_digest(_c().signature_of(assignment).encode()),evaluated=evaluated)


def expected_replays(register,solutions):
    """REQ-WS-000-195. Check the actual solution values independently."""
    plan=register['search_plan']
    numbers=[i for i,row in enumerate(plan,1) if i>=200 and row['outcome']==1]
    require(len(numbers)==84 and numbers==register['solution_numbers'],'replay plan')
    receipts=[]
    for number,example in zip(numbers,solutions,strict=True):
        row=plan[number-1]
        _c().check_example({k:k for k in row['inputs']},example)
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
    require(_c().signature_of(results.get('replays'))==_c().signature_of([] if pending else expected),'incorrect replay')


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
COVERAGE_CURRENT='Host test coverage passed: lines 4734/4978 (95.1%), functions 314/314 (100.0%), branches 6694/11681 (57.3%).'
COVERAGE_PREVIOUS='Host test coverage passed: lines 4718/4951 (95.3%), functions 311/311 (100.0%), branches 6676/11627 (57.4%).'
COVERAGE_STALE='Host test coverage passed: lines 4718/4843 (97.4%), functions 311/311 (100.0%), branches 6676/11627 (57.4%).'
REGRESSION_INPUTS={
    'test_12_p05':['Use '+v+'.=2' for v in ('5 kPa','12 mL','34 MPa','50 mm','2.5 kg','5 kg/m²','3 m/s²')],
    'test_12_p06':['coverage:0:0:'+value+'='+result for value,result in (
        (COVERAGE_ZERO,'False'),(COVERAGE_CURRENT,'True'),
        (COVERAGE_PREVIOUS,'False'),(COVERAGE_STALE,'False'))],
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
        observed.append(_c().signature_of([events[0],events[2] if len(events)>2 else None,value['priority']]))
    elif name in ('test_13_p19','test_13_p20') and target=='check_status':
        observed.append(_c().signature_of([args['name'],args['status'],args['actual'],_c().byte_digest(args['output']),value]))
    else:
        diagnostic_input(name,frame,observed,value)


def diagnostic_input(name,frame,observed,value):
    args=frame.f_locals
    target=frame.f_code.co_name
    if name=='test_13_p18' and target=='parse_submission':
        raw=args['raw']
        observed.append(_c().signature_of([raw.hex() if raw is not None else None,value]))
    elif name=='test_13_p12' and frame.f_code is rules.person.__code__ and not value:
        observed.append(_c().signature_of([args['name'],value]))
    elif name=='test_13_f08' and target=='check_solutions':
        changed_examples(args,observed)


def changed_examples(args,observed):
    observed.append(_c().signature_of([(n,example) for n,example,prior in zip(args['register']['solution_numbers'],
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
 'test_13_p19': ['["sanitisers", 0, 0, "03b48ef2a89e64d837af11e121b026a9bd4ef06f51b20eb88d607785ea7a6323", true]',
                 '["sanitisers", 0, 0, "0b9300904876315a631f63e4ff9f5ac5a3410d18374303ac22cb25448600fbc3", false]',
                 '["sanitisers", 0, 0, "30ff5098fc3b5208152de02753147fbddfbe56a96580003f53d81cba917c9b0e", false]'],
 'test_13_p20': ['["sanitisers", 0, 0, "d78471d5506616faddbaa9961770d3df91fe5e63bc5cf7e6bde93dde528dc778", false]']})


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
    require(_c().signature_of(register['boundary_examples'])==_c().signature_of(prior['boundary_examples']),'boundary inventory')
    plan=register['search_plan']
    require(plan[:301]==prior['search_plan'] and len(plan)==325 and
            _c().byte_digest(_c().signature_of(plan).encode())=='40599cdcd4dc411742f7ad42bd69b62ad519aa682bb5d53e210c8169099ba833',
            'incorrect search plan')
    for key,entry in register['entries'].items():
        previous=prior['entries'][entry.get('replaces',key)]
        require(_c().signature_of(entry['branch_queries'])==_c().signature_of(previous['branch_queries']),'incorrect branch plan')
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
        observed.append(_c().signature_of([args['raw'].hex(),value]))
    elif name=='test_14_p05' and frame.f_code is rules.words.__code__:
        observed.append(_c().signature_of([args['original'],value]))
    elif name=='test_14_p18' and function=='check_status':
        observed.append(_c().signature_of([args['name'],args['status'],args['actual'],_c().byte_digest(args['output']),value]))
    elif name=='test_14_p16' and frame.f_code is rules.person.__code__ and not value:
        observed.append(_c().signature_of([args['name'],value]))
    if function=='history_step':
        observe_history(args,observed,value)


def observe_history(args,observed,result):
    rows=args['rows']
    events=[(item['id'],len(item['events']),item['events'][::2]) for item in rows]
    observed.append(_c().signature_of([events,result['priority'],result['pending'],result['discarded'],result['settled']]))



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
    result=_c().contract()['trial_inputs']
    require(set(result)==set(TRIALS) and _c().byte_digest(_c().signature_of(result).encode())==
            "1ec17d32550028a782eafcaf20b30afc9b165e0a71d0b2216d5d1687935322c9",'incorrect trial declarations')
    return result


REGRESSION_INPUTS.update(trial_declarations())
