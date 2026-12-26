"""Executable decisions and negative examples from the first fifteen reviews."""
import json
import shutil
from unittest import mock
import tempfile
import unittest
from pathlib import Path

from verification import ws000 as w, contracts
from tests.ws000_cases_a import CasesA
from tests.ws000_cases_b import CasesB
from tests.ws000_cases_c import CasesC
from tests.ws000_cases_d import CasesD
from tests.ws000_cases_e import CasesE

ROOT = Path(__file__).resolve().parent


class Rules(CasesA, CasesB, CasesC, CasesD, CasesE, unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in w.INPUTS:
            dst = self.root / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, dst)

    def edit(self, old, new, path='WS-000.md'):
        file = self.root / path
        text = file.read_text()
        self.assertIn(old, text)
        file.write_text(text.replace(old, new, 1))

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            w.audit_draft(self.root)

    def review_fixture(self, reviews):
        entries = json.loads((self.root / w.REGISTER).read_text())['entries']
        duties = {key: dict(count=1, action=row['sentence'], reason='test only', output=row['output'],
                            criteria=dict.fromkeys(row['criterion_digests'], 'approve')) for key, row in entries.items()}
        reviews = [{k:v for k,v in row.items() if k!="passed"} for row in reviews]
        appointments = [dict(editor='fixture', role=r['role'], accepted=True,
                             name=r['name'], date='2026-01-01') for r in reviews]
        reviews = [dict(r,duties=w.duty_digest(duties)) if r['role']=='technical' else dict(r,passages=w.language_digest([],{})) for r in reviews]
        return self.bind(dict(editor='fixture', appointments=appointments, reviews=reviews, duties=duties,
                              defects=[], uncertain=[], language_decisions={}))

    def store_review(self,folder,outcome):
        from verification import record
        raw=json.dumps(outcome['review_record']).encode()
        outcome['submission_hex']=raw.hex()
        record.save_review(folder,outcome,raw)

    def bind(self, record):
        # Synthetic approval in an isolated test only.
        record = dict(record,reviews=[r.copy() for r in record['reviews']])
        if record['reviews']:
            record['reviews'][0]['appointment']=w.appointment_ref(record['appointments'][0])
            record['reviews'][1].update(events=w.duty_digest(record['defects']),
                appointment=w.appointment_ref(record['appointments'][1]))
        return record

    def closed(self, name, evidence):
        return dict(id=name, events=[dict(status='open', date='2026-01-01', reviewer='fixture-technical'),
            dict(status='closed', date='2026-01-02', reviewer='fixture-technical',
                 evidence=evidence, correction='restore checks')])

    def passage(self):
        quote = 'Give each issue one document identifier, one title, one version number and one status.'
        key = 'REQ-WS-000-048/1'
        return key+'@0-'+str(len(quote)),dict(source=key,start=0,end=len(quote),quote=quote,
            digest=contracts.contract()['text'],type='instruction',words=w.words(quote),rule='5.1',decision='approve',reason='Command form.',inner=[])

    def test_document(self):
        """REQ-WS-000-048"""
        self.assertTrue(w.document(1, 1))
        self.assertFalse(w.document(1, 2))
        self.assertFalse(w.document(0, 0))
        self.assertTrue(w.document(2,2))
        self.assertTrue(w.document(2**256-1,2**256-1))
        self.assertTrue(w.document(2**256,2**256))
        self.assertFalse(w.document(2**256+1,2**256+1))
        self.assertEqual(w.digest_number('0'*64),1)
        self.assertEqual(w.digest_number('f'*64),2**256)
        for bad in ('','a'*63,'a'*65,'g'*64):
            with self.assertRaisesRegex(ValueError,'digest'):
                w.digest_number(bad)
        self.edit('**How to use this document**', 'The editor shall release every draft.')
        self.reject('uncontrolled obligation')

    def test_identifier(self):
        """REQ-WS-000-193"""
        self.assertTrue(w.identifier(1, 3, 3, False))
        self.assertFalse(w.identifier(2, 3, 3, False))
        self.assertFalse(w.identifier(1, 3, 4, False))
        self.assertFalse(w.identifier(1, 3, 3, True))
        self.edit('\n`REQ-WS-000-160`\n', '\n`REQ-WS-000-001`\n')
        self.reject('retired')

    def test_obligation(self):
        """REQ-WS-000-160"""
        self.assertTrue(w.obligation(1, 1, 0, 1))
        self.assertFalse(w.obligation(1, 1, 0, 2))
        for path in ['WS-000.md', 'models/sysml/drafting_requirements.sysml']:
            self.edit('give one obligation in one sentence', 'write a sentence and delete a test', path)
        self.reject('independent actions')

    def test_complete(self):
        """REQ-WS-000-128"""
        self.assertTrue(w.complete(1, 0, 0, False))
        self.assertFalse(w.complete(0, 0, 0, False))
        self.assertFalse(w.complete(1, 1, 1, False))
        self.assertFalse(w.complete(0, 1, 1, True))
        self.assertTrue(w.complete(0, 1, 1, False))
        for item in ('Input','Result'):
            with self.assertRaisesRegex(ValueError,'invalid coverage'):
                w.coverage([(item,)],[((item,),'','A reason.')])
        self.edit('| Error | Causes, order of priority, effects that the caller can observe and state after the operation |', '')
        self.reject('coverage')
        self.edit('| Limit |', '| Input |')
        self.reject('coverage')

    def test_writing(self):
        """REQ-WS-000-161"""
        self.assertTrue(w.writing(True, 1, 1))
        self.assertFalse(w.writing(True, 0, 1))
        self.assertFalse(w.writing(False, 0, 1))
        self.assertFalse(w.writing(True, 1, 0))
        self.assertTrue(w.writing(False, 2, 2))
        self.assertTrue(w.writing(True, 2, 1))
        self.assertTrue(w.writing(False, 1, 1))
        for instruction, limit in [(True, 20), (False, 25)]:
            self.assertTrue(w.writing(instruction, limit-1, 5))
            self.assertTrue(w.writing(instruction, limit, 6))
            self.assertFalse(w.writing(instruction, limit+1, 6))
            self.assertFalse(w.writing(instruction, limit, 7))
        for prefix in ['', '- ', '1. ']:
            w.prose(prefix + 'Record ' + 'one '*19 + '.')
            with self.assertRaisesRegex(ValueError, 'length'):
                w.prose(prefix + 'Record ' + 'one '*20 + '.')
        w.prose('This ' + 'word '*24 + '.')
        with self.assertRaisesRegex(ValueError, 'length'):
            w.prose('This ' + 'word '*25 + '.')
        w.prose('This is text. '*6)
        with self.assertRaisesRegex(ValueError, 'length'):
            w.prose('This is text. '*7)
        self.assertEqual(w.words('Use (one or two) input-files.'), 3)
        self.edit('| Instruction | 20 words |', '| Instruction | 200 words |')
        self.reject('instruction limit')

    def test_matching(self):
        """REQ-WS-000-162"""
        self.assertTrue(w.matching(1, 1, 0))
        for args in [(0, 1, 0), (1, 2, 0), (1, 1, 1)]:
            self.assertFalse(w.matching(*args))
        self.edit(w.STE, 'missing.pdf')
        self.reject('external reference')

    def test_evidence(self):
        """REQ-WS-000-194"""
        self.assertTrue(w.evidence(1, 4, 4, 4))
        self.assertFalse(w.evidence(1, 4, 10, 4))
        self.assertFalse(w.evidence(1, 4, 4, 10))
        path = 'verification/smt/ws000.py'
        self.edit('verify(4, rules.complete', 'verify(10, rules.complete', path)
        self.edit('verify(10, rules.release', 'verify(4, rules.release', path)
        self.reject('proof binding')

    def test_proof(self):
        """REQ-WS-000-195"""
        self.assertTrue(w.proof(-1, 1, 1))
        for i in range(3):
            for bad in (None, 0, 1 if i == 0 else -1):
                outcomes = [-1, 1, 1]
                outcomes[i] = bad
                self.assertFalse(w.proof(*outcomes))
        path = 'test_ws000.py'
        self.edit('def test_complete(self)', 'def test_wrong(self)', path)
        self.reject('test binding')

    def test_change(self):
        """REQ-WS-000-178"""
        self.assertTrue(w.change(1, 1, 0, 0))
        self.assertFalse(w.change(1, 2, 0, 0))
        self.assertFalse(w.change(1, 1, 1, 0))
        self.edit('The earlier verifier accepted an event without an earlier report.', 'None')
        self.reject('reason')

    def test_release(self):
        """REQ-WS-000-196"""
        self.assertTrue(w.release(1, 2, 1, 2, 1, 2, 0, True))
        for index in range(8):
            values = [1, 2, 1, 2, 1, 2, 0, True]
            values[index] = 3 if index != 7 else False
            self.assertFalse(w.release(*values))
        self.edit('An open defect prevents release.', 'An open defect permits release.')
        self.reject('defect rule')

    def proof_fixture(self,run):
        register = contracts.contract()
        tests = register['tests']
        results = dict(solver_version='4.13.4',proofs={}, regressions=len(tests['draft']), tests=tests['draft'], run=run)
        results['solutions']=register['replay_examples']
        results['replays']=contracts.expected_replays(register,results['solutions'])
        results['observations'] = register['observations']
        results['search_log'] = register['search_plan']
        results['comparisons'] = register['comparisons']
        results['auxiliary'] = register['auxiliary']
        results['transitions'] = []
        for i in range(32):
            flags = [('none','open','released','abandoned')[i//8],*[bool(i&n) for n in (4,2,1)]]
            results['transitions'].append(dict(flags=flags,state=w.version_state(*flags)))
        results['cases'],results['release_faults'] = [],[]
        for i in range(8):
            flags = [bool(i&bit) for bit in (4,2,1)]
            choice = w.priority(*flags)
            results['cases'].append(dict(flags=flags,result=choice,
                outcome=[choice if choice<4 else None,choice==4,['eligibility',choice],'source unchanged']))
            values = dict.fromkeys('abcdef','1')
            values.update(g='0',p='True')
            values['abcdefgp'[i]] = 'False' if i==7 else ('1' if i==6 else '0')
            if i==0: values.update(c='0',e='0')
            if i==1: values.update(d='0',f='0')
            results['release_faults'].append(dict(input=values,failed=contracts.FAULTS[i]))
        for key, entry in register['entries'].items():
            results['proofs'][key]=dict(register['decision_examples'][key],
                assertions=[dict(item,actual=item['expected']) for item in entry['cases']])
        results['decision_replays']=contracts.decision_receipts(results,register)
        return results

    def stage_fixture(self,run,results):
        from verification import record
        register=contracts.contract()
        tests=register['tests']
        record.proofs.write_text(json.dumps(results))
        data = {'issue':'0.16', 'compilations':{}, 'versions':dict.fromkeys(register['tools'],'fixture'), 'inputs':record.snapshot(), 'results':results, 'run':run, 'stages':[]}
        logdir = record.logs/run
        logdir.mkdir(parents=True)
        for source in data['inputs']:
            dest = logdir/'inputs'/source
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        Path('build/warspite').write_bytes(b'normal')
        for name in record.CHECKS + record.EXTRA:
            output = name
            if name == 'regression':
                output = '\n'.join('test_fixture ('+case+')' for case in tests['support'])
            if name in ('conformance','sanitised'):
                binary = 'build/warspite' if name == 'conformance' else 'build/sanitised/warspite'
                launch = dict(path=str(Path(binary).resolve()),
                              digest=record.digest(b'normal') if name == 'conformance' else 'instrumented')
                output = ''.join('test_fixture ('+case+')\n' for case in tests['all'])
                output += 'WS-EXEC ' + json.dumps(dict(tests=tests['all'], modules=register['modules'], launches=[dict(launch,**call) for call in register['launches']]))
            (logdir/(name+'.log')).write_text(output)
            data['stages'].append(dict(stage=name, run=run, status=0, command=record.commands()[name],
                input=record.signature(data['inputs']), output=record.digest(output.encode()),
                proofs=record.signature(results),
                binary='instrumented' if name in record.EXTRA else record.digest(b'normal')))
        (logdir/'WS-000.md').write_bytes(Path('WS-000.md').read_bytes())
        (logdir/'evidence.json').write_text(json.dumps(data))
        (logdir/'proofs.json').write_bytes(record.proofs.read_bytes())
        (logdir/'assertions.jsonl').write_bytes(record.assertion_log(results))
        (logdir/'observations.jsonl').write_bytes(record.observation_log(results))
        (logdir/'searches.jsonl').write_bytes(record.search_bytes(results['search_log']))
        for filename in record.REPORTS:
            (logdir/filename).write_text('fixture')
            (record.directory/filename).write_text('fixture')
        record.write_receipt(logdir,data)
        return data,logdir

    def check_saved_stages(self,data,logdir):
        from verification import record
        tests=contracts.contract()['tests']
        results=data['results']
        self.assertTrue(record.valid_run(data))
        for filename in ('assertions.jsonl','proofs.json','evidence.json','WS-000.md'):
            saved = (logdir/filename).read_bytes()
            (logdir/filename).write_bytes(b'')
            self.assertFalse(record.valid_run(data))
            (logdir/filename).write_bytes(saved)
        self.assertFalse(record.valid_run(dict(data, versions={})))
        for stage, change in [('sanitised', dict(launches=[dict(path='normal', digest='normal')])),
                              ('conformance', dict(tests=tests['all'][:1]))]:
            file = logdir/(stage+'.log')
            original = file.read_text()
            prefix,_,payload = original.partition('WS-EXEC ')
            new = prefix+'WS-EXEC ' + json.dumps(dict(json.loads(payload), **change))
            file.write_text(new)
            rows = [dict(row, output=record.digest(new.encode())) if row['stage']==stage else row
                    for row in data['stages']]
            self.assertFalse(record.valid_run(dict(data, stages=rows)))
            file.write_text(original)
        with mock.patch.object(record, 'instrumentation', return_value=record.digest(b'normal')):
            self.assertFalse(record.valid_run(data))
        bad_order = list(reversed(data['stages']))
        self.assertFalse(record.valid_run(dict(data, stages=bad_order)))
        for i in range(len(data['stages'])):
            missing = data['stages'][:i]+data['stages'][i+1:]
            self.assertFalse(record.valid_run(dict(data, stages=missing)))
            wrong = list(data['stages'])
            wrong[i] = dict(wrong[i], run='2'*32)
            self.assertFalse(record.valid_run(dict(data, stages=wrong)))
        for index, field, value in [(-1,'binary','regular'), (0,'status',1),
                                    (2,'output','old'), (6,'proofs','previous proof')]:
            bad = list(data['stages'])
            bad[index] = dict(bad[index], **{field:value})
            self.assertFalse(record.valid_run(dict(data, stages=bad)))
        self.assertFalse(record.valid_run(dict(data, results=dict(results, run='old'))))

    def check_publication(self,data,logdir):
        from verification import record
        record.report.write_text(json.dumps(data))
        decisions = Path('verification/decisions.json')
        logdir.rename(record.logs/'missing')
        self.assertFalse(record.evaluate())
        self.assertEqual(record.read_object(record.decision)['priority'],1)
        (record.logs/'missing').rename(logdir)
        decisions.write_text('{}')
        self.assertFalse(record.evaluate())
        keys = json.loads(record.decision.read_text())
        reviews = [dict(text=keys['text'], evidence=keys['evidence'], name='fixture-'+role,
                        date='2026-01-05', role=role, decision='approve')
                   for role in ('language','technical')]
        decisions.write_text(json.dumps(self.review_fixture(reviews)))
        self.assertTrue(record.evaluate())
        original = Path('WS-000.md').read_bytes()
        payload = decisions.read_text()
        field = '"REQ-WS-000-048/1": "approve"'
        for pair in [('reject','approve'),('approve','reject')]:
            decisions.write_text(payload.replace(field, ','.join(field.replace('approve',v) for v in pair)))
            self.assertFalse(record.evaluate())
            self.assertEqual(json.loads(record.decision.read_bytes())['priority'], 2)
        decisions.write_text(payload)
        with mock.patch.object(Path, 'replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                record.evaluate()
        self.assertFalse(record.decision.exists())
        self.assertEqual(Path('WS-000.md').read_bytes(), original)
        decisions.write_text('{')
        record.report.write_text('{}')
        self.assertFalse(record.evaluate())
        self.assertEqual(json.loads(record.decision.read_text())['priority'], 1)
        record.report.write_text(json.dumps(data))
        self.assertFalse(record.evaluate())
        self.assertEqual(json.loads(record.decision.read_text())['priority'], 2)
        decisions.write_text(json.dumps(self.review_fixture(reviews)))
        self.edit('priority', 'precedence')
        with mock.patch.object(record, 'read_object', side_effect=AssertionError('read after stale input')):
            self.assertFalse(record.evaluate())
        self.assertEqual(json.loads(record.decision.read_text())['priority'], 1)
        self.edit('precedence', 'priority')
        self.assertTrue(record.evaluate())
        return keys,reviews

    def check_priorities(self,data,keys,reviews):
        from verification import record
        original=Path('WS-000.md').read_bytes()
        decisions=Path('verification/decisions.json')
        fixture = self.review_fixture(reviews)
        for mask in range(8):
            bad_evidence,bad_review,defect = [bool(mask & bit) for bit in (4,2,1)]
            record.report.write_text('{}' if bad_evidence else json.dumps(data))
            current = dict(fixture, reviews=[] if bad_review else fixture['reviews'],
                           defects=[dict(id='D')] if defect else [self.closed('D',keys['evidence'])])
            decisions.write_text(json.dumps(self.bind(current)))
            expected = (4,3,2,2,1,1,1,1)[mask]
            self.assertEqual(record.evaluate(),expected == 4)
            actual = json.loads(record.decision.read_bytes())
            self.assertEqual((actual['priority'],actual['eligible']),(expected,expected == 4))
            self.assertEqual(Path('WS-000.md').read_bytes(), original)
            self.assertEqual(record.defect_history(),{'D':self.closed('D',keys['evidence'])['events']})
        record.report.write_text(json.dumps(data))

    def check_resubmission(self,keys,fixture):
        from verification import record
        original=Path('WS-000.md').read_bytes()
        decisions=Path('verification/decisions.json')
        for rows, expected in [([dict(id='D')],3), ([],3),
                               ([dict(id='D', correction='None', evidence='None', closed_by='fixture-technical')],3),
                               ([self.closed('D',keys['evidence'])],4)]:
            decisions.write_text(json.dumps(self.bind(dict(fixture, defects=rows))))
            self.assertEqual(record.evaluate(), expected == 4)
            self.assertEqual(json.loads(record.decision.read_text())['priority'], expected)
        closed = self.closed('D',keys['evidence'])
        reopened = dict(status='reopened',date='2026-01-03',reviewer='fixture-technical')
        final = dict(closed['events'][-1],date='2026-01-04',correction='second correction')
        for event_list, expected in [(closed['events']+[reopened],3), (closed['events'],3),
                                     (closed['events']+[reopened,final],4)]:
            decisions.write_text(json.dumps(self.bind(dict(fixture,defects=[dict(id='D',events=event_list)]))))
            self.assertEqual(record.evaluate(), expected == 4)
            self.assertEqual(json.loads(record.decision.read_bytes())['priority'], expected)
        changed = [dict(closed['events'][0],date='2025-12-31'),*event_list[1:]]
        for events, expected in [(changed,3),(event_list,4)]:
            decisions.write_text(json.dumps(self.bind(dict(fixture,defects=[dict(id='D',events=events)]))))
            self.assertEqual(record.evaluate(),expected==4)
            self.assertEqual(record.read_object(record.decision)['priority'],expected)
        accepted = record.defect_history()
        self.assertEqual(accepted['D'],closed['events']+[reopened,final])
        decisions.write_text(json.dumps(dict(fixture,defects=[dict(id='D',events=event_list+[dict(
            reopened,date='2026-01-05')])])))
        with mock.patch.object(record,'save_review',side_effect=OSError('history failure')):
            with self.assertRaises(OSError):
                record.evaluate()
        self.assertFalse(record.decision.exists())
        self.assertEqual(record.defect_history(),accepted)
        with mock.patch.object(record,'publish',side_effect=OSError('publication error')):
            with self.assertRaises(OSError):
                record.evaluate()
        self.assertFalse(record.decision.exists())
        self.assertEqual(record.defect_history()['D'][-1]['status'],'reopened')
        self.assertEqual(Path('WS-000.md').read_bytes(),original)
        record.report.write_text(record.report.read_text() + ' ')
        self.assertFalse(record.evaluate())

    def test_version(self):
        """REQ-WS-000-197"""
        self.assertTrue(w.version(0, 0, 0, 1, 0))
        self.assertTrue(w.version(0, 3, 0, 3, 1))
        self.assertTrue(w.version(0, 2, 0, 3, 2))
        self.assertTrue(w.version(0, 4, 0, 5, 2))
        self.assertTrue(w.version(1, 2, 1, 3, 3))
        self.assertFalse(w.version(0, 3, 1, 0, 2))
        self.assertFalse(w.version(0, 3, 0, 5, 2))
        self.assertFalse(w.version(0, 3, 0, 4, 5))
        self.assertTrue(w.version(1, 1, 2, 0, 4))
        self.assertFalse(w.version(1, 2, 1, 3, 4))
        self.assertFalse(w.version(1, 2, 2, 1, 4))
        self.assertFalse(w.version(1, 2, 1, 2, 3))
        self.edit('increase only the second number', 'increase only the first number')
        self.reject('criterion')

    def test_partition(self):
        """REQ-WS-000-198"""
        self.assertTrue(w.partition(1, 1))
        self.assertFalse(w.partition(0, 1))
        self.assertFalse(w.partition(2, 1))
        self.assertFalse(w.partition(1, 2))
        result = (None, True, 'write', 'original')
        self.assertTrue(w.unique_outcome([[result]]))
        for bad in ([], [[]], [[result], [result]], [[result, (*result[:3], 'changed')]],
                    [[result, (None, True, 'delete', 'original')]]):
            self.assertFalse(w.unique_outcome(bad))
        self.edit('| Input | Type, unit, range and initial state |','| Input | None |')
        self.reject('placeholder')

    def test_executed(self):
        """REQ-WS-000-152"""
        self.assertTrue(w.executed(2, 2, 0))
        self.assertFalse(w.executed(2, 0, 0))
        self.assertFalse(w.executed(2, 2, 1))
        for call in ('self.assertTrue(w.obligation(1, 1, 0, 1))',
                     'self.assertFalse(w.obligation(1, 1, 0, 2))'):
            self.edit(call, 'if False: '+call, w.TESTS)
        self.reject('direct assertion')

    def test_domain(self):
        """REQ-WS-000-199"""
        self.assertTrue(w.domain(8, 8, 0))
        self.assertFalse(w.domain(8, 7, 0))
        self.assertFalse(w.domain(8, 8, 1))
        self.edit('verify(10, rules.release, (a, b, c, d, e, f, g, p),',
                  'verify(10, rules.release, (a, b, c, d, e, f, g, z.BoolVal(True)),', w.PROOFS)
        self.edit('g != 0, z.Not(p)))', 'g != 0))', w.PROOFS)
        self.reject('domain')

    def test_appointed(self):
        """REQ-WS-000-200"""
        self.assertTrue(w.appointed(1, 2, 3, True))
        self.assertFalse(w.appointed(1, 2, 2, True))
        self.assertFalse(w.appointed(1, 2, 3, False))
        self.assertFalse(w.appointed(1, 1, 3, True))
        self.assertFalse(w.appointed(1, 2, 1, True))
        self.edit('A missing decision prevents release.', 'A missing decision permits release.')
        self.reject('decision rule')

    def test_stages(self):
        """REQ-WS-000-189"""
        self.assertTrue(w.stages(9, 9, 0))
        self.assertFalse(w.stages(9, 8, 0))
        self.assertFalse(w.stages(9, 9, 1))
        from verification import record
        self.assertFalse(hasattr(record, 'finish'))
        self.assertFalse(record.valid_run({'sanitised':True,'checks':['sanitised']}))

    def test_authority(self):
        """REQ-WS-000-190"""
        self.assertTrue(w.authority(True, True, True))
        self.assertFalse(w.authority(False, False, False))
        self.assertFalse(w.authority(True, True, False))

    def test_closure(self):
        """REQ-WS-000-201"""
        self.assertTrue(w.closure(0, 0, 0))
        self.assertFalse(w.closure(1, 0, 0))
        self.assertFalse(w.closure(0, 1, 0))
        self.assertFalse(w.closure(0, 0, 1))

    def test_duty(self):
        """REQ-WS-000-202"""
        self.assertTrue(w.duty(1, True, True, True))
        self.assertFalse(w.duty(2, True, True, True))
        self.assertFalse(w.duty(1, False, True, True))
        self.assertFalse(w.duty(1, True, False, True))
        self.assertFalse(w.duty(1, True, True, False))

    def test_language(self):
        """REQ-WS-000-157"""
        self.assertTrue(w.language(0, 0, 0))
        self.assertFalse(w.language(1, 0, 0))
        self.assertFalse(w.language(1, 1, 1))
        loc,row = self.passage()
        row.update(words=20,reason='manual fixture count')
        self.assertFalse(w.language_record(dict(uncertain=[loc],language_decisions={loc:row})))
        row['words'] = w.words(row['quote'])
        record = dict(uncertain=[loc], language_decisions={loc:row})
        self.assertTrue(w.language_record(record))
        row['words'] = 21
        self.assertFalse(w.language_record(record))

    def test_launch_plan(self):
        """REQ-WS-000-173"""
        self.assertTrue(w.launch_plan(1, 1, 0))
        self.assertFalse(w.launch_plan(0, 0, 0))
        self.assertFalse(w.launch_plan(2, 1, 0))
        self.assertFalse(w.launch_plan(1, 1, 1))

    def test_boundary_examples(self):
        """REQ-WS-000-194"""
        base,record = self.submission()
        for item in contracts.contract()['boundary_examples'].values():
            values = item['input']
            if 'digits' in values:
                try:
                    actual = w.digest_number('0'*values['digits'])==1
                except ValueError:
                    actual = False
            elif 'minor' in values:
                minor = values['minor']
                actual = w.version(1,minor,1,minor+1,2)
            else:
                reviews = (record['reviews']*2)[:values['count']]
                actual = w.eligible(base,reviews,[])
            self.assertIs(actual,item['expected'])

    def test_audit(self):
        """REQ-WS-000-203"""
        self.assertTrue(w.audit(0,0,0))
        self.assertTrue(w.audit(2,2,0))
        self.assertFalse(w.audit(2,1,0))
        self.assertFalse(w.audit(1,2,0))
        self.assertFalse(w.audit(1,1,1))
        self.assertFalse(w.audit(-1,-1,0))

    def history_fixture(self):
        from verification import record
        trial = self.root/'trial'
        trial.mkdir()
        patch = mock.patch.object(record,'logs',self.root)
        patch.start()
        self.addCleanup(patch.stop)
        base,review = self.submission()
        return record,trial,base,review

    def twice(self,base):
        row=self.closed('A',base['evidence'])
        opening,closing=row['events']
        row['events'].extend([dict(opening,status='reopened',date=closing['date']),
                              dict(closing,correction='second repair')])
        return row

    def altered_case(self,method,old,new):
        import inspect
        source=inspect.getsource(method)
        self.assertIn(old,source)
        contracts.review_case(method.__name__,source)
        with self.assertRaisesRegex(ValueError,'review case'):
            contracts.review_case(method.__name__,source.replace(old,new))

    def linked_inventory(self,hard):
        import os
        r,folder,base,f=self.history_fixture()
        for area,index in [('reviews','review-index.json'),('recovery','recovery-index.json')]:
            p=self.root/index
            other=self.root/(index+'.copy')
            other.write_text('{}')
            if hard:
                os.link(other,p)
            else:
                p.symlink_to(other)
            with self.assertRaisesRegex(ValueError,'audit entry'):
                list(r.indexed_reviews(area))
            self.assertEqual(r.assess(base,f)['priority'],3)
            p.unlink()

    def sanitiser_log(self):
        return (b'[PASS] Sanitiser test suites completeness verified (1/1 files)\n'
                b'[PASS] Fuzz targets completeness verified (1/1 files)\n'
                b'[PASS] Stateful differential fuzz policy verified (1 target(s), min_runs=5000)\n'
                b'[PASS] build warspite_fuzz (libFuzzer+ASan+UBSan)\n'
                b'[PASS] run warspite_fuzz (-runs=5000 -max_len=512 -seed=9 -timeout=5)\n'
                b'[PASS] build warspite_host (ASan+UBSan)\n[PASS] run warspite_host (ASan+UBSan)\n\n'
                b'build/warspite_fuzz -runs=5000 -max_len=512 -seed=9 -timeout=5\nINFO: Seed: 9\n'
                b'Done 5000 runs in 0 second(s)\nexit=0\n')

    def history_step(self,context,*rows):
        r,folder,base,f=context
        out=r.assess(base,self.bind(dict(f,defects=list(rows))))
        self.store_review(folder,out)
        with mock.patch.object(r,'decision',self.root/'published'):
            r.publish(json.dumps(out))
            self.assertEqual(r.read_object(r.decision),out)
        self.assertEqual(r.review_inventory(),r.inventory_files('reviews'))
        self.assertEqual(r.inventory_files('recovery'),{})
        return out

    def selection(self,choice,day):
        ctx=self.history_fixture()
        r,folder,base,f=ctx
        self.history_step(ctx,self.closed('A',base['evidence']))
        first,second=self.twice(base),self.twice(base)
        second['events'][2]['reviewer']='second'
        out=self.history_step(ctx,first,second)
        raw=json.dumps(out['review_record']).encode()
        proposal=self.twice(base)
        proposal['events'][2]['reviewer']=choice
        row=dict(id='A',position=2,selected=proposal['events'][2],editor=f['editor'],date=day,
                 reason='Fixture choice',copies=[r.digest(raw)])
        path=self.root/'reconciliation.json'
        path.write_text(json.dumps([row]))
        f['reviews'][1]['date']='2026-01-03'
        with mock.patch.object(r,'SETTLEMENTS',path):
            self.assertEqual(r.settlements(),[row])
            result=self.history_step(ctx,proposal)
            self.assertEqual(result['priority'],3)
            self.assertEqual(result['accepted']['A'],first['events'][:2])
            self.assertEqual(result['settled'],[])
            self.assertEqual(self.history_step(ctx,proposal)['priority'],3)
            return {item['events'][2]['reviewer'] for item in result['pending']}

