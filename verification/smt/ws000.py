"""Vanguard entry point for WS-000 decision proofs and regression checks."""
import ast
import inspect
import json
import os
import sys
import unittest
from pathlib import Path

import z3 as z

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from verification import ws000 as rules
import test_ws000
from verification import contracts, record

records = {}
auxiliary = []
searches = []
declarations = contracts.contract()
plans = declarations['auxiliary']
search_log = []
single_queries = []
comparisons = {}


def faulty_copy(function):
    """Remove the first comparison from a copy of a local predicate's return expression."""
    tree = ast.parse(inspect.getsource(function))
    body = tree.body[0].body[-1]
    if not isinstance(body, ast.Return):
        raise ValueError('Expected a decision expression')
    for node in ast.walk(body):
        for field, child in ast.iter_fields(node):
            if isinstance(child, ast.Compare):
                fault = ast.unparse(child)
                setattr(node, field, ast.copy_location(ast.Name(id='always', ctx=ast.Load()), child))
                scope = {'__builtins__': {'type':type, 'int':int}, 'always': z.BoolVal(True), 'wording': rules.wording, 'typed_inputs':rules.typed_inputs}
                exec(compile(tree, '<WS-000 fault>', 'exec'), scope)
                return scope[function.__name__], fault
    raise ValueError('No comparison to remove')


def emit_search(event):
    if os.getenv('WS_RUN'):
        path = ROOT/'build/verification/runs'/os.environ['WS_RUN']/'searches.jsonl'
        with path.open('a') as stream:
            print(json.dumps(event,sort_keys=True),file=stream)


class CheckedSolver(z.Solver):
    """Check the calls that supply assumptions and limits to Z3."""
    def set(self, *args, **kwargs):
        if args or kwargs.keys() != {'timeout'}:
            raise ValueError('unexpected solver settings')
        self.limit = kwargs['timeout']
        contracts.solver_call(self.limit, (), declarations['limits']['solver_time']['milliseconds'])
        super().set(*args, **kwargs)

    def check(self, *assumptions):
        contracts.solver_call(self.limit, assumptions, declarations['limits']['solver_time']['milliseconds'])
        contracts.check_query(self.expected, [v.sexpr() for v in self.assertions()])
        seq = len(search_log)
        request = dict(expression=self.expected,inputs=self.inputs,assumptions=[],milliseconds=self.limit)
        contracts.search_request(declarations['search_plan'],seq,request)
        if self.used:
            raise ValueError('duplicate solver call')
        self.used = True
        emit_search(dict(number=seq+1,request=request))
        outcome = 0
        try:
            result = super().check(*assumptions)
            outcome = {str(z.sat):1,str(z.unsat):-1}.get(str(result),0)
        finally:
            emit_search(dict(number=seq+1,outcome=outcome))
        event = dict(request,outcome=outcome)
        contracts.check_auxiliary(declarations['search_plan'][seq],event)
        search_log.append(event)
        return result


def query(expr, plan=None, captures=None):
    with contracts.solver_lifetime(z.Solver.set) as settings:
        solver = CheckedSolver()
        result = search(solver,expr,plan,captures)
        if len(settings)!=1 or settings[0] is not solver:
            raise ValueError('wrong solver receiver')
        return result


def search(solver,expr,plan,captures):
    solver.add(expr)
    submitted = [term.sexpr() for term in solver.assertions()]
    contracts.check_query(expr.sexpr(), submitted)
    if plan is not None:
        contracts.check_query(plan, submitted)
        captures.append(submitted[0])
    else:
        observed_query = dict(expression=submitted[0],inputs={str(v):str(v.sort()) for v in z.z3util.get_vars(expr)})
        contracts.check_auxiliary(plans[len(auxiliary)],observed_query)
        auxiliary.append(observed_query)
    solver.expected = submitted[0]
    solver.inputs = {str(v):str(v.sort()) for v in z.z3util.get_vars(expr)}
    solver.used = False
    with contracts.solver_boundary(z.Solver.check, solver, z.Solver.set):
        solver.set(timeout=2000)
        result = solver.check()
    if result == z.unsat:
        return -1, {}
    if result != z.sat:
        raise ValueError(solver.reason_unknown())
    model = solver.model()
    values = {str(x): str(model.eval(x, model_completion=True)) for x in z.z3util.get_vars(expr)}
    if not z.is_true(model.eval(expr, model_completion=True)):
        raise ValueError('invalid solver example')
    return 1, values


def parameters_of(function):
    """REQ-WS-000-196. The release predicate unpacks one ordered sequence."""
    if function is not rules.release:
        return list(inspect.signature(function).parameters)
    tree=ast.parse(inspect.getsource(function))
    fields=tree.body[0].body[1].targets[0].elts
    return [field.id for field in fields]


def proof_domain(key,function,inputs,reject):
    declared = register[key]['parameters']
    parameters = parameters_of(function)
    names = [param.rstrip('?') for param in declared]
    types = [z.BoolSort() if param.endswith('?') else z.IntSort() for param in declared]
    symbols = [v for v in inputs if z.is_const(v) and v.decl().kind() == z.Z3_OP_UNINTERPRETED]
    if (parameters != names or [v.sort() for v in inputs] != types or
            not rules.domain(len(types), len({v.get_id() for v in symbols}), len(inputs)-len(symbols))):
        raise ValueError(f'proof domain mismatch {key}')
    if not set(z.z3util.get_vars(reject)) == set(inputs):
        raise ValueError(f'incomplete rejection domain {key}')
    accept = function(*inputs)
    if set(z.z3util.get_vars(accept)) != set(inputs):
        raise ValueError(f'incomplete decision domain {key}')
    return accept,parameters


def branch_examples(inputs,parameters,accept,reject):
    examples = {}
    for variable, param in zip(inputs, parameters):
        if z.is_bool(variable):
            for value in (False, True):
                # Require both branches to have a definite decision.
                outcome, model = query(z.And(variable == value, accept != reject))
                if outcome != 1:
                    raise ValueError(f'unreachable branch {param}')
                examples[f'{param}={value}'] = model
    return examples


def verify(section, function, inputs, reject):
    name = function.__name__
    key = sections[str(section)][0]
    if register[key]['owner'] != name:
        raise ValueError('wrong section owner')
    if function is not getattr(rules, name) or key in records:
        raise ValueError(f'wrong function or repeated proof {key}')
    accept,parameters = proof_domain(key,function,inputs,reject)
    examples = branch_examples(inputs,parameters,accept,reject)
    mutant, removed = faulty_copy(function)
    declared_queries = register[key]['queries']
    captured = []
    disagreement, example = query(accept == reject, declared_queries[0], captured)
    witness, valid = query(z.And(accept, z.Not(reject)), declared_queries[1], captured)
    # Keep the domain and original property fixed. Only the implementation changes.
    fault_query = z.And(mutant(*inputs), reject, z.Not(accept))
    fault, counterexample = query(fault_query, declared_queries[2], captured)
    results = [disagreement, witness, fault]
    if results != [-1, 1, 1] or not rules.proof(*results):
        raise ValueError(f'{key} failed {results} {example}')
    searches.append((key,inputs,accept,reject,mutant(*inputs),removed))
    records[key] = dict(section=section, function=name, test='test_'+name,
                        expected=[-1, 1, 1], actual=results, valid=valid, branches=examples,
                        arguments=dict(zip(parameters, map(str, inputs))),
                        removed=removed, counterexample=counterexample,
                        queries=captured)
    saved = records[key]['counterexample']
    contracts.check_example(records[key]['arguments'], saved)
    values = [z.BoolVal({'True':True, 'False':False}[saved[str(v)]]) if z.is_bool(v)
              else z.IntVal(saved[str(v)]) for v in inputs]
    replay = z.And(mutant(*values), z.Not(function(*values)),
                   z.substitute(reject, *zip(inputs, values)))
    if not z.is_true(z.simplify(replay)):
        raise ValueError('fault example does not reproduce')


ids = rules.audit_draft(ROOT)
sections = rules.extract((ROOT/'WS-000.md').read_text(), 'WS-000')
register = contracts.contract()['entries']
a, b, c, d, e, f, g = z.Ints('a b c d e f g')
p, q, r = z.Bools('p q r')
verify(1, rules.document, (a, b), z.Or(a <= 0, a > 2**256, b != a))
verify(2, rules.identifier, (a, b, c, p),
       z.Or(a != 1, c <= 0, z.And(b != 0, b != c), p))
verify(3, rules.obligation, (a, b, c, d),
       z.Or(a != 1, b != 1, c != 0, d != 1))
verify(4, rules.complete, (a, b, c, p),
       z.Not(z.Or(z.And(a == 1, b == 0, c == 0),
                  z.And(z.Not(p), a == 0, b == 1, c == 1))))
verify(5, rules.writing, (p, a, b),
       z.Or(a < 1, b < 1, b > 6, a > z.If(p, 20, 25)))
verify(6, rules.matching, (a, b, c),
       z.Or(a != b, a != 1, c != 0))
verify(7, rules.evidence, (a, b, c, d),
       z.Or(a != 1, b <= 0, c != d, d != b))
verify(8, rules.proof, (a, b, c),
       z.Or(a != -1, b != 1, c != 1))
verify(9, rules.change, (a, b, c, d),
       z.Or(a != b, c != 0, d != 0))
verify(10, rules.release, (a, b, c, d, e, f, g, p),
       z.Or(a <= 0, a > 2**256, b <= 0, b > 2**256, a != c, c != e, b != d, d != f, g != 0, z.Not(p)))

# Compare the executable state selector with the table on all boolean combinations.
status = z.Int('status')
revision, released, breaking = z.Bools('revision released breaking')
invalid = z.Or(z.And(status == 0, released), z.And(status == 2, z.Not(released)),
               z.And(revision, status != 1))
state_rule = z.If(invalid, 5, z.If(status == 0, 0, z.If(revision, 1,
                  z.If(z.Not(released), 2, z.If(breaking, 4, 3)))))
transitions = []
for mask in range(32):
    flags = [('none', 'open', 'released', 'abandoned')[mask // 8],
             *[bool(mask & bit) for bit in (4, 2, 1)]]
    chosen = rules.version_state(*flags)
    binding = [status == mask // 8] + [v == flag for v, flag in zip((revision,released,breaking), flags[1:])]
    if query(z.And(*binding, state_rule != chosen))[0] != -1:
        raise ValueError('wrong version state')
    transitions.append(dict(flags=flags,state=chosen))

# A non-initial version has at least one positive component.
base = z.And(a >= 0, b >= 0, a + b > 0)
version_guards = [z.And(e == 0, a == 0, b == 0)] + [z.And(e == i, base) for i in range(1, 5)]
version_guards.append(z.Not(z.Or(version_guards)))
if query(z.Sum([z.If(x, 1, 0) for x in version_guards]) != 1)[0] != -1:
    raise ValueError('version cases overlap')
verify(11, rules.version, (a, b, c, d, e),
       z.Not(z.Or(z.And(version_guards[0], c == 0, d == 1),
                  z.And(version_guards[1], c == a, d == b),
                  z.And(z.Or(*version_guards[2:4]), c == a, d == b+1),
                  z.And(version_guards[4], c == a+1, d == 0))))
if query(z.And(rules.version(a,b,c,d,e), rules.version(a,b,f,g,e), z.Or(c != f, d != g)))[0] != -1:
    raise ValueError('two version results')
verify(12, rules.partition, (a, b), z.Or(a != 1, b != 1))
verify(13, rules.executed, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(14, rules.domain, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(15, rules.appointed, (a, b, c, p), z.Or(a <= 0, b <= 0, c <= 0, b == c, a == b, a == c, z.Not(p)))
verify(16, rules.stages, (a, b, c), z.Or(a < 1, a != b, c != 0))

verify(17, rules.authority, (p, q, r), z.Or(z.Not(p), z.And(q, z.Not(r))))
verify(18, rules.closure, (a, b, c), z.Or(a != 0, b != 0, c != 0))
verify(19, rules.duty, (a, p, q, r), z.Or(a != 1, z.Not(p), z.Not(q), z.Not(r)))
verify(20, rules.language, (a, b, c), z.Or(a < 0, b != a, c != 0))

verify(21, rules.launch_plan, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(22, rules.audit, (a, b, c), z.Or(a < 0, a != b, c != 0))
if records.keys() != ids:
    raise ValueError('Incomplete decision proofs')

# Each failure in the release table must be sufficient on its own.
checks = (z.And(a > 0, a <= 2**256), z.And(b > 0, b <= 2**256), c == a, d == b, e == a, f == b, g == 0, p)
accept = rules.release(a, b, c, d, e, f, g, p)
release_faults = []
for index, condition in enumerate(checks):
    single = z.And([z.Not(v) if i == index else v for i, v in enumerate(checks)])
    single_queries.append(z.And(single, z.Not(accept)))
    status, case = query(single_queries[-1])
    if status != 1 or query(z.And(single, accept))[0] != -1:
        raise ValueError(f'release condition {condition} is ineffective')
    release_faults.append({'failed':str(condition), 'input':case})

# Priority is evidence, review, defect, permission. Cover all eight combinations.
bad_evidence, bad_review, defect = z.Bools('bad_evidence bad_review defect')
guards = [bad_evidence, z.And(z.Not(bad_evidence), bad_review),
          z.And(z.Not(bad_evidence), z.Not(bad_review), defect),
          z.Not(z.Or(bad_evidence, bad_review, defect))]
count = z.Sum([z.If(x, 1, 0) for x in guards])
outcome = z.Sum([z.If(x, i, 0) for i, x in enumerate(guards, 1)])
expected = z.If(bad_evidence, 1, z.If(bad_review, 2, z.If(defect, 3, 4)))
if query(z.Or(count != 1, outcome != expected))[0] != -1:
    raise ValueError('release cases overlap, omit an input or give a conflicting result')
cases = []
for bits in range(8):
    flags = [bool(bits & mask) for mask in (4, 2, 1)]
    selected = rules.priority(*flags)
    assignment = [v == value for v, value in zip((bad_evidence, bad_review, defect), flags)]
    if query(z.And(*assignment, expected != selected))[0] != -1:
        raise ValueError('executable priority differs from model')
    matches = [[(i if i < 4 else None, i == 4, ('eligibility', i), 'source unchanged')]
               for i, guard in enumerate(guards, 1)
               if query(z.And(*assignment, guard))[0] == 1]
    if not rules.unique_outcome(matches) or matches[0][0][2][1] != selected:
        raise ValueError('ambiguous release outcome')
    cases.append(dict(flags=flags, result=selected, outcome=json.loads(json.dumps(matches[0][0]))))

# For one proposed extension, preserve the prefix on every refusal.
old, proposed = z.Ints('old proposed')
stored, authorised, intact = z.Bools('stored authorised intact')
history_domain = z.And(old >= 0, proposed >= old)
commit = z.And(stored, authorised, intact)
head = z.If(commit, proposed, old)
wrong = z.Or(head < old, z.And(z.Not(commit),head != old), z.And(commit,head != proposed))
if query(z.And(history_domain,wrong))[0] != -1:
    raise ValueError('history prefix change')
if query(z.And(history_domain,commit,head > old))[0] != 1:
    raise ValueError('unreachable history extension')
if query(z.And(history_domain,z.Not(intact),stored,authorised,proposed != head))[0] != 1:
    raise ValueError('history fault undetected')


# One existing event, an opening and a proposed closure. Each identity is opaque.
prior_id, claimed_id, opening_id, closure_id = z.Ints('prior_id claimed_id opening_id closure_id')
repaired, accounted, published, opening_ok = z.Bools('repaired accounted published opening_ok')
same_prefix = prior_id == claimed_id
append_open = z.And(intact,stored,same_prefix,opening_ok)
append_closed = z.And(append_open,authorised)
length = z.If(append_closed,3,z.If(append_open,2,1))
first = z.If(append_open,claimed_id,prior_id)
second = z.If(append_open,opening_id,prior_id)
last = z.If(append_closed,closure_id,second)
permission = z.And(append_closed,repaired,accounted,published)
lost = z.Or(first != prior_id,z.And(length >= 2,second != opening_id),
            z.And(length == 3,last != closure_id),z.And(z.Not(append_open),length != 1),
            z.And(append_open,z.Not(authorised),length != 2))
unsafe = z.And(permission,z.Or(length != 3,z.Not(repaired),z.Not(accounted),z.Not(published)))
if query(z.Or(lost,unsafe))[0] != -1:
    raise ValueError('history or publication mismatch')
if query(z.And(append_open,z.Not(authorised),length == 2,last == opening_id))[0] != 1:
    raise ValueError('missing partial extension')
if query(z.And(permission,first == prior_id,last == closure_id))[0] != 1:
    raise ValueError('missing publication')
if query(z.And(append_closed,published,repaired,z.Not(accounted),z.Not(permission)))[0] != 1:
    raise ValueError('undetected recovery omission')
if query(z.And(stored,intact,opening_ok,claimed_id != prior_id,length == 1))[0] != 1:
    raise ValueError('undetected prefix substitution')


# Sections 12 and 18. Only a new decision can authorise the next closure.
initial, opened, closed, again, final = range(5)
repair, matched, approve1, approve2, distinct = z.Bools('repair matched approve1 approve2 distinct')
opened_state = z.If(stored,opened,initial)
first_close = z.And(opened_state == opened,repair,matched,approve1)
first_state = z.If(first_close,closed,opened_state)
reported = z.If(first_state == closed,again,first_state)
second_close = z.And(reported == again,approve2,distinct)
end_state = z.If(second_close,final,reported)
can_issue = z.And(published,end_state == final)
safe = z.And(stored,repair,matched,approve1,approve2,distinct,published)
if query(can_issue != safe)[0] != -1:
    raise ValueError('recovery permission mismatch')
if query(z.And(can_issue,reported == again))[0] != 1:
    raise ValueError('missing recovery witness')
if query(z.And(published,reported == again,approve2,z.Not(distinct),z.Not(safe)))[0] != 1:
    raise ValueError('missing repeated decision fault')
if query(z.And(z.Not(approve1),reported >= closed))[0] != -1:
    raise ValueError('unauthorised recovery closure')
if query(z.And(stored,z.Not(repair),end_state == opened))[0] != 1:
    raise ValueError('missing pending report')
if query(z.And(reported == again,z.Not(approve2),end_state != again))[0] != -1:
    raise ValueError('lost reopening')


# REQ-WS-000-198, 156. Track a refused report independently of the accepted prefix.
refused, shorter, same_report, fresh = z.Bools('refused shorter same_report fresh')
pending = z.And(refused, z.Or(shorter, z.Not(same_report), z.Not(fresh)))
proposed = z.And(published, approve1, z.Not(pending))
required = z.And(published, approve1, z.Implies(refused, z.And(z.Not(shorter),same_report,fresh)))
if query(proposed != required)[0] != -1:
    raise ValueError('pending report disagreement')
if query(z.And(refused, proposed, fresh))[0] != 1:
    raise ValueError('missing reconciled history')
if query(z.And(refused, shorter, published, approve1, z.Not(required)))[0] != 1:
    raise ValueError('missing truncated history fault')

# REQ-WS-000-196, 154. A failed exit cannot be hidden by the status writer.
exit_code, saved_code = z.Ints('exit_code saved_code')
log_pass = z.Bool('log_pass')
read_review = z.And(exit_code == saved_code, saved_code == 0, log_pass)
if query(read_review != z.And(exit_code == 0, saved_code == 0, log_pass))[0] != -1:
    raise ValueError('status disagreement')
if query(read_review)[0] != 1:
    raise ValueError('missing complete run')
if query(z.And(saved_code == 0, exit_code != 0, log_pass, z.Not(read_review)))[0] != 1:
    raise ValueError('missing status fault')


# REQ-WS-000-189, 164, 191, 192, 152, 173. Keep each omitted check observable.
properties = []
solution_numbers = []
solutions = []


def obligation(accepted, rejected, faulty):
    expressions = (accepted == rejected, accepted, z.And(faulty, rejected, z.Not(accepted)))
    results = []
    for expression in expressions:
        outcome, assignment = query(expression)
        results.append(outcome)
        if outcome == 1:
            properties.append(expression)
            solution_numbers.append(len(search_log))
            solutions.append(assignment)
    if results != [-1, 1, 1]:
        raise ValueError('incomplete evidence property')


operation, planned, setter, receiver, options = z.Ints('operation planned setter receiver options')
obligation(z.And(read_review, operation == planned), z.Or(z.Not(read_review), operation != planned), read_review)
obligation(z.And(setter == receiver, options == 1), z.Or(setter != receiver, options != 1), options == 1)
obligation(z.And(setter == receiver, options == 1), z.Or(setter != receiver, options != 1), setter == receiver)
duplicate, invalid_close, reopening, included = z.Bools('duplicate invalid_close reopening included')
retained = z.Or(z.Not(reopening), included)
obligation(retained, z.And(reopening, z.Not(included)), z.Or(retained,duplicate,invalid_close))
links, position, expected_position = z.Ints('links position expected_position')
symbolic, called, equal = z.Bools('symbolic called equal')
obligation(z.And(links == 1, z.Not(symbolic)), z.Or(links != 1, symbolic), z.Not(symbolic))
obligation(z.And(called, equal, position == expected_position),
           z.Or(z.Not(called), z.Not(equal), position != expected_position), equal)


# REQ-WS-000-201 and 188. An earlier refusal cannot erase a valid report.
changed_prefix, even, valid, already = z.Bools('changed_prefix even valid already')
reported = z.And(even,valid,z.Not(already))
omitted = z.Or(z.Not(even),z.Not(valid),already)
obligation(reported, omitted, z.And(valid,z.Not(already)))
obligation(omitted, reported, z.Or(omitted,changed_prefix))
obligation(omitted, reported, z.Or(omitted,duplicate))
obligation(omitted, reported, z.Or(omitted,invalid_close))
# REQ-WS-000-194, 152, 189, 164 and 192. Exercise each omission independently.
terms = z.Bools('scope methods live_args actual_result totals full_command only_timeout decoded_review')
for index in range(len(terms)):
    obligation(z.And(*terms),z.Or(*[z.Not(term) for term in terms]),z.And(*(terms[:index]+terms[index+1:])))


# REQ-WS-000-198 and 191. Use the trusted prefix even after a refused edit.
known_date, report_date = z.Ints('known_date report_date')
new_position, sound, matched, closed, pending_before = z.Bools('new_position sound matched closed pending_before')
date_ok = report_date >= known_date
keep = z.And(new_position, sound, date_ok)
discard = z.Or(z.Not(new_position),z.Not(sound),report_date < known_date)
obligation(keep,discard,z.And(new_position,sound))
obligation(discard,keep,z.Or(discard,changed_prefix))
pending_after = z.And(z.Or(pending_before,keep),z.Not(matched))
clear = z.Or(matched,z.And(z.Not(pending_before),discard))
obligation(pending_after,clear,z.Or(pending_before,keep))
obligation(clear,pending_after,z.Not(keep))
obligation(z.And(closed,clear),z.Or(z.Not(closed),pending_after),closed)
# REQ-WS-000-194, 186 and 192. Missing evidence and inconsistent decisions.
files_match, replayed, consistent = z.Bools('files_match replayed consistent')
for omission in (z.And(replayed,consistent),z.And(files_match,consistent),z.And(files_match,replayed)):
    obligation(z.And(files_match,replayed,consistent),
               z.Or(z.Not(files_match),z.Not(replayed),z.Not(consistent)),omission)


# REQ-WS-000-201, 188. Recheck a report after the closure becomes authoritative.
authoritative, too_early, settled, competing, fresh = z.Bools('authoritative too_early settled competing fresh')
obsolete = z.And(authoritative,too_early)
outstanding = z.And(pending_before,z.Not(obsolete),z.Not(matched))
accounted = z.Or(z.Not(pending_before),obsolete,matched)
obligation(accounted,outstanding,z.Or(accounted,too_early))
obligation(outstanding,accounted,z.And(pending_before,z.Not(matched)))
may_advance = z.Or(z.Not(competing),z.And(settled,fresh))
blocked = z.And(competing,z.Or(z.Not(settled),z.Not(fresh)))
obligation(may_advance,blocked,z.Or(may_advance,settled))
obligation(blocked,may_advance,competing)
# REQ-WS-000-195, 192. Refuse publication without checked data and observed calls.
substituted, simplified, locations_ok, stored_ok = z.Bools('substituted simplified locations_ok stored_ok')
publish_ok = z.And(accounted,may_advance,locations_ok,stored_ok)
refuse = z.Or(outstanding,blocked,z.Not(locations_ok),z.Not(stored_ok))
obligation(publish_ok,refuse,z.And(accounted,may_advance,stored_ok))
obligation(publish_ok,refuse,z.And(accounted,may_advance,locations_ok))
obligation(z.And(substituted,simplified),z.Or(z.Not(substituted),z.Not(simplified)),simplified)
obligation(z.And(substituted,simplified),z.Or(z.Not(substituted),z.Not(simplified)),substituted)


# REQ-WS-000-201, 198, 200. The proposed event cannot add itself to the earlier set.
choice,first_report,second_report = z.Ints('choice first_report second_report')
member = z.Or(choice==first_report,choice==second_report)
absent = z.And(choice!=first_report,choice!=second_report)
submitted = z.Bool('submitted')
obligation(member,absent,z.Or(member,submitted))
copies_ok,editor_ok,technical_new = z.Bools('copies_ok editor_ok technical_new')
appointment_day,report_day,selection_day,approval_day = z.Ints('appointment_day report_day selection_day approval_day')
dated = z.And(appointment_day<=selection_day,report_day<=selection_day,selection_day<=approval_day)
wrong_day = z.Or(selection_day<appointment_day,selection_day<report_day,selection_day>approval_day)
for missing in (z.And(report_day<=selection_day,selection_day<=approval_day),
                z.And(appointment_day<=selection_day,selection_day<=approval_day),
                z.And(appointment_day<=selection_day,report_day<=selection_day)):
    obligation(dated,wrong_day,missing)
permitted = z.And(member,copies_ok,editor_ok,technical_new,dated)
refused = z.Or(absent,z.Not(copies_ok),z.Not(editor_ok),z.Not(technical_new),wrong_day)
obligation(permitted,refused,z.And(copies_ok,editor_ok,technical_new,dated))
obligation(permitted,refused,z.And(member,copies_ok,editor_ok,dated))
# REQ-WS-000-203, 152. Independent checks precede publication.
extension_ok,operands_ok = z.Bools('extension_ok operands_ok')
ready = z.And(permitted,extension_ok,operands_ok)
stop = z.Or(refused,z.Not(extension_ok),z.Not(operands_ok))
obligation(ready,stop,z.And(permitted,operands_ok))
obligation(ready,stop,z.And(permitted,extension_ok))


class Observed(unittest.TextTestResult):
    """Capture returns and assertion outcomes from the named test itself."""
    def startTest(self, case):
        super().startTest(case)
        observed.append(case.id())
        self.review_inputs = []
        self.live_names = []
        self.count_result = None
        self.pending = None
        self.events = []
        self.bound = []
        self.binding = None
        self.method = getattr(case, case._testMethodName).__code__
        self.inspect_inputs = self.method.co_name in (*contracts.REVIEW_CALLS,*contracts.REGRESSION_INPUTS,'test_09_p01','test_10_obligation_verb')
        if self.method.co_name in declarations['comparisons']:
            contracts.comparison_source(inspect.getsource(self.method))
        contracts.review_case(self.method.co_name, inspect.getsource(self.method))
        self.key = case.shortDescription()
        name = records[self.key]['function']
        self.target = getattr(rules, name)
        self.primary = case._testMethodName == 'test_'+name
        if self.primary:
            contracts.direct_assertions(inspect.getsource(self.method),'w.'+name)
        if self.method.co_name in declarations['live_calls']:
            contracts.direct_assertions(inspect.getsource(self.method),'r.live_outputs',2)
        self.active_case = case
        self.completed = []
        self.original = sys.getprofile()
        sys.setprofile(self.observe)

    def observe(self, frame, event, value):
        if self.inspect_inputs:
            contracts.review_input(self.method.co_name,frame,self.review_inputs,event,value)
        if event == 'call' and frame.f_code is unittest.case._AssertRaisesContext.__exit__.__code__:
            exc = frame.f_locals['exc_value']
            if exc is not None:
                self.diagnostic = contracts.rejection(exc)
        if event == 'return':
            if frame.f_code is unittest.case._AssertRaisesContext.__exit__.__code__ and value is True:
                self.completed.append(self.diagnostic)
            if frame.f_code.co_name.startswith('assert') and frame.f_locals.get('self') is self.active_case:
                self.completed.append(frame.f_code.co_name)
        if frame.f_back is not None and frame.f_back.f_code is self.method:
            self.observe_test(frame,event,value)

    def observe_test(self,frame,event,value):
        if self.method.co_name == 'test_08_r02_description':
            self.observe_count(frame,event,value)
        if self.method.co_name in declarations['comparisons']:
            self.compare(frame,event,value)
        if self.method.co_name in declarations['live_calls']:
            self.observe_live(frame,event,value)
        if self.primary:
            self.observe_primary(frame,event,value)

    def observe_primary(self,frame,event,value):
        if event == 'return' and frame.f_code is self.target.__code__:
            self.pending = {'input':{k: frame.f_locals[k] for k in parameters_of(self.target)},
                            'actual':value}
        if event == 'call' and self.pending and frame.f_code in (
                unittest.TestCase.assertTrue.__code__, unittest.TestCase.assertFalse.__code__):
            expected = frame.f_code is unittest.TestCase.assertTrue.__code__
            if self.pending['actual'] is not frame.f_locals['expr']:
                raise ValueError('assertion did not compare the direct result')
            self.events.append(dict(self.pending, expected=expected))
            if os.getenv('WS_RUN'):
                with (ROOT/'build/verification/runs'/os.environ['WS_RUN']/'assertions.jsonl').open('a') as log:
                    print(json.dumps(dict(key=self.key, test=self.method.co_name, index=len(self.events),
                                          run=os.environ['WS_RUN'], **self.events[-1]),sort_keys=True), file=log)
            self.pending = None

    def observe_count(self,frame,event,value):
        if frame.f_code is rules.words.__code__ and event=='return':
            self.count_result = value
        if frame.f_code is unittest.TestCase.assertEqual.__code__ and event=='call':
            self.completed.append(contracts.description_count(
                self.count_result,frame.f_locals['first'],frame.f_locals['second']))

    def observe_live(self,frame,event,value):
        if event=='return' and frame.f_code is record.live_outputs.__code__:
            self.pending = (frame.f_back.f_locals['name'],value)
        if event=='call' and frame.f_code in (unittest.TestCase.assertTrue.__code__,unittest.TestCase.assertFalse.__code__):
            if not self.pending or self.pending[1] is not frame.f_locals['expr']:
                raise ValueError('missing live result')
            name,observed = self.pending
            self.live_names.append(name)
            expected = frame.f_code is unittest.TestCase.assertTrue.__code__
            self.completed.append(f'live_outputs:{name}:{observed}:{expected}')
            self.pending = None

    def compare(self, frame, event, value):
        if frame.f_code is contracts.compare_decision.__code__ and event == 'return':
            if type(value) is dict:
                self.bound.append(value)

    def stopTest(self, case):
        sys.setprofile(self.original)
        if self.method.co_name in declarations['live_calls']:
            contracts.live_order(declarations['live_calls'][self.method.co_name],self.live_names)
        contracts.review_sequence(self.method.co_name,self.review_inputs)
        self.completed.extend(self.review_inputs)
        observations[case.id()] = self.completed
        if self.method.co_name in declarations['comparisons']:
            comparisons[self.method.co_name] = self.bound
        if os.getenv('WS_RUN'):
            path = ROOT/'build/verification/runs'/os.environ['WS_RUN']/'observations.jsonl'
            with path.open('a') as stream:
                print(json.dumps(dict(test=case.id(),methods=self.completed,comparisons=self.bound),sort_keys=True),file=stream)
        if self.primary:
            records[self.key]['assertions'] = self.events
        super().stopTest(case)


observed = []
observations = {}
suite = unittest.defaultTestLoader.loadTestsFromModule(test_ws000)
result = unittest.TextTestRunner(resultclass=Observed).run(suite)
if not result.wasSuccessful() or result.skipped or result.expectedFailures:
    raise ValueError('WS-000 regression failed')
for key, row in records.items():
    events = row.get('assertions', [])
    for event, declaration in zip(events, register[key]['cases'], strict=True):
        event['id'] = declaration['id']
    contracts.check_assertions(register[key], events)
    failures = sum(x['actual'] != x['expected'] for x in events)
    if not rules.executed(register[key]['assertions'], len(events), failures):
        raise ValueError(f'{key} expected {register[key]["assertions"]} assertions, observed {len(events)}')
target = ROOT / 'build/verification/ws000-proofs.json'
target.parent.mkdir(parents=True, exist_ok=True)
with contracts.version_boundary(z.get_version_string) as observed_versions:
    reported_version = z.get_version_string()
contracts.version_observation(reported_version, observed_versions)
data = dict(replays=[],solutions=solutions,solver_version=reported_version,comparisons=comparisons, search_log=search_log, auxiliary=auxiliary, observations=observations, proofs=records, tests=observed, regressions=result.testsRun,
    run=os.getenv('WS_RUN'), transitions=transitions, release_faults=release_faults, cases=cases)
contracts.check_solutions(data, declarations, pending=True)
if os.getenv('WS_RUN') and not record.trace_logs(ROOT/'build/verification/runs'/os.environ['WS_RUN'],data):
    raise ValueError('inconsistent observation or search log')
target.write_text(json.dumps(data, indent=2) + '\n')

# Replay the bytes that will enter the receipt, including the changed predicate.
def replay_saved(expression, example):
    variables = z.z3util.get_vars(expression)
    contracts.check_example({str(v):str(v) for v in variables},example)
    bindings = []
    for variable in variables:
        token = example[str(variable)]
        if not isinstance(token,str):
            raise ValueError('wrong saved value type')
        value = z.BoolVal({'True':True,'False':False}[token]) if z.is_bool(variable) else z.IntVal(token)
        if str(value) != token:
            raise ValueError('wrong saved value')
        bindings.append((variable,value))
    if not z.is_true(z.simplify(z.substitute(expression,*bindings))):
        raise ValueError('saved example does not satisfy the query')
    return True


saved_run = rules.decode_record(target.read_bytes())
contracts.check_solutions(saved_run, declarations, pending=True)
for expression, assignment in zip(properties,saved_run['solutions'],strict=True):
    with contracts.observe_replay(z,expression,assignment) as calls:
        evaluated = replay_saved(expression,assignment)
    contracts.require_replay(calls,evaluated)
    number=solution_numbers[len(saved_run['replays'])]
    saved_run['replays'].append(contracts.replay_receipt(number, expression.sexpr(),assignment,evaluated,calls))
def replay_decision(group,index,expr,example):
    with contracts.observe_replay(z,expr,example) as calls:
        result=replay_saved(expr,example)
    contracts.require_replay(calls,result)
    receipt=contracts.replay_receipt(index+1,expr.sexpr(),example,result,calls)
    saved_run['decision_replays'].append(dict(receipt,group=group))


saved_run['decision_replays']=[]
for key,inputs,original,rejection,changed,comparison in searches:
    entry=register[key]
    row = saved_run['proofs'][key]
    if row['removed'] != comparison or list(row['arguments'].values()) != list(map(str,inputs)):
        raise ValueError('wrong saved parameters or comparison')
    replay_decision('valid',entry['main_start']+1,z.And(original,z.Not(rejection)),row['valid'])
    replay_decision('counterexample',entry['main_start']+2,z.And(changed,rejection,z.Not(original)),row['counterexample'])
    for branch,example in row['branches'].items():
        name,value = branch.split('=')
        variable = inputs[list(row['arguments']).index(name)]
        replay_decision('branch',entry['branch_queries'][branch],z.And(variable == (value=='True'),original != rejection),example)

for i,(expr,row) in enumerate(zip(single_queries,saved_run['release_faults'],strict=True)):
    replay_decision('single',122+2*i,expr,row['input'])
saved_run['decision_replays'].sort(key=lambda item:item['number'])

contracts.check_proofs(saved_run,declarations)
target.write_text(json.dumps(saved_run,indent=2)+'\n')
contracts.check_proofs(rules.decode_record(target.read_bytes()),declarations)
