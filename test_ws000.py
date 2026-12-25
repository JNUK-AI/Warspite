"""Executable decisions and negative examples from the first fifteen reviews."""
import json
import shutil
from unittest import mock
import tempfile
import unittest
from pathlib import Path

from verification import ws000 as w, contracts

ROOT = Path(__file__).resolve().parent


class Rules(unittest.TestCase):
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
        self.edit('REQ-WS-000-160', 'REQ-WS-000-001')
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

    def test_permission(self):
        """REQ-WS-000-196"""
        baseline = {'text':'a'*64,'evidence':'b'*64,'passed':True}
        reviews = [dict(baseline, role=role, name=role, date='2026-01-01', decision='approve')
                   for role in ['language', 'technical']]
        self.assertTrue(w.eligible(baseline, reviews, []))
        for i in range(2):
            self.assertFalse(w.eligible(baseline, [reviews[i]], []))
        for field in ('text','evidence'):
            self.assertFalse(w.eligible(dict(baseline, **{field:'c'*64}), reviews, []))
        self.assertFalse(w.eligible(baseline, reviews, ['defect']))
        self.assertFalse(w.eligible(dict(baseline, passed=False), reviews, []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],name='language')], []))

    def test_instruction(self):
        """REQ-WS-000-161"""
        self.edit('Save the counterexample.',
                  'Record the name of the author and the number of the applicable issue in the first column of the change record.')
        self.reject('length')

    def test_history(self):
        """REQ-WS-000-178"""
        self.edit('Keep the document identifier', 'Remove the document identifier', w.PREVIOUS)
        self.reject('previous digest')

    def test_coverage_keys(self):
        """REQ-WS-000-128"""
        keys = [('read', 'empty', item) for item in ('Input', 'Error', 'Result')]
        rows = [(key, 'specified', '') for key in keys]
        w.coverage(keys, rows)
        for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                    rows[:-1] + [(keys[-1], '', 'exclusion')]):
            with self.assertRaises(ValueError):
                w.coverage(keys, bad)

    def test_reference_pair(self):
        """REQ-WS-000-162"""
        text = '## 1. Title\n\n`REQ-EX-999-001`\n\n**The editor shall sign.**\n'
        model = """requirement def <'REQ-EX-999-001'> Sign {
            doc /* The editor shall sign. */
            @NormativeRef {
              standard = "EX-999"; clause = "1"; volume = "1.2";
              normType = "shall"; uri = "example.md";
            }
        }"""
        w.references(text, model, 'EX-999', '1.2', 'example.md')
        for bad in ['', model + model, model.replace('sign.', 'sign!'), model.replace('1.2', '1.3')]:
            with self.assertRaises(ValueError):
                w.references(text, bad, 'EX-999', '1.2', 'example.md')

    def test_stale_decision(self):
        """REQ-WS-000-196"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        record = self.review_fixture(reviews)
        self.assertTrue(w.reviewed(baseline, record))
        key = next(iter(record['duties']))
        record['duties'][key]['count'] = 2
        self.assertFalse(w.reviewed(baseline, record))
        record['duties'][key]['count'] = 1
        for bad in [dict(record, reviews=[]), dict(record, defects=['open']),
                    dict(record, duties={}), dict(record, reviews=[reviews[0], dict(reviews[1], date='')])]:
            self.assertFalse(w.reviewed(baseline, bad))

    def test_uncontrolled_bold(self):
        """REQ-WS-000-160"""
        self.edit('**How to use this document**', '**The editor shall release every draft.**')
        self.reject('uncontrolled obligation')

    def test_wrong_test_owner(self):
        """REQ-WS-000-194"""
        self.edit('"""REQ-WS-000-128"""', '"""REQ-WS-000-196"""', 'test_ws000.py')
        self.reject('test binding')

    def test_review_inputs(self):
        """REQ-WS-000-196"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        for field in ('date','role','name','decision','text','evidence'):
            bad = reviews[1].copy()
            del bad[field]
            self.assertFalse(w.eligible(baseline, [reviews[0],bad], []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],decision='reject')], []))

    def test_review_files(self):
        """REQ-WS-000-196"""
        import contextlib
        import io
        import json
        from verification import record
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(
                record, 'instrumentation', return_value='instrumented'), mock.patch.object(
                record,'independent_pass',return_value=True), mock.patch.object(
                record,'editor_clear',return_value=True), mock.patch.object(record,'compilations',return_value={}), mock.patch.object(
                record, 'versions', return_value=dict.fromkeys(contracts.contract()['tools'],'fixture')):
            record.directory.mkdir(parents=True)
            shutil.copytree(ROOT/'tests','tests')
            for filename in ('SPEC.md', 'CMakeLists.txt', 'Doxyfile', 'vanguard.toml',
                             'verify.sh', 'test_foundations.py', 'test_warspite.py'):
                shutil.copyfile(ROOT / filename, filename)
            run = '1'*32
            results=self.proof_fixture(run)
            data,logdir=self.stage_fixture(run,results)
            self.check_saved_stages(data,logdir)
            keys,reviews=self.check_publication(data,logdir)
            self.check_priorities(data,keys,reviews)
            self.check_resubmission(keys,self.review_fixture(reviews))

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

    def test_owner_policy(self):
        """REQ-WS-000-193"""
        self.edit('Do not give a retired identifier', 'Give a retired identifier')
        self.reject('criterion')

    def test_sign(self):
        """REQ-WS-000-160"""
        for path in ('WS-000.md', w.MODEL):
            self.edit('give one obligation in one sentence for each requirement.', 'give one obligation in one sentence and sign the record.',path)
        self.reject('independent actions')

    def test_inspect(self):
        """REQ-WS-000-161"""
        sentence = 'Inspect the complete list of technical terms in the record for the first issue of the standard before the next review.'
        for prefix in ('','- ','| Text | ', 'If necessary, '):
            with self.assertRaisesRegex(ValueError, 'length'):
                w.prose(prefix+sentence)
        self.edit('Use active verbs.', sentence)
        self.reject('length')

    def test_conflicting_link(self):
        """REQ-WS-000-162"""
        self.edit('Put links after the requirement sentence.', 'Use [Issue 9](missing.pdf) for the language review.')
        self.reject('reference')

    def test_compatibility(self):
        """REQ-WS-000-178"""
        self.edit('| Compatibility | Incompatible |', '| Compatibility | Unknown |')
        self.reject('compatibility')

    def test_no_detached_finalisation(self):
        """REQ-WS-000-189"""
        import subprocess
        import sys
        shutil.copytree(ROOT/'verification', self.root/'verification', dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
        out = self.root/'build/verification'
        out.mkdir(parents=True)
        (out/'ws000-proofs.json').write_text('{"run":"old"}')
        for mode in ('start', 'finish'):
            proc = subprocess.run([sys.executable, '-B', '-m', 'verification.record', mode],
                                  cwd=self.root, text=True, capture_output=True, timeout=10)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('prohibited', proc.stderr)
            self.assertFalse((out/'ws000-evidence.json').exists())

    def test_appointments_and_closure(self):
        """REQ-WS-000-200"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        reviews = [dict(baseline, role=r, name='fixture-'+r, date='2026-01-02', decision='approve')
                   for r in ('language','technical')]
        record = self.review_fixture(reviews)
        self.assertTrue(w.reviewed(baseline, record))
        self.assertFalse(w.person('fixture-technical\u200b'))
        for bad in [dict(accepted=False),dict(editor='unknown'), dict(name='other'),dict(date='2026-01-03')]:
            changed = [dict(record['appointments'][0], **bad), record['appointments'][1]]
            self.assertFalse(w.reviewed(baseline, dict(record, appointments=changed)))
        defect = self.closed('example',baseline['evidence'])
        self.assertTrue(w.reviewed(baseline, self.bind(dict(record, defects=[defect]))))
        for field in defect:
            self.assertFalse(w.reviewed(baseline, dict(record, defects=[dict(defect, **{field:''})])))

    def test_release_priority(self):
        """REQ-WS-000-198"""
        for bitmask in range(8):
            bad = [bool(bitmask & n) for n in (4,2,1)]
            expected = (4,3,2,2,1,1,1,1)[bitmask]
            self.assertEqual(w.priority(*bad), expected)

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

    def test_f01_priority(self):
        """REQ-WS-000-190"""
        self.edit('The standard has priority over the implementation',
                  'The implementation has priority over the standard')
        self.reject('authority conflict')

    def test_f02_only(self):
        """REQ-WS-000-161"""
        command = 'Only use the complete list of technical terms in the record for the first issue of the standard before the review.'
        self.assertEqual(w.words(command), 21)
        self.edit('Correct the standard first.', 'Correct the standard first. '+command)
        self.reject('length')

    def test_f03_dictionary(self):
        """REQ-WS-000-161"""
        self.edit('Correct the standard first.', 'Correct the standard first. Obtain the record.')
        self.reject('dictionary')

    def test_f04_indirect_link(self):
        """REQ-WS-000-162"""
        self.edit('Correct the standard first.', 'Correct the standard first. Use [Issue 9][other].\n\n[other]: missing.pdf')
        self.reject('unsupported reference')

    def test_f05_effect(self):
        """REQ-WS-000-178"""
        self.edit('An incorrect selection prevents permission.', 'Pending.')
        self.reject('invalid effect')

    def test_f06_duplicate_input(self):
        """REQ-WS-000-152"""
        entry = contracts.contract()['entries']['REQ-WS-000-048']
        events = [dict(case, actual=case['expected']) for case in entry['cases']]
        contracts.check_assertions(entry, events)
        events[1] = dict(events[0], id=events[1]['id'])
        with self.assertRaisesRegex(ValueError, 'wrong assertion case'):
            contracts.check_assertions(entry, events)

    def test_f07_lost_example(self):
        """REQ-WS-000-195"""
        with self.assertRaisesRegex(ValueError, 'incomplete counterexample'):
            contracts.check_example({'current':'a'}, {})

    def test_f08_one_test(self):
        """REQ-WS-000-189"""
        required = contracts.contract()['tests']['all']
        with self.assertRaisesRegex(ValueError, 'membership'):
            contracts.membership(required, required[:1])

    def test_f09_wrong_binary(self):
        """REQ-WS-000-189"""
        with self.assertRaisesRegex(ValueError, 'compiler launch'):
            contracts.launches([dict(path='normal', digest='a')], dict(path='instrumented', digest='b'))

    def test_f10_restricted_domain(self):
        """REQ-WS-000-199"""
        with self.assertRaisesRegex(ValueError, 'additional solver restriction'):
            contracts.check_query('(= a b)', ['(= a b)', '(distinct a 2147483647)'])

    def test_f11_missing_versions(self):
        """REQ-WS-000-194"""
        with self.assertRaisesRegex(ValueError, 'missing tool version'):
            contracts.check_tools(contracts.contract()['tools'], {})

    def test_f12_removed_test(self):
        """REQ-WS-000-152"""
        names = contracts.contract()['tests']['draft']
        reduced = [name for name in names if not name.endswith('.test_appointments_and_closure')]
        with self.assertRaisesRegex(ValueError, 'membership'):
            contracts.membership(names, reduced)

    def test_r1_history(self):
        """REQ-WS-000-201"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        record = self.review_fixture([dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                                      for r in ('language','technical')])
        self.assertFalse(w.reviewed(baseline, record, {'D'}))
        record['defects'] = [dict(id='D', correction='None', evidence='None', closed_by='technical')]
        self.assertFalse(w.reviewed(baseline, record, {'D'}))

    def test_r2_pending_duty(self):
        """REQ-WS-000-202"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        record = self.review_fixture([dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                                      for r in ('language','technical')])
        for field in ('action', 'reason'):
            row = next(iter(record['duties'].values()))
            original = row[field]
            row[field] = 'Pending'
            self.assertFalse(w.reviewed(baseline, record))
            row[field] = original
        row['reason'] = 'new reason after approval'
        self.assertFalse(w.reviewed(baseline,record))

    def test_r3_pending_content(self):
        """REQ-WS-000-128"""
        key = ('release','1','Input')
        with self.assertRaisesRegex(ValueError, 'placeholder'):
            w.coverage([key], [(key,'Pending','')])

    def test_r4_criterion_bytes(self):
        """REQ-WS-000-162"""
        self.edit('| Text | Maximum |\n', '| Text | Maximum |\r\n')
        self.reject('criterion line ending')

    def test_version_state(self):
        """REQ-WS-000-197"""
        for value in ('0.01', '00.1', '-1.0', '1', '1.2.3', '1.٢'):
            with self.assertRaisesRegex(ValueError, 'syntax'):
                w.version_number(value)
        self.assertEqual(w.version_number('10.0'), (10, 0))
        self.assertEqual(w.version_state('open', False, False, True), 2)
        self.assertEqual(w.version_state('open', False, True, True), 4)
        self.assertEqual(w.version_state('none', True, False, False), 5)

    def test_section_move(self):
        """REQ-WS-000-193"""
        original = (self.root/'WS-000.md').read_text()
        register = json.loads((self.root/w.REGISTER).read_text())
        for filename, first, last in [('WS-000.md','## 17.', '## 18.'),
                                      (w.MODEL,'clause = "17";','clause = "18";'),
                                      (w.PROOFS,'verify(17,','verify(18,')]:
            path = self.root/filename
            text = path.read_text()
            path.write_text(text.replace(first, 'TEMP_MOVE').replace(last, first).replace('TEMP_MOVE',last))
        moved = (self.root/'WS-000.md').read_text()
        self.assertNotEqual(original, moved)
        register['text'] = w.hashlib.sha256(moved.encode()).hexdigest()
        register['draft_conflict']['corrected'] = register['text']
        for entry in register['entries'].values():
            if entry['section'] in (17,18):
                entry['section'] = 35-entry['section']
        (self.root/w.REGISTER).write_text(json.dumps(register))
        self.assertEqual(w.audit_draft(self.root), register['entries'].keys())

    def test_launch_plan(self):
        """REQ-WS-000-173"""
        self.assertTrue(w.launch_plan(1, 1, 0))
        self.assertFalse(w.launch_plan(0, 0, 0))
        self.assertFalse(w.launch_plan(2, 1, 0))
        self.assertFalse(w.launch_plan(1, 1, 1))

    def test_04_f01_contradictory_result(self):
        """REQ-WS-000-128"""
        self.edit('Write priority 4. Permit the editor to issue the record.',
                  'Write priority 1. Stop before review.', w.REGISTER)
        self.reject('operation result')

    def test_04_f02_old_reference(self):
        """REQ-WS-000-178"""
        self.edit('REQ-WS-000-185/2', 'REQ-WS-000-999/1', w.REGISTER)
        self.reject('historical criteria')

    def test_04_f03_query_substitution(self):
        """REQ-WS-000-195"""
        expected = next(iter(contracts.contract()['entries'].values()))['queries']
        with self.assertRaisesRegex(ValueError, 'retained queries'):
            contracts.query_record(expected, ['false']*3)

    def test_04_f04_caller_restriction(self):
        """REQ-WS-000-199"""
        expression = next(iter(contracts.contract()['entries'].values()))['queries'][0]
        with self.assertRaisesRegex(ValueError, 'restriction'):
            contracts.check_query(expression, [f'(and {expression} (distinct a 2147483647))'])

    def test_04_f05_missing_tables(self):
        """REQ-WS-000-195"""
        for table in ('cases','release_faults','transitions'):
            with self.assertRaisesRegex(ValueError, 'case table'):
                contracts.case_table(table, [])

    def test_04_f06_early_return(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError, 'missing regression observation'):
            contracts.observation(['ValueError'], [])

    def test_04_f07_short_launch_log(self):
        """REQ-WS-000-173"""
        binary = dict(path='normal', digest='a')
        plan = contracts.contract()['launches']
        with self.assertRaisesRegex(ValueError, 'compiler launch'):
            contracts.launches([dict(binary, **plan[0])], binary, plan)

    def test_04_f08_placeholder_versions(self):
        """REQ-WS-000-194"""
        required = contracts.contract()['tools']
        with self.assertRaisesRegex(ValueError, 'tool version'):
            contracts.check_tools(required, dict.fromkeys(required, 'Pending'))

    def test_04_f09_wrong_branch(self):
        """REQ-WS-000-197"""
        with mock.patch.object(w, 'version_state', return_value=3):
            self.reject('transition state')

    def test_04_r01_spaces(self):
        """REQ-WS-000-162"""
        path = self.root/'WS-000.md'
        original = path.read_text()
        for suffix in (' ', '  ', '\n'):
            path.write_text(original.replace('Use one term for one concept.', 'Use one term for one concept.'+suffix))
            register = contracts.contract()
            register['text'] = w.hashlib.sha256(path.read_bytes()).hexdigest()
            (self.root/w.REGISTER).write_text(json.dumps(register))
            self.reject('criterion')

    def test_04_r02_duplicate_keys(self):
        """REQ-WS-000-196"""
        for first, second in [('approve','reject'), ('reject','approve')]:
            value = '{"criteria":{"x":"%s","x":"%s"}}' % (first, second)
            with self.assertRaisesRegex(ValueError, 'duplicate field'):
                w.decode_record(value)

    def test_04_r03_closed_revision(self):
        """REQ-WS-000-197"""
        for status in ('released','abandoned'):
            self.assertEqual(w.version_state(status, True, True, False), 5)
        self.assertEqual(w.version_state('open', True, True, False), 1)

    def test_04_r04_date(self):
        """REQ-WS-000-200"""
        reviews = [dict(role=role, name=role, date='2026-01-02') for role in ('language','technical')]
        fixture = self.review_fixture(reviews)
        self.assertTrue(w.authorised(fixture))
        for date in ('20260101','2026-W01-4','2026-02-29'):
            fixture['appointments'][0]['date'] = date
            self.assertFalse(w.authorised(fixture))

    def test_04_r05_status(self):
        """REQ-WS-000-201"""
        event = self.closed('D','a'*64)
        self.assertTrue(w.closed_defect(event, 'fixture-technical','a'*64, []))
        self.assertFalse(w.closed_defect(dict(event,status='open'), 'fixture-technical','a'*64, []))
        old = list(event['events'])
        event['events'].append(dict(status='reopened',date='2026-01-03',reviewer='fixture-technical'))
        self.assertFalse(w.closed_defect(event,'fixture-technical','a'*64,old))
        self.assertFalse(w.closed_defect(dict(id='D',events=old),'fixture-technical','a'*64,event['events']))

    def test_04_r06_passage(self):
        """REQ-WS-000-157"""
        bad = dict(type='description', words=1, rule='999', decision='approve')
        self.assertFalse(w.language_record(dict(uncertain=['section 999'],language_decisions={'section 999':bad})))
        location, row = self.passage()
        for change in (dict(rule='999'),dict(quote='unrelated'),dict(end=9999999),dict(digest='a'*64)):
            self.assertFalse(w.language_record(dict(uncertain=[location],
                language_decisions={location:dict(row, **change)})))

    def test_05_f01_version_sample(self):
        """REQ-WS-000-128"""
        self.edit('Test 0.4 for 0.5.', 'Test 0.4 for 9.9.', w.REGISTER)
        self.reject('version example')

    def test_05_f02_boundary(self):
        """REQ-WS-000-194"""
        self.edit('"upper": 20,', '"upper": 200,', w.REGISTER)
        self.reject('boundary')

    def test_05_f03_retirement(self):
        """REQ-WS-000-193"""
        register = contracts.contract()
        retained = register['entries']['REQ-WS-000-048']
        original = retained['reason']
        retained['reason'] = 'No change to this decision.'
        (self.root/w.REGISTER).write_text(json.dumps(register))
        self.reject('retention')
        retained['reason'] = original
        row = register['entries']['REQ-WS-000-194']
        row['reason'] = 'No change to this decision.'
        (self.root/w.REGISTER).write_text(json.dumps(register))
        self.reject('retirement')
        row['reason'] = 'The example needs two results.'
        row['difference']['new'] = row['difference']['old']
        (self.root/w.REGISTER).write_text(json.dumps(register))
        self.reject('retirement')

    def test_05_f04_saved_example(self):
        """REQ-WS-000-195"""
        entry = contracts.contract()['entries']['REQ-WS-000-048']
        arguments = dict(recorded='a',current='b')
        contracts.witness(entry, arguments, dict(a='1',b='1'))
        for value in ('0', False, 1, 'True', '1.0'):
            with self.assertRaisesRegex(ValueError, 'witness'):
                contracts.witness(entry, arguments, dict(a=value,b=value))

    def test_05_f05_fault_labels(self):
        """REQ-WS-000-195"""
        for index in range(7):
            with self.assertRaisesRegex(ValueError, 'fault label'):
                contracts.fault_label(index, 'p')
        self.assertEqual(contracts.FAULTS[7], 'p')

    def test_05_f06_branch_domain(self):
        """REQ-WS-000-199"""
        plan = contracts.contract()['auxiliary'][0]
        restricted = dict(plan,expression=f"(and {plan['expression']} (distinct a 2147483647))")
        with self.assertRaisesRegex(ValueError, 'auxiliary'):
            contracts.check_auxiliary(plan, restricted)

    def test_05_f07_wrong_target(self):
        """REQ-WS-000-152"""
        target = 'verification.contracts.check_assertions'
        diagnostic = 'wrong assertion case'
        try:
            raise ValueError(diagnostic)
        except ValueError as error:
            with self.assertRaisesRegex(ValueError, 'missing regression observation'):
                contracts.observation([f'{target}:ValueError:{diagnostic}'],[contracts.rejection(error)])

    def test_05_f08_boolean_exit(self):
        """REQ-WS-000-173"""
        binary = dict(path='compiler',digest='a'*64)
        plan = [dict(test='example',position=1,status=0)]
        for change in (dict(status=False),dict(position=True)):
            with self.assertRaisesRegex(ValueError,'compiler launch'):
                contracts.launches([{**binary,**plan[0],**change}],binary,plan)

    def test_05_f09_sequence(self):
        """REQ-WS-000-173"""
        tests = contracts.contract()['tests']['all']
        with self.assertRaisesRegex(ValueError,'membership'):
            contracts.membership(tests,tests[::-1])

    def test_05_r01_range(self):
        """REQ-WS-000-196"""
        for n,expected in [(0,False),(1,True),(2**256,True),(2**256+1,False)]:
            contracts.compare_decision(self,w.release,[n]*6+[0,True],expected)
            contracts.compare_decision(self,w.document,[n,n],expected)

    def test_05_r02_flag_type(self):
        """REQ-WS-000-197"""
        for i in range(3):
            for bad in ('false',0,1,None):
                flags = [False]*3
                flags[i] = bad
                self.assertEqual(w.version_state('open',*flags),5)

    def submission(self):
        baseline = dict(text=contracts.contract()['text'],evidence='b'*64,passed=True)
        reviews = [dict(text=baseline['text'],evidence=baseline['evidence'],role=r,name='fixture-'+r,date='2026-01-02',decision='approve')
                   for r in ('language','technical')]
        return baseline, self.review_fixture(reviews)

    def test_05_r03_closure_authority(self):
        """REQ-WS-000-201"""
        base, review = self.submission()
        row = self.closed('D',base['evidence'])
        earlier = list(row['events'])
        row['events'] += [dict(status='reopened',date='2026-01-02',reviewer='fixture-language'),
                          dict(earlier[-1],reviewer='successor')]
        review['defects'] = [row]
        for field in ('reviews','appointments'):
            review[field][1]['name'] = 'successor'
        review = self.bind(review)
        self.assertTrue(w.reviewed(base,review,{'D':earlier}))
        row['events'][1] = dict(earlier[-1],reviewer='fixture-language')
        self.assertFalse(w.reviewed(base,self.bind(review)))

    def test_05_r04_chronology(self):
        """REQ-WS-000-200"""
        base, review = self.submission()
        row = self.closed('D',base['evidence'])
        review['defects'] = [row]
        row['events'][-1]['date'] = '2027-01-01'
        review = self.bind(review)
        self.assertFalse(w.reviewed(base,review))
        review['reviews'][1]['date'] = '2027-01-02'
        self.assertFalse(w.reviewed(base,review))
        review['reviews'][0]['date'] = '2027-01-02'
        self.assertTrue(w.reviewed(base,review))
        review['appointments'][1]['date'] = '2027-01-02'
        self.assertFalse(w.reviewed(base,review))

    def test_05_r05_restore(self):
        """REQ-WS-000-201"""
        from verification import record
        base, review = self.submission()
        row = self.closed('D',base['evidence'])
        changed = [dict(row['events'][0],date='2025-12-31'),row['events'][1]]
        with mock.patch.object(record,'logs',self.root):
            (self.root/'trial').mkdir()
            for events,priority in [(row['events'],4),(changed,3),(row['events'],4)]:
                review['defects'] = [dict(id='D',events=events)]
                outcome = record.assess(base,self.bind(review))
                self.assertEqual(outcome['priority'],priority)
                self.store_review(self.root/'trial',outcome)
                self.assertEqual(record.defect_history()['D'],row['events'])

    def test_05_r06_language_history(self):
        """REQ-WS-000-157"""
        from verification import record
        base, review = self.submission()
        loc, row = self.passage()
        with mock.patch.object(record,'logs',self.root):
            (self.root/'trial').mkdir()
            rejected = dict(review,uncertain=[loc],language_decisions={loc:dict(row,decision='reject')})
            first = record.assess(base,rejected)
            self.assertEqual(first['priority'],2)
            self.store_review(self.root/'trial',first)
            self.assertEqual(record.assess(base,review)['priority'],2)
            resolved = dict(review,uncertain=[loc],language_decisions={loc:row})
            self.assertEqual(record.assess(base,resolved)['priority'],2)
            review['reviews'][0]['passages'] = w.language_digest([loc],{loc:row})
            self.assertEqual(record.assess(base,resolved)['priority'],4)
            (self.root/'older').mkdir()
            earlier = w.hashlib.sha256(Path(w.PREVIOUS).read_bytes()).hexdigest()+':'+loc
            older=dict(first,passage_keys=[earlier],sources={earlier:'WS-000.md'})
            with mock.patch.object(record,'retained_reviews',return_value=[first,older]):
                row['reason'] = 'The source changed.'
                row['previous'] = [earlier]
                self.assertEqual(record.assess(base,resolved)['priority'],2)
                review['reviews'][0]['passages'] = w.language_digest([loc],{loc:row})
                self.assertEqual(record.assess(base,resolved)['priority'],4)

    def test_05_r07_conflict(self):
        """REQ-WS-000-190"""
        data = contracts.contract()
        data['conflicts'] = [dict(rules=['REQ-WS-000-999'],editor='fixture',resolution='go')]
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('conflict')

    def test_05_r08_archive(self):
        """REQ-WS-000-189"""
        from verification import record
        data = dict(inputs={'WS-000.md':record.digest(b'draft')},results=dict(tests=['test_ws000.Rules.test_document'],
            run='trial',proofs={'id':dict(test='test_document',assertions=[dict(id='document-1',actual=True)])}))
        for name,content in [('WS-000.md',b'draft'),('evidence.json',json.dumps(data).encode()),
                             ('proofs.json',json.dumps(data['results']).encode()),
                             ('assertions.jsonl',record.assertion_log(data['results']))]:
            (self.root/name).write_bytes(content)
        record.write_receipt(self.root,data)
        self.addCleanup(record.receipt_path(self.root).unlink,missing_ok=True)
        for name in ('assertions.jsonl','proofs.json','evidence.json','WS-000.md'):
            path = self.root/name
            original = path.read_bytes()
            self.assertTrue(record.archive_outputs(self.root,data))
            path.write_bytes(b'')
            self.assertFalse(record.archive_outputs(self.root,data))
            path.write_bytes(original)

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

    def test_encoding_examples(self):
        """REQ-WS-000-202"""
        for vector in contracts.contract()['encoding']:
            raw = bytes.fromhex(vector['bytes'])
            self.assertEqual(w.decode_record(raw),vector['record'])
            self.assertEqual(w.hashlib.sha256(raw).hexdigest(),vector['digest'])
            self.assertEqual(w.duty_digest(vector['record']),vector['digest'])
        for invalid in (False,1.5,None,{'x':'\ud800'},{1:'value'}):
            with self.assertRaises(ValueError):
                w.duty_digest(invalid)

    def test_audit(self):
        """REQ-WS-000-203"""
        self.assertTrue(w.audit(0,0,0))
        self.assertTrue(w.audit(2,2,0))
        self.assertFalse(w.audit(2,1,0))
        self.assertFalse(w.audit(1,2,0))
        self.assertFalse(w.audit(1,1,1))
        self.assertFalse(w.audit(-1,-1,0))

    def test_06_f01_release_example(self):
        """REQ-WS-000-128"""
        self.edit('Test complete evidence, approvals and closure. Expect priority 4.',
                  'Test missing evidence. Expect priority 4.',w.REGISTER)
        self.reject('release operation result')

    def test_06_f02_boundary_target(self):
        """REQ-WS-000-194"""
        data = contracts.contract()
        data['limits']['instruction_words']['test'] = 'test_missing'
        with self.assertRaisesRegex(ValueError,'boundary target'):
            w.validate_limits(data)

    def test_06_f03_space_only(self):
        """REQ-WS-000-193"""
        data = contracts.contract()
        example = data['entries']['REQ-WS-000-194']['difference']
        example['old'] = example['new']+' '
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('retirement')

    def test_06_f04_proof_location(self):
        """REQ-WS-000-195"""
        entry = contracts.contract()['entries']['REQ-WS-000-048']
        with self.assertRaisesRegex(ValueError,'proof section'):
            contracts.proof_section(entry,dict(section=999))

    def test_06_f05_extra_input(self):
        """REQ-WS-000-195"""
        case = dict.fromkeys('abcdefg','0')
        case.update(p='True',extra='0')
        with self.assertRaisesRegex(ValueError,'fault parameters'):
            contracts.fault_parameters(case)

    def test_06_f06_solver_limit(self):
        """REQ-WS-000-199"""
        with self.assertRaisesRegex(ValueError,'solver limit'):
            contracts.solver_call(20000,(),2000)

    def test_06_f07_call_result(self):
        """REQ-WS-000-152"""
        required = contracts.contract()['comparisons']['test_05_r01_range']
        with self.assertRaisesRegex(ValueError,'decision comparison'):
            contracts.comparisons(required,[e for e in required if e['target']!='release'])

    def test_06_f08_flag_record(self):
        """REQ-WS-000-197"""
        rows = []
        for n in range(32):
            flags = [('none','open','released','abandoned')[n//8],*[bool(n&b) for b in (4,2,1)]]
            rows.append(dict(state=w.version_state(*flags),flags=[flags[0],*map(int,flags[1:])]))
        with self.assertRaisesRegex(ValueError,'transition table'):
            contracts.case_table('transitions',rows)

    def test_06_f09_final_call(self):
        """REQ-WS-000-199"""
        contracts.solver_call(2000,(),2000)
        with self.assertRaisesRegex(ValueError,'solver assumption'):
            contracts.solver_call(2000,('a != 2147483647',),2000)

    def history_fixture(self):
        from verification import record
        trial = self.root/'trial'
        trial.mkdir()
        patch = mock.patch.object(record,'logs',self.root)
        patch.start()
        self.addCleanup(patch.stop)
        base,review = self.submission()
        return record,trial,base,review

    def test_06_r01_unresolved(self):
        """REQ-WS-000-157"""
        r,folder,base,review = self.history_fixture()
        loc,row = self.passage()
        refused = r.assess(base,dict(review,uncertain=[loc]))
        self.assertEqual(refused['priority'],2)
        self.store_review(folder,refused)
        self.assertEqual(r.assess(base,review)['priority'],2)
        review.update(uncertain=[loc],language_decisions={loc:row})
        review['reviews'][0]['passages'] = w.language_digest([loc],{loc:row})
        self.assertEqual(r.assess(base,review)['priority'],4)

    def test_06_r02_unrelated(self):
        """REQ-WS-000-157"""
        r,folder,base,review = self.history_fixture()
        loc,row = self.passage()
        first = r.assess(base,dict(review,uncertain=[loc],language_decisions={loc:dict(row,decision='reject')}))
        self.store_review(folder,first)
        name = 'verification/WS-000.md'
        raw = Path(name).read_bytes()
        quote = raw.splitlines()[0]
        new = f'{name}@0-{len(quote)}'
        moved = dict(source=name,digest=r.digest(raw),start=0,end=len(quote),type='description',
                     words=w.words(quote.decode()),rule='6.3',decision='approve',quote=quote.decode(),
                     reason='moved',inner=[],previous=[row['digest']+':'+loc])
        review.update(uncertain=[new],language_decisions={new:moved})
        review['reviews'][0]['passages'] = w.language_digest([new],{new:moved})
        self.assertTrue(w.language_record(review))
        self.assertEqual(r.assess(base,review)['priority'],2)

    def test_06_r03_known_closure(self):
        """REQ-WS-000-200"""
        r,folder,base,review = self.history_fixture()
        row = self.closed('D',base['evidence'])
        row['events'][1]['date'] = '2026-01-04'
        review = self.bind(dict(review,defects=[row]))
        review['reviews'][0]['date'] = '2026-01-05'
        review['reviews'][1]['date'] = '2026-01-05'
        first = r.assess(base,review)
        self.assertEqual(first['priority'],4)
        self.store_review(folder,first)
        review['reviews'][1]['date'] = '2026-01-02'
        self.assertEqual(r.assess(base,review)['priority'],2)
        review['reviews'][1]['date']='2026-01-04'
        self.assertEqual(r.assess(base,review)['priority'],4)

    def test_06_r04_reused_approval(self):
        """REQ-WS-000-201"""
        r,folder,base,review = self.history_fixture()
        row = self.closed('D',base['evidence'])
        review = self.bind(dict(review,defects=[row]))
        self.store_review(folder,r.assess(base,review))
        row['events'].append(dict(status='reopened',reviewer='fixture-language',date='2026-01-02'))
        self.store_review(folder,r.assess(base,review))
        row['events'].append(dict(row['events'][1],correction='another correction'))
        refused = r.assess(base,review)
        self.assertEqual(refused['priority'],3)
        self.store_review(folder,refused)
        self.assertEqual(len(r.defect_history()['D']),3)
        self.assertEqual(r.assess(base,self.bind(review))['priority'],4)

    def test_06_r05_byte_receipt(self):
        """REQ-WS-000-189"""
        from verification import record as r
        folder = self.root/'archive'
        folder.mkdir()
        for name in ('proofs.json','evidence.json'):
            (folder/name).write_bytes(b'{}')
        r.write_receipt(folder,dict(inputs={},stages=[]))
        for name in ('proofs.json','evidence.json'):
            path = folder/name
            self.assertTrue(r.receipt_matches(folder))
            path.write_bytes(b'{} ')
            self.assertFalse(r.receipt_matches(folder))
            path.write_bytes(b'{}')

    def test_06_r06_lost_file(self):
        """REQ-WS-000-203"""
        r,folder,base,review = self.history_fixture()
        row = self.closed('D',base['evidence'])
        row['events'].pop()
        self.store_review(folder,r.assess(base,dict(review,defects=[row])))
        self.assertEqual(r.assess(base,review)['priority'],3)
        path, = (folder/'reviews').glob('*.json')
        backup = path.rename(path.with_suffix('.missing'))
        self.assertEqual(r.assess(base,review)['priority'],3)
        backup.rename(path)
        self.assertEqual(r.defect_history()['D'],row['events'])

    def test_06_r07_priority(self):
        """REQ-WS-000-196"""
        r,folder,base,review = self.history_fixture()
        self.store_review(folder,r.assess(base,review))
        path, = (folder/'reviews').glob('*.json')
        path.write_text('{}')
        self.assertEqual(r.assess(base,{})['priority'],2)
        self.assertEqual(r.assess(base,review)['priority'],3)

    def test_06_r08_components(self):
        """REQ-WS-000-197"""
        for i in range(5):
            values = [1,0,1,1,2]
            values[i] = bool(values[i])
            contracts.compare_decision(self,w.version,values,False)
        contracts.compare_decision(self,w.version,[1,0,1,1,2],True)

    def test_06_r09_heading(self):
        """REQ-WS-000-162"""
        block = '\nID\n\nSentence.\n\nKeep this.\n\n**Informative examples** in a sentence.\n\nDo this.\n\n'
        self.assertEqual(w.blocks(block),['Keep this.','**Informative examples** in a sentence.','Do this.'])
        with self.assertRaisesRegex(ValueError,'heading'):
            w.blocks(block+'**Unknown heading**\n\n')

    def test_06_r10_correspondence(self):
        """REQ-WS-000-178"""
        old = {'a':'A','b':'B'}
        moved = {'first':'new','x':'B','y':'A'}
        self.assertEqual(w.block_changes(old,moved)['correspondence'],{'first':[],'x':['b'],'y':['a']})
        links = {'x':['a'],'y':['a'],'z':['b']}
        split = w.block_changes(old,{'x':'half','y':'rest','z':'B'},links)
        self.assertEqual(split['reverse']['a'],['x','y'])
        with self.assertRaisesRegex(ValueError,'correspondence'):
            w.block_changes(old,moved,{'first':[],'x':['a'],'y':['b']})

    def test_06_text_access(self):
        """REQ-WS-000-162"""
        text = (self.root/'WS-000.md').read_text()
        headings = [line for line in text.splitlines() if line.startswith('#')]
        self.assertEqual(len(headings),23)
        self.assertEqual(len(set(headings)),23)
        self.assertTrue(all(line.startswith('## ') for line in headings[1:]))
        for label in w.decode_record((self.root/w.REGISTER).read_bytes())['references']:
            self.assertNotIn(label[0].lower(),('', 'here','click here'))
        self.assertFalse(any(c in text for c in ('\x1b','\u202e','\u202d')))

        data=contracts.contract()
        updated=text.replace('[previous report]','[earlier verification report]')
        with self.assertRaisesRegex(ValueError,'incorrect reference'):
            w.criteria(updated,data,w.extract(updated,'WS-000'))
        data['references'][-1][0]='earlier verification report'
        data['text']=w.hashlib.sha256(updated.encode()).hexdigest()
        self.assertIsNone(w.criteria(updated,data,w.extract(updated,'WS-000')))
        data['draft_conflict']['corrected']=data['text']
        (self.root/'WS-000.md').write_text(updated)
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.assertEqual(w.audit_draft(self.root),data['entries'].keys())

    def test_06_diagnostic(self):
        """REQ-WS-000-196"""
        for name in ('approval','reviewer','date'):
            with self.assertRaisesRegex(ValueError,'duplicate field '+name):
                w.decode_record('{"'+name+'":1,"'+name+'":2}')

    def test_06_record_fuzz(self):
        """REQ-WS-000-196"""
        import random
        source = random.Random(7)
        for _ in range(400):
            field = json.dumps(''.join(chr(source.randrange(128)) for _ in range(10)))
            with self.assertRaisesRegex(ValueError,'duplicate field'):
                w.decode_record('[{'+field+':0,'+field+':1}]')

    def test_07_f01_output(self):
        """REQ-WS-000-160"""
        data = contracts.contract()
        data['entries']['REQ-WS-000-048']['output'] = ''
        with self.assertRaisesRegex(ValueError,'first output'):
            w.validate_outputs(data)
        data['entries']['REQ-WS-000-048']['output'] = 'Another output'
        with self.assertRaisesRegex(ValueError,'duty example'):
            w.validate_outputs(data)

    def test_07_f02_input(self):
        """REQ-WS-000-128"""
        data = contracts.contract()
        data['operations']['release']['1']['Input'] = 'Complete evidence, approvals and closure'
        with self.assertRaisesRegex(ValueError,'release operation'):
            w.validate_release_samples(data)

    def test_07_f03_collision(self):
        """REQ-WS-000-194"""
        for name in ('document-1','obligation-1'):
            data = contracts.contract()
            data['entries']['REQ-WS-000-193']['cases'][0]['id'] = name
            with self.assertRaisesRegex(ValueError,'duplicate case'):
                w.validate_limits(data)

    def test_07_f04_exclusion(self):
        """REQ-WS-000-194"""
        data = contracts.contract()
        for value in ('', 'Pending'):
            data['limits']['solver_time']['exclusion'] = value
            with self.assertRaisesRegex(ValueError,'boundary exclusion'):
                w.validate_limits(data)

    def test_07_f05_result_type(self):
        """REQ-WS-000-195"""
        for value in (True,1.0):
            with self.assertRaisesRegex(ValueError,'proof result type'):
                contracts.result_codes([-1,value,value])

    def test_07_f06_duplicate_search(self):
        """REQ-WS-000-199"""
        plan = contracts.contract()['search_plan']
        with self.assertRaisesRegex(ValueError,'search sequence'):
            contracts.search_request(plan,1,{k:v for k,v in plan[0].items() if k!='outcome'})
        with self.assertRaisesRegex(ValueError,'search sequence'):
            contracts.search_request(plan,len(plan),plan[0])

    def test_07_f07_discarded_result(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'decision call'):
            contracts.comparison_source('w.release(*args)\nself.assertIs(expected,expected)')
        with self.assertRaisesRegex(AssertionError,'is not'):
            contracts.compare_decision(self,w.document,[0,0],True)

    def test_07_f08_absent_component_calls(self):
        """REQ-WS-000-152"""
        required = contracts.contract()['comparisons']['test_06_r08_components']
        self.assertEqual(len(required),6)
        with self.assertRaisesRegex(ValueError,'decision comparison'):
            contracts.comparisons(required,required[-1:])
        with self.assertRaisesRegex(ValueError,'decision call'):
            contracts.comparison_source('self.assertFalse(False)')

    def test_07_f09_observation_file(self):
        """REQ-WS-000-152"""
        from verification import record as r
        result = dict(tests=['suite.case'],observations={'suite.case':['assertIs']},
                      comparisons={'case':[dict(actual=True,expected=True)]})
        path = self.root/'observations.jsonl'
        path.write_bytes(r.observation_log(result))
        self.assertTrue(r.observations_match(self.root,result))
        path.write_text('{"test":"suite.case","methods":[],"comparisons":[]}\n')
        self.assertFalse(r.observations_match(self.root,result))

    def live_fixture(self):
        from verification import record as r
        live = self.root/'current'
        archive = self.root/'archive'
        live.mkdir()
        archive.mkdir()
        for name in (*r.REPORTS,'proofs.json','evidence.json'):
            (archive/name).write_bytes(b'{}')
            (live/('ws000-'+name if name in ('proofs.json','evidence.json') else name)).write_bytes(b'{}')
        return r,live,archive

    def test_07_r01_live_bytes(self):
        """REQ-WS-000-048"""
        r,live,archive = self.live_fixture()
        for name in ('proofs','evidence'):
            file = live/('ws000-'+name+'.json')
            self.assertTrue(r.live_outputs(live,archive))
            file.write_bytes(b'{} ')
            self.assertFalse(r.live_outputs(live,archive))
            file.write_bytes(b'{}')

    def test_07_r02_reports(self):
        """REQ-WS-000-189"""
        r,live,archive = self.live_fixture()
        for name in r.REPORTS:
            file = live/name
            file.unlink()
            self.assertFalse(r.live_outputs(live,archive))
            file.write_bytes(b'{}')
            self.assertTrue(r.live_outputs(live,archive))

    def quarantine(self,submission):
        r,folder,base,review = self.history_fixture()
        self.store_review(folder,r.assess(base,review))
        path = self.root/'review-index.json'
        backup = path.read_bytes()
        path.write_text('{}')
        refused = r.assess(base,dict(review,**submission))
        self.assertTrue(refused['damaged'])
        self.store_review(folder,refused)
        path.write_bytes(backup)
        return r,folder,base,review

    def test_07_r03_recovery_passage(self):
        """REQ-WS-000-157"""
        loc,row = self.passage()
        r,folder,base,review = self.quarantine(dict(uncertain=[loc]))
        self.assertEqual(r.assess(base,review)['priority'],2)
        review.update(uncertain=[loc],language_decisions={loc:row})
        review['reviews'][0]['passages'] = w.language_digest([loc],{loc:row})
        self.assertEqual(r.assess(base,review)['priority'],4)
        next((folder/'recovery').glob('*.json')).unlink()
        self.assertEqual(r.assess(base,review)['priority'],3)

    def test_07_r04_recovery_opening(self):
        """REQ-WS-000-201"""
        defect = self.closed('D','b'*64)
        opening = dict(id='D',events=defect['events'][:1])
        r,folder,base,review = self.quarantine(dict(defects=[opening]))
        self.assertEqual(r.assess(base,review)['priority'],3)
        self.assertEqual(r.defect_history()['D'],opening['events'])
        current = self.bind(dict(review,defects=[defect]))
        self.assertEqual(r.assess(base,current)['priority'],4)

    def test_07_r05_digest_priority(self):
        """REQ-WS-000-196"""
        r,folder,base,review = self.history_fixture()
        review['reviews'][1].pop('events')
        self.assertEqual(r.assess(base,review)['priority'],2)
        review['reviews'][1]['events']='c'*64
        self.assertEqual(r.assess(base,review)['priority'],3)

    def test_07_r06_fields(self):
        """REQ-WS-000-202"""
        r,folder,base,review = self.history_fixture()
        for value in (1,False):
            review['reviews'][1]['unlisted'] = value
            self.assertEqual(r.assess(base,review)['priority'],2)

    def test_07_r07_identity(self):
        """REQ-WS-000-200"""
        r,folder,base,review = self.history_fixture()
        for name in ('unknown','Pending','   '):
            review['reviews'][0]['name'] = review['appointments'][0]['name'] = name
            self.assertEqual(r.assess(base,review)['priority'],2)

    def test_07_r08_both_dates(self):
        """REQ-WS-000-200"""
        r,folder,base,review = self.history_fixture()
        current = self.bind(dict(review,defects=[self.closed('D',base['evidence'])]))
        for i in (0,1):
            current['reviews'][i]['date']='2026-01-01'
            self.assertEqual(r.assess(base,current)['priority'],3)
            current['reviews'][i]['date']='2026-01-02'
            self.assertEqual(r.assess(base,current)['priority'],4)

    def test_07_r09_references(self):
        """REQ-WS-000-048"""
        self.assertIs(w.document(True,1),False)
        self.assertIs(w.release(*([True]*6),False,1),False)
        for i in range(8):
            values = [1]*6+[0,True]
            values[i] = bool(values[i]) if i<7 else 1
            self.assertIs(w.release(*values),False)

    def test_07_r10_inner_sentence(self):
        """REQ-WS-000-161"""
        w.prose('Use (Compare '+'the '*18+'values).')
        for count in (19,26):
            with self.assertRaisesRegex(ValueError,'text length'):
                w.prose('Use (Compare '+'the '*count+'values).')

    def test_07_r11_calculation(self):
        """REQ-WS-000-157"""
        r,folder,base,review = self.history_fixture()
        loc,row = self.passage()
        row.update(words=1,reason='fixture')
        review.update(uncertain=[loc],language_decisions={loc:row})
        review['reviews'][0]['passages']=w.language_digest([loc],{loc:row})
        self.assertEqual(r.assess(base,review)['priority'],2)
        row.update(counted=[row['quote']],count_rule='8.5')
        self.assertFalse(w.language_record(review))

    def test_07_r12_interruption(self):
        """REQ-WS-000-203"""
        r,folder,base,review = self.history_fixture()
        self.store_review(folder,r.assess(base,review))
        opening = dict(id='D',events=self.closed('D',base['evidence'])['events'][:1])
        outcome = r.assess(base,dict(review,defects=[opening]))
        original = r.atomic_copy
        def interrupt(path,raw):
            if path.name=='review-index.json':
                raise OSError('interrupted index')
            original(path,raw)
        with mock.patch.object(r,'atomic_copy',interrupt), self.assertRaises(OSError):
            self.store_review(folder,outcome)
        self.assertEqual(r.assess(base,review)['priority'],3)
        r.repair_copy(folder,outcome)
        r.repair_copy(folder,outcome)
        self.assertEqual(r.defect_history()['D'],opening['events'])
        self.assertEqual(r.assess(base,review)['priority'],3)

    def test_07_modal_conversion(self):
        """REQ-WS-000-162"""
        text = (self.root/'WS-000.md').read_text()
        model = (self.root/w.MODEL).read_text()
        def compare(source,entry):
            return w.references(source,entry,'WS-000','0.16','WS-000.md')
        negative = text.replace('editor shall give','editor shall not give',1)
        paired = model.replace('editor shall give','editor shall not give',1)
        self.assertEqual(len(compare(negative,paired)),22)
        for bad in (model,paired.replace('editor shall','author shall',1),
                    paired.replace('shall not','must not',1),
                    paired.replace('clause = "1";','clause = "1"; clause = "1";',1)):
            with self.assertRaises(ValueError):
                compare(negative,bad)

    def test_07_moves(self):
        """REQ-WS-000-178"""
        old = {'a':'first','b':'last'}
        self.assertTrue(w.link_reason_needed(old,{'x':['b'],'y':['a']}))
        self.assertFalse(w.link_reason_needed(old,{'x':[],'y':['a'],'z':['b']}))
        self.assertTrue(w.link_reason_needed(old,{'x':['a','b']}))

    def test_07_helper_scope(self):
        """REQ-WS-000-173"""
        from verification.standard import check_helper
        for argv,test in [(['node','--input-type=module'],'test_ws000.Rules.test_document'),
                          (['node','other.js'],'test_warspite.Tests.test_module')]:
            with self.assertRaisesRegex(ValueError,'unexpected node'):
                check_helper('node',argv,test)

    def test_07_recovery_reopened(self):
        """REQ-WS-000-203"""
        r,folder,base,review = self.history_fixture()
        defect = self.closed('D',base['evidence'])
        submitted = self.bind(dict(review,defects=[defect]))
        self.store_review(folder,r.assess(base,submitted))
        defect['events'].append(dict(status='reopened',date='2026-01-02',reviewer='fixture'))
        defect['events'].append(dict(defect['events'][1],correction='new correction'))
        index = self.root/'review-index.json'
        original = index.read_bytes()
        index.write_text('{}')
        self.store_review(folder,r.assess(base,self.bind(submitted)))
        index.write_bytes(original)
        self.assertEqual(len(r.defect_history()['D']),3)
        self.assertEqual(r.assess(base,review)['priority'],3)
        self.assertEqual(r.assess(base,self.bind(submitted))['priority'],4)

    def test_07_conflict_revisions(self):
        """REQ-WS-000-190"""
        corrected = (self.root/'WS-000.md').read_bytes()
        source = corrected.replace(b'Use the word',b'Do not use the word',1)
        decision = dict(editor='fixture',resolution='corrected',correction=next(line for line in corrected.decode().splitlines() if line.startswith('Name the person or component')),
                        source=w.hashlib.sha256(source).hexdigest(),corrected=w.hashlib.sha256(corrected).hexdigest(),
                        previous_criteria=['REQ-WS-000-160/1','REQ-WS-000-160/4'],criteria=['REQ-WS-000-160/1','REQ-WS-000-160/4'])
        w.draft_resolution(source,corrected,decision)
        for bad in (dict(source='a'*64),dict(criteria=['REQ-WS-000-160/99']),dict(previous_criteria=decision['criteria'][:1])):
            with self.assertRaisesRegex(ValueError,'conflict revision'):
                w.draft_resolution(source,corrected,dict(decision,**bad))

    def version_fault(self,field,value):
        data=contracts.contract()
        data['operations']['version']['0'][field]=value
        with self.assertRaisesRegex(ValueError,'version operation'):
            w.validate_operations(data['operations'],data['examples'])

    def test_08_f01_base(self):
        """REQ-WS-000-128"""
        self.version_fault('Input','Released assignment, base 9.9.')

    def test_08_f02_effect(self):
        """REQ-WS-000-128"""
        self.version_fault('Error','Reject syntax before state and state before arithmetic. Erase history.')

    def test_08_f03_correction(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        data['draft_conflict']['correction']=''
        with self.assertRaisesRegex(ValueError,'draft conflict'):
            w.validate_conflicts(data)

    def test_08_f04_owner(self):
        """REQ-WS-000-160"""
        data=contracts.contract()
        data['entries']['REQ-WS-000-193']['output']='Launch comparison'
        with self.assertRaisesRegex(ValueError,'owner output'):
            w.validate_outputs(data)

    def test_08_f05_direct(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'direct assertion'):
            contracts.direct_assertions('w.document(1,1)\nself.assertTrue(True)','w.document',1)

    def test_08_f06_live(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'direct assertion'):
            contracts.direct_assertions('self.assertFalse(False)','r.live_outputs',1)

    def test_08_f07_duplicate(self):
        """REQ-WS-000-199"""
        def call(*assumptions):
            return True
        with self.assertRaisesRegex(ValueError,'solver calls'):
            with contracts.solver_boundary(call):
                call()
                call()

    def test_08_f08_assumption(self):
        """REQ-WS-000-199"""
        def call(*assumptions):
            return True
        with self.assertRaisesRegex(ValueError,'solver assumption'):
            with contracts.solver_boundary(call):
                call(True)

    def test_08_f10_extra(self):
        """REQ-WS-000-128"""
        data=contracts.contract()
        data['release_examples']['2']['priority']=4
        with self.assertRaisesRegex(ValueError,'release operation'):
            w.validate_release_samples(data)

    def test_08_f11_order(self):
        """REQ-WS-000-128"""
        self.version_fault('Execution','Calculate the result before selection of the state.')

    def test_08_f12_copy(self):
        """REQ-WS-000-203"""
        from verification import record as r
        path=self.root/'copy.json'
        path.write_text('{"submission_hex":"7b7d"}')
        with self.assertRaisesRegex(ValueError,'submission bytes'):
            r.compare_submission(path,b'{"editor":null}')

    def test_08_r01_actions(self):
        """REQ-WS-000-160"""
        text=Path('WS-000.md').read_text()
        model=Path(w.MODEL).read_text()
        old='give each revision a reference to all its source bytes'
        new='record the digest and remove the original'
        with self.assertRaisesRegex(ValueError,'independent actions'):
            w.references(text.replace(old,new),model.replace(old,new),'WS-000','0.16','WS-000.md')

    def test_08_r02_description(self):
        """REQ-WS-000-161"""
        text='Both reviewers compare the dates of the events with the dates of the appointments before they sign the record of approval.'
        self.assertEqual(w.words(text),21)
        w.prose(text)

    def test_08_r03_inner(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'length'):
            w.prose('Use the key (the key is new). '+'Keep it. '*5)

    def test_08_r04_quotation(self):
        """REQ-WS-000-161"""
        self.assertEqual(w.words('Use "a pair of keys".'),2)
        self.assertEqual(w.words('Use “a pair of keys”.'),2)

    def test_08_r05_reference(self):
        """REQ-WS-000-162"""
        model=Path(w.MODEL).read_text().replace('normType =','INVALID normType =',1)
        with self.assertRaisesRegex(ValueError,'reference fields'):
            w.references(Path('WS-000.md').read_text(),model,'WS-000','0.16','WS-000.md')

    def test_08_r06_heading(self):
        """REQ-WS-000-162"""
        with self.assertRaisesRegex(ValueError,'heading'):
            w.blocks('\nkey\n\nsentence\n\n   ### Other\n\n','3')

    def test_08_r07_permission(self):
        """REQ-WS-000-196"""
        from verification import record as r
        self.assertFalse(r.independent_pass({}))
        self.assertFalse(r.editor_clear(contracts.contract(), self.root/"absent"))
        self.assertEqual(r.release_stop(False,False),1)
        self.assertEqual(r.release_stop(True,False),2)
        self.assertEqual(r.release_stop(True,True),0)

    def test_08_r08_root(self):
        """REQ-WS-000-202"""
        base,review=self.submission()
        for value in (1,2**63):
            self.assertFalse(w.reviewed(base,dict(review,unknown=value)))

    def test_08_r09_language_appointment(self):
        """REQ-WS-000-200"""
        base,review=self.submission()
        review['appointments'][0]['date']='2026-01-02'
        self.assertFalse(w.reviewed(base,review))
        self.assertTrue(w.reviewed(base,self.bind(review)))

    def test_08_r10_invisible(self):
        """REQ-WS-000-200"""
        base,review=self.submission()
        row=self.closed('A',base['evidence'])
        row['events'][0]['reviewer']='\u200b'
        self.assertFalse(w.reviewed(base,self.bind(dict(review,defects=[row]))))
        review['editor']='\u200b'
        for a in review['appointments']:
            a['editor']=review['editor']
        self.assertFalse(w.reviewed(base,self.bind(review)))

    def twice(self,base):
        row=self.closed('A',base['evidence'])
        opening,closing=row['events']
        row['events'].extend([dict(opening,status='reopened',date=closing['date']),
                              dict(closing,correction='second repair')])
        return row

    def test_08_r11_two_closures(self):
        """REQ-WS-000-200"""
        base,review=self.submission()
        row=self.twice(base)
        current=self.bind(dict(review,defects=[row]))
        self.assertFalse(w.reviewed(base,current))
        self.assertTrue(w.reviewed(base,current,{'A':row['events'][:3]}))
        from verification import record
        accepted=record.extensions(base,current,{})
        self.assertEqual(len(accepted['A']),1)
        self.assertEqual(record.extensions(base,current,accepted),accepted)

    def test_08_r12_reconcile(self):
        """REQ-WS-000-201"""
        base,_=self.submission()
        row=self.twice(base)
        pending=dict(row,events=row['events'][:3])
        r,folder,base,review=self.quarantine(dict(defects=[pending]))
        self.assertEqual(r.assess(base,review)['priority'],3)
        first=r.assess(base,self.bind(dict(review,defects=[pending])))
        self.assertNotIn('damaged',first)
        self.assertEqual(first['accepted']['A'],pending['events'])
        self.store_review(folder,first)
        self.assertEqual(r.assess(base,self.bind(dict(review,defects=[row])))['priority'],4)

    def test_08_r13_compiler_key(self):
        """REQ-WS-000-189"""
        from verification import record as r
        with self.assertRaisesRegex(ValueError,'compiler identity'):
            r.compiler_key([])

    def test_08_r14_source(self):
        """REQ-WS-000-189"""
        from verification import record as r
        with self.assertRaisesRegex(ValueError,'translation unit'):
            r.compilation_entry(dict(file='different.cpp',directory='build',command='cc -c different.cpp'),Path('build'))

    def test_08_r15_conflict(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        data['draft_conflict']['criteria']=['REQ-WS-000-048/1','REQ-WS-000-048/2']
        with self.assertRaisesRegex(ValueError,'draft conflict'):
            w.validate_conflicts(data)
        raw=Path('WS-000.md').read_bytes()
        new=raw.replace(b'**Terms**',b'**Terms **')
        key='REQ-WS-000-160/'
        decision=dict(editor='fixture',resolution='corrected',correction='Correct the prohibition.',
                      source=w.hashlib.sha256(raw).hexdigest(),corrected=w.hashlib.sha256(new).hexdigest(),
                      previous_criteria=[key+'1',key+'4'],criteria=[key+'1',key+'4'])
        with self.assertRaisesRegex(ValueError,'unchanged conflict'):
            w.draft_resolution(raw,new,decision)

    def test_08_r16_count(self):
        """REQ-WS-000-157"""
        loc,row=self.passage()
        row.update(count_rule='99.9',counted=['wrong'],reason='wrong')
        self.assertFalse(w.passage_decision(loc,row))

    def test_08_r17_tree(self):
        """REQ-WS-000-203"""
        r,folder,base,review=self.history_fixture()
        self.store_review(folder,r.assess(base,review))
        area=folder/'reviews'
        file=area/'unlisted.txt'
        file.write_text('{}')
        self.assertEqual(r.assess(base,review)['priority'],3)
        file.unlink()
        (area/'nested').mkdir()
        (area/'nested/other.json').write_text('{}')
        self.assertEqual(r.assess(base,review)['priority'],3)

    def test_08_boundary(self):
        """REQ-WS-000-194"""
        for value in (-1,0,1,2**63-2,2**63-1,2**63):
            if 0<=value<2**63:
                self.assertEqual(len(w.duty_digest(value)),64)
            else:
                with self.assertRaisesRegex(ValueError,'digest value'):
                    w.duty_digest(value)
        source='WS-000.md'
        raw=Path(source).read_bytes()
        for start,end in [(-1,1),(0,0),(1,1),(0,len(raw)+1)]:
            with self.assertRaisesRegex(ValueError,'location'):
                w.passage_bytes(f'{source}@{start}-{end}',dict(start=start,end=end,source=source,digest=w.hashlib.sha256(raw).hexdigest()))
        for start,end in [(0,1),(1,2),(len(raw)-2,len(raw)-1),(len(raw)-1,len(raw))]:
            self.assertEqual(w.passage_bytes(f'{source}@{start}-{end}',dict(start=start,end=end,source=source,digest=w.hashlib.sha256(raw).hexdigest())),raw[start:end].decode())

    def test_08_replacement(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        data['entries']['REQ-WS-000-194']['difference'].pop('new_criterion')
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('new criterion')

    def test_08_move_reasons(self):
        """REQ-WS-000-178"""
        reasons={'A':'first move'}
        with self.assertRaisesRegex(ValueError,'link reason'):
            w.link_reasons(['A','B'],reasons)
        w.link_reasons(['A','B'],dict(reasons,B='second move'))

    def test_08_abandoned(self):
        """REQ-WS-000-197"""
        self.assertTrue(w.assignment_sources('abandoned',False,'a'*64,None))
        self.assertFalse(w.assignment_sources('abandoned',False,'a'*64,''))
        self.assertFalse(w.assignment_sources('abandoned',False,None,None))
        assignment=self.root/'assignment'
        release=self.root/'released'
        assignment.write_text(json.dumps(dict(type='assignment',document='WS-000',version='2.3',date='2026-02-02')))
        release.write_text(json.dumps(dict(type='release',document='WS-000',version='2.2',date='2026-02-01')))
        a=w.hashlib.sha256(assignment.read_bytes()).hexdigest()
        b=w.hashlib.sha256(release.read_bytes()).hexdigest()
        self.assertTrue(w.assignment_files(dict(assignment=a,release=b),assignment,[release]))
        self.assertFalse(w.assignment_files(dict(assignment=b,release=b),assignment,[release]))
        self.assertFalse(w.assignment_files(dict(assignment=a,release=a),assignment,[release]))
        self.assertFalse(w.assignment_files(dict(assignment=a,release=b),assignment,[release,assignment]))
        self.assertEqual(w.version_state('abandoned',False,True,True),4)
        self.assertTrue(w.version(2,3,3,0,4))
        self.assertFalse(w.version(2,3,2,4,3+1))

    def test_08_call_control(self):
        """REQ-WS-000-199"""
        def call(*assumptions):
            return 1
        with contracts.solver_boundary(call):
            self.assertEqual(call(),1)
        with self.assertRaisesRegex(ValueError,'solver calls'):
            with contracts.solver_boundary(call):
                self.assertEqual(1,1)

    def test_08_failure_record(self):
        """REQ-WS-000-189"""
        from verification import record as r
        with mock.patch.object(r.subprocess,'run',side_effect=OSError('missing tool')):
            with self.assertRaisesRegex(SystemExit,'failed'):
                r.execute_stage('standard',{},self.root,{},[])
        self.assertIn('missing tool',(self.root/'standard.log').read_text())
        self.assertNotEqual(json.loads((self.root/'failure.json').read_text())['status'],0)

    def release_mutation(self,field,value):
        data=contracts.contract()
        data['operations']['release']['1'][field]=value
        with self.assertRaisesRegex(ValueError,'release operation'):
            w.validate_operations(data['operations'],data['examples'])

    def test_09_f01(self):
        """REQ-WS-000-128"""
        self.release_mutation('Execution','Read reviews before evidence.')

    def test_09_f02(self):
        """REQ-WS-000-128"""
        self.release_mutation('Limit','One reviewer and two open defects.')

    def test_09_f03(self):
        """REQ-WS-000-193"""
        self.edit('"new_criterion": "REQ-WS-000-194/15"','"new_criterion": "REQ-WS-000-194/2"',w.REGISTER)
        self.reject('comparison record')

    def test_09_f04(self):
        """REQ-WS-000-194"""
        with self.assertRaisesRegex(ValueError,'solver version'):
            contracts.solver_version('0.0.0')

    def test_09_f05(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'live file order'):
            contracts.live_order(['evidence','evidence'],['proofs','proofs','evidence','evidence'])

    def test_09_f06(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'description count'):
            contracts.description_count(None,21,21)

    def test_09_f07(self):
        """REQ-WS-000-199"""
        with self.assertRaisesRegex(ValueError,'solver restriction'):
            contracts.final_state('query',['query','true'],[])

    def test_09_f08(self):
        """REQ-WS-000-199"""
        with self.assertRaisesRegex(ValueError,'solver limit'):
            contracts.final_state('query',['query'],[60000])

    def test_09_f09(self):
        """REQ-WS-000-173"""
        with self.assertRaisesRegex(ValueError,'module assertions'):
            contracts.module_results('test_budget',[],contracts.contract())

    def test_09_f10(self):
        """REQ-WS-000-194"""
        from verification import record as r
        self.assertEqual(r.fuzz_arguments(),r.FUZZ_ARGS)
        self.assertFalse(r.fuzz_complete(b'-runs=1 -max_len=512\nDone 1 runs in 0 second(s)'))
        self.assertFalse(r.fuzz_complete(b'-runs=5000 -max_len=512\nDone 4999 runs in 0 second(s)'))
        self.assertTrue(r.fuzz_complete(b'-runs=5000 -max_len=512\nDone 5000 runs in 0 second(s)'))

    def test_09_f11(self):
        """REQ-WS-000-189"""
        from verification import record as r
        failed=r.subprocess.CompletedProcess([],1,stdout=b'[FAIL]')
        with mock.patch.object(r,'INDEPENDENT',('code-standards',)), mock.patch.object(r.subprocess,'run',return_value=failed):
            status=r.independent_results(self.root,{})['code-standards']['status']
            self.assertEqual(status,1)
        self.assertFalse(r.check_status('code-standards',0,1,b'[FAIL]'))
        self.assertFalse(r.check_status('code-standards',0,0,b'[FAIL]'))
        self.assertTrue(r.check_status('format',0,0,b'WebKit format check passed (3 files).'))

    def test_09_f12(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        data['draft_conflict']['correction']='Remove the obligation from both documents.'
        with self.assertRaisesRegex(ValueError,'draft conflict'):
            w.validate_conflicts(data)

    def test_09_p01(self):
        """REQ-WS-000-201"""
        r,folder,base,f=self.history_fixture()
        row=self.twice(base)
        def submit(n):
            proposal=self.bind(dict(f,defects=[dict(id='A',events=row['events'][:n])]))
            result=r.assess(base,proposal)
            self.assertEqual(result['review_record']['defects'][0]['events'],row['events'][:n])
            size=1 if n==4 and result['pending'] else n
            self.assertEqual(result['accepted']['A'],row['events'][:size])
            self.store_review(folder,result)
            return result['priority']
        self.assertEqual(submit(4),3)
        self.assertEqual(submit(2),3)
        self.assertEqual(submit(3),3)
        self.assertEqual(submit(4),4)

    def test_09_p02(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        self.store_review(folder,r.assess(base,f))
        (self.root/'alias').hardlink_to(next((folder/'reviews').glob('*.json')))
        self.assertEqual(r.assess(base,f)['priority'],3)

    def test_09_p03(self):
        """REQ-WS-000-161"""
        loc,row=self.passage()
        row.pop('reason')
        self.assertFalse(w.passage_decision(loc,dict(row,type='description',rule='6.3')))

    def test_09_p04(self):
        """REQ-WS-000-157"""
        loc,row=self.passage()
        self.assertFalse(w.passage_decision(loc,dict(row,reason=1)))
        self.assertFalse(w.passage_decision(loc,dict(row,inner=[False])))

    def test_09_p05(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'length'):
            w.prose('Use "'+'word '*26+'".')
        w.prose('Use "Keep the key".')

    def test_09_p06(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'paragraph length'):
            w.prose('Use the key (stop). '+'Keep it. '*5)
        w.prose('Use the key (ID). '+'Keep it. '*5)

    def wording_change(self,old,new):
        text=Path('WS-000.md').read_text().replace(old,new,1)
        model=Path(w.MODEL).read_text().replace(old,new,1)
        w.references(text,model,'WS-000','0.16','WS-000.md')

    def test_09_p07(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.wording_change('give each revision a reference to all its source bytes','record the digest and erase the file')

    def test_09_p08(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'actor'):
            self.wording_change('The editor ','A revision ')

    def test_09_p09(self):
        """REQ-WS-000-162"""
        import re
        for separator in ('','\t'):
            model=re.sub(r';\s+volume', ';'+separator+'volume', Path(w.MODEL).read_text())
            with self.assertRaisesRegex(ValueError,'reference fields'):
                w.references(Path('WS-000.md').read_text(),model,'WS-000','0.16','WS-000.md')

    def test_09_p10(self):
        """REQ-WS-000-190"""
        src=Path('WS-000.md').read_bytes()
        dst=src.replace(b'**Terms**',b'**Terms used**')
        decision=dict(editor='fixture',resolution='corrected',correction='Change verb.',
                      source=w.hashlib.sha256(src).hexdigest(),corrected=w.hashlib.sha256(dst).hexdigest(),
                      previous_criteria=['REQ-WS-000-160/1','REQ-WS-000-160/4'],criteria=['REQ-WS-000-048/1'])
        with self.assertRaisesRegex(ValueError,'unrelated'):
            w.draft_resolution(src,dst,decision)

    def test_09_p11(self):
        """REQ-WS-000-200"""
        self.assertFalse(w.person('⅓'))
        self.assertFalse(w.person('²'))
        self.assertTrue(w.person('李'))

    def test_09_p12(self):
        """REQ-WS-000-194"""
        data=contracts.contract()
        data['limits']['review_integer']['lower']=False
        with self.assertRaisesRegex(ValueError,'boundary'):
            w.validate_limits(data)

    def test_09_p13(self):
        """REQ-WS-000-190"""
        from verification import record as r,standard
        import contextlib
        proposal=contracts.contract()['draft_conflict']
        proposal.pop('status')
        target=self.root/'editor'
        shutil.copytree(ROOT,target,ignore=shutil.ignore_patterns('build','.git','.codex','.agents','.aws','__pycache__'))
        with contextlib.chdir(target):
            path=Path('verification/editor-resolution.json')
            path.unlink(missing_ok=True)
            before=r.snapshot()
            path.write_text(json.dumps(dict(proposal,editor='fixture',resolution='corrected')))
            self.assertTrue(r.editor_clear(contracts.contract(),editor='fixture'))
            self.assertFalse(r.editor_clear(contracts.contract(),editor='other'))
            self.assertNotEqual(before,r.snapshot())
            self.assertTrue(standard.audit(target))
            path.unlink()
            self.assertEqual(before,r.snapshot())

    def test_09_p14(self):
        """REQ-WS-000-189"""
        from verification import record as r
        src=str(Path('src/compiler/main.cpp').resolve())
        folder=self.root
        (folder/'CMakeCache.txt').write_text('CMAKE_CXX_COMPILER:FILEPATH=/usr/bin/clang++')
        with self.assertRaisesRegex(ValueError,'compiler command'):
            r.compilation_entry(dict(file=src,directory=str(folder),command='echo -c '+src),folder)

    def test_09_p15(self):
        """REQ-WS-000-201"""
        r,folder,base,f=self.history_fixture()
        current=self.bind(dict(f,defects=[self.closed('A',base['evidence'])]))
        result=r.assess(base,current)
        self.assertEqual(result['priority'],4)
        self.store_review(folder,result)
        for field in ('reviews','appointments'):
            current[field][1]['name']='successor'
        self.assertEqual(r.assess(base,self.bind(current))['priority'],4)

    def test_10_obligation_verb(self):
        """REQ-WS-000-160"""
        text=Path('WS-000.md').read_text()
        model=Path(w.MODEL).read_text()
        self.assertEqual(len(w.references(text,model,'WS-000','0.16','WS-000.md')),22)
        cases=[]
        for verb in ('must','must not','shall shall','should'):
            source=text.replace('editor shall give',f'editor {verb} give',1)
            cases.append(source)
            with self.assertRaisesRegex(ValueError,'invalid wording'):
                w.references(source,model,'WS-000','0.16','WS-000.md')
        self.assertEqual(cases,[text.replace('editor shall give','editor '+v+' give',1)
                                for v in ['must','must not','shall shall','should']])
        with self.assertRaisesRegex(ValueError,'wrong reference verb'):
            w.references(text,model.replace('editor shall','editor must',1),'WS-000','0.16','WS-000.md')

    def test_11_f01(self):
        """REQ-WS-000-189"""
        from verification import record as r
        with mock.patch.object(r,'independent_command',return_value=r.independent_command('format')):
            self.assertFalse(r.correct_operation('code-standards',r.independent_command('code-standards')))
            with mock.patch.object(r,'INDEPENDENT',('code-standards',)), mock.patch.object(r.subprocess,'run') as run:
                results=r.independent_results(self.root,{})
                self.assertEqual(results['code-standards']['status'],127)
                self.assertFalse(run.called)

    def altered_case(self,method,old,new):
        import inspect
        source=inspect.getsource(method)
        self.assertIn(old,source)
        contracts.review_case(method.__name__,source)
        with self.assertRaisesRegex(ValueError,'review case'):
            contracts.review_case(method.__name__,source.replace(old,new))

    def test_11_f02(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_08_r02_description,'self.assertEqual(w.words(text),21)',
                          'w.words(text)\n        self.assertEqual(21,21)')

    def test_11_f03(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_09_p01,'self.assertEqual(submit(2),3)','self.assertEqual(3,3)')

    def test_11_f04(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_10_obligation_verb,"('must','must not','shall shall','should')","('should',)*4")

    def test_11_f05(self):
        """REQ-WS-000-194"""
        with self.assertRaisesRegex(ValueError,'version observation'):
            contracts.version_observation('4.13.4',[])

    def test_11_f06(self):
        """REQ-WS-000-173"""
        original='assert.equal(m.copy(Array(65535).fill(1)).length, 65535);'
        self.assertIn(original,Path('test_foundations.py').read_text())
        with self.assertRaisesRegex(ValueError,'module input'):
            contracts.module_input('assert.equal(65535, 65535);',contracts.byte_digest(original))

    def test_11_f07(self):
        """REQ-WS-000-173"""
        source='fn f() -> int { return 0; }'
        binary=dict(path='compiler',digest='a'*64)
        plan=contracts.contract()['launches']
        calls=[dict(binary,**row) for row in plan]
        key=contracts.byte_digest('// comment\r'+source)
        index=next(i for i,row in enumerate(plan) if row['input']==key)
        calls[index]['input']=contracts.byte_digest(source)
        with self.assertRaisesRegex(ValueError,'wrong compiler launch'):
            contracts.launches(calls,binary,plan)
        path=self.root/'input'
        path.write_bytes(b'x\r\n')
        command=['compiler',str(path)]
        initial=contracts.launch_input(command,b'')
        result=mock.Mock(stdout=b'a\r\n',stderr=b'',returncode=0)
        self.assertEqual(contracts.launch_values(command,initial,result)['output'],contracts.byte_digest(b'a\r\n'))
        path.write_bytes(b'x\n')
        with self.assertRaisesRegex(ValueError,'changed compiler input'):
            contracts.launch_values(command,initial,result)

    def test_11_f08(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        entry=data['entries']['REQ-WS-000-194']
        old=entry['difference']['input']
        entry['reason']=entry['difference']['input']=old.replace('omits','includes')
        self.edit(old,entry['reason'],w.GUIDE)
        with self.assertRaisesRegex(ValueError,'comparison record'):
            w.comparison_record(self.root,data)
        self.edit(entry['reason'],old,w.GUIDE)
        self.assertEqual(w.verb_results('shall'),('reject','accept','accept'))
        self.assertEqual(w.verb_results('must'),('accept','reject','reject'))
        self.edit('For 0.10, accept `must`','For 0.10, accept `shall`',w.GUIDE)
        self.reject('verb comparison')

    def test_11_f09(self):
        """REQ-WS-000-199"""
        solver=object()
        with self.assertRaisesRegex(ValueError,'solver settings'):
            contracts.setting(solver,solver,(),dict(timeout=2000,random_seed=7))

    def test_11_f10(self):
        """REQ-WS-000-199"""
        with self.assertRaisesRegex(ValueError,'solver receiver'):
            contracts.setting(object(),object(),(),dict(timeout=2000))

    def sentence_pair(self,new):
        old='The editor shall give each revision a reference to all its source bytes.'
        text=Path('WS-000.md').read_text().replace(old,new,1)
        model=Path(w.MODEL).read_text().replace(old,new,1)
        return len(w.references(text,model,'WS-000','0.16','WS-000.md'))

    def test_11_p01(self):
        """REQ-WS-000-160"""
        self.assertEqual(self.sentence_pair('If the input is empty, the compiler shall reject the module.'),22)

    def test_11_p02(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall record the digest, then erase the file.')

    def test_11_p03(self):
        """REQ-WS-000-160"""
        self.assertEqual(self.sentence_pair('The editor shall compare the source and model.'),22)

    def test_11_p04(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'paragraph length'):
            w.prose('Use the key (wait). '+'Keep it. '*5)

    def test_11_p05(self):
        """REQ-WS-000-161"""
        self.assertEqual(w.words('The unit weighs 20 kg.'),4)
        self.assertEqual(w.words('Use '+'5 kg '*10+'.'),11)
        w.prose('Use '+'5 kg '*10+'.')

    def test_11_p06(self):
        """REQ-WS-000-162"""
        model=Path(w.MODEL).read_text().replace('/* The editor shall give','/*\u00a0The editor shall give',1)
        with self.assertRaisesRegex(ValueError,'wrong reference'):
            w.references(Path('WS-000.md').read_text(),model,'WS-000','0.16','WS-000.md')

    def test_11_p07(self):
        """REQ-WS-000-189"""
        from verification import record as r
        self.assertFalse(r.check_status('code-standards',0,0,b'ERROR: no source files checked'))

    def test_11_p08(self):
        """REQ-WS-000-194"""
        from verification import record as r
        self.assertFalse(r.fuzz_complete(b'-runs=5000 -max_len=512 -runs=1\nDone 5000 runs in 0 second(s)\nDone 1 runs in 0 second(s)'))

    def test_11_p09(self):
        """REQ-WS-000-190"""
        source=Path('WS-000.md').read_bytes()
        target=source.replace(b'Give each issue one',b'Give every issue one',1)
        refs=['REQ-WS-000-'+x for x in ('160/1','160/4','048/1')]
        decision=dict(editor='fixture',resolution='corrected',correction='Use shall once.',
            source=w.hashlib.sha256(source).hexdigest(),corrected=w.hashlib.sha256(target).hexdigest(),
            previous_criteria=refs,criteria=refs[-1:])
        with self.assertRaisesRegex(ValueError,'unrelated correction'):
            w.draft_resolution(source,target,decision)

    def refused_report(self,duplicate):
        r,folder,base,f=self.history_fixture()
        row=self.twice(base)
        if not duplicate:
            row['events'][1]['correction']=''
        result=r.assess(base,self.bind(dict(f,defects=[row,row] if duplicate else [row])))
        self.assertEqual(result['priority'],3)
        self.store_review(folder,result)
        proposal=self.bind(dict(f,defects=[self.closed('A',base['evidence'])]))
        self.assertEqual(r.assess(base,proposal)['priority'],3)

    def test_11_p10(self):
        """REQ-WS-000-201"""
        self.refused_report(False)

    def test_11_p11(self):
        """REQ-WS-000-201"""
        self.refused_report(True)

    def test_11_p12(self):
        """REQ-WS-000-202"""
        _,f=self.submission()
        for row in f['duties'].values():
            row['reason']='\u200b'
        self.assertFalse(w.valid_duties(f))

    def test_11_p13(self):
        """REQ-WS-000-157"""
        loc,row=self.passage()
        self.assertFalse(w.passage_decision(loc,dict(row,reason='\u200b')))

    def test_11_p14(self):
        """REQ-WS-000-157"""
        loc,row=self.passage()
        self.assertFalse(w.passage_decision(loc,dict(row,type='description',rule='6.3')))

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

    def test_11_p15(self):
        """REQ-WS-000-203"""
        self.linked_inventory(False)

    def test_11_p16(self):
        """REQ-WS-000-203"""
        self.linked_inventory(True)

    def test_12_f01(self):
        """REQ-WS-000-194"""
        plan=Path('vanguard.toml').read_text()
        w.testing_plan(plan)
        with self.assertRaisesRegex(ValueError,'testing plan'):
            w.testing_plan(plan.replace(',"verification/record.py","verification/contracts.py"',''))

    def test_12_f02(self):
        """REQ-WS-000-194"""
        plan=Path('vanguard.toml').read_text()
        for old,new in zip(('06_r04_reused_approval','06_r02_unrelated','06_f09_final_call'),('document','version','change')):
            plan=plan.replace('test_'+old,'test_'+new)
        with self.assertRaisesRegex(ValueError,'testing plan'):
            w.testing_plan(plan)

    def test_12_f03(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_08_r02_description,'self.assertEqual(w.words(text),21)',
            'if False:\n            self.assertEqual(w.words(text),21)\n        count=w.words\n        count(text)\n        self.assertEqual(21,21)')

    def test_12_f04(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_09_p01,'def submit(n):','def submit(n):\n            n=1 if n==2 else n')
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_09_p01',['events:4','events:1','events:3','events:4'])

    def test_12_f05(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_10_obligation_verb,'w.references(source,model','w.references(cases[0],model')
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_10_obligation_verb',['must']*4)

    def test_12_f06(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_11_p10,'refused_report(False)','refused_report(True)')
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_11_p10',['duplicate','short'])

    def test_12_f07(self):
        """REQ-WS-000-152"""
        self.altered_case(self.test_11_p16,'linked_inventory(True)','linked_inventory(False)')
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_11_p16',['symbolic']*2)

    def test_12_f08(self):
        """REQ-WS-000-199"""
        class Solver:
            def set(self,*args,**keys):
                self.options=keys
        with self.assertRaisesRegex(ValueError,'unexpected solver settings'):
            with contracts.solver_lifetime(Solver.set):
                solver=Solver()
                Solver.set(solver,random_seed=7)
                solver.set(timeout=2000)

    def test_12_f09(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        data['replacement_plan'].pop()
        with self.assertRaisesRegex(ValueError,'comparison record'):
            w.comparison_record(self.root,data)

    def test_12_f10(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        data['replacement_plan'][-1]=data['replacement_plan'][0]
        with self.assertRaisesRegex(ValueError,'comparison record'):
            w.comparison_record(self.root,data)

    def test_12_f11(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        proposal=dict(data['draft_conflict'])
        proposal.pop('status')
        data['conflicts']=[dict(proposal,editor='fixture',resolution='corrected',
                                criteria=['REQ-WS-000-048/1'],correction='Change the fuzz count.')]
        with self.assertRaisesRegex(ValueError,'unresolved conflict'):
            w.validate_conflicts(data)

    def test_12_f12(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        data['entries']['REQ-WS-000-193']['difference']['missing_rule']='\u200b'
        data['replacement_plan'][0]['missing_rule']='\u200b'
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('missing rule')

    def test_12_p01(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall compare the source and delete the evidence.')
        self.assertEqual(self.sentence_pair('The editor shall compare the old file with the new file.'),22)

    def test_12_p02(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'missing action'):
            self.sentence_pair('The editor shall .')

    def test_12_p03(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall record the digest; erase the file.')

    def test_12_p04(self):
        """REQ-WS-000-161"""
        for verb in ('read','go','continue','wait','stop'):
            with self.assertRaisesRegex(ValueError,'paragraph length'):
                w.prose(f'Use the key ({verb}). '+'Keep it. '*5)
        self.assertIsNone(w.prose('Use the key (ID). '+'Keep it. '*5))

    def test_12_p05(self):
        """REQ-WS-000-161"""
        for value in ('5 kPa','12 mL','34 MPa','50 mm','2.5 kg','5 kg/m²','3 m/s²'):
            self.assertEqual(w.words('Use '+value+'.'),2)

    def test_12_p06(self):
        """REQ-WS-000-189"""
        from verification import record
        log=b'Host test coverage passed: lines 0/313 (0.0%), functions 0/30 (0.0%), branches 0/1004 (0.0%).'
        self.assertFalse(record.check_status('coverage',0,0,log))

    def test_12_p07(self):
        """REQ-WS-000-189"""
        from verification import record
        log=b'Doxygen check passed: 1 HTML files, 1 XML files generated, 1 declarations 100% documented.'
        self.assertFalse(record.check_status('doxygen',0,0,log))

    def test_12_p08(self):
        """REQ-WS-000-189"""
        from verification import record
        log=b'[PASS] run warspite_host (ASan+UBSan)\n-runs=5000 -max_len=512\nDone 5000 runs in 0 second(s)\nexit=0\n'
        self.assertFalse(record.check_status('sanitisers',0,0,log))

    def report_sequence(self,mode):
        r,folder,base,f=self.history_fixture()
        row=self.twice(base)
        short=self.closed('A',base['evidence'])
        def submit(*rows):
            outcome=r.assess(base,self.bind(dict(f,defects=list(rows))))
            self.store_review(folder,outcome)
            return outcome
        if mode=='changed':
            self.assertEqual(submit(short)['priority'],4)
            row['events'][1]['correction']='other'
        if mode=='odd':
            row['events'][1]['status']='open'
        if mode=='duplicate':
            other=self.twice(base)
            other['events'][1]['correction']='other'
            result=submit(row,other)
            self.assertEqual(result['priority'],3)
            self.assertEqual([len(item['events']) for item in result['pending']],[1,3])
        else:
            result=submit(row)
            self.assertEqual(result['priority'],3)
            self.assertEqual(result['pending'][0]['events'][-1],row['events'][2])
        self.assertEqual(submit(short)['priority'],3)
        self.assertEqual(submit(dict(id='A',events=self.twice(base)['events'][:3]))['priority'],3)
        self.assertEqual(submit(self.twice(base))['priority'],4)

    def test_12_p09(self):
        """REQ-WS-000-201"""
        self.report_sequence('changed')

    def test_12_p10(self):
        """REQ-WS-000-201"""
        self.report_sequence('odd')

    def test_12_p11(self):
        """REQ-WS-000-201"""
        self.report_sequence('duplicate')

    def test_12_p12(self):
        """REQ-WS-000-201"""
        r,_,base,f=self.history_fixture()
        row=dict(self.closed('A',base['evidence']),id='\u200b')
        self.assertEqual(r.assess(base,self.bind(dict(f,defects=[row])))['priority'],3)

    def test_12_p13(self):
        """REQ-WS-000-201"""
        r,_,base,f=self.history_fixture()
        row=self.closed('A',base['evidence'])
        row['events'][1]['correction']='\u200b'
        outcome=r.assess(base,self.bind(dict(f,defects=[row])))
        self.assertEqual(outcome['priority'],3)
        self.assertEqual(outcome['accepted']['A'],row['events'][:1])

    def test_12_p14(self):
        """REQ-WS-000-157"""
        quote='Include the start position.'
        data=Path('WS-000.md').read_bytes()
        start=data.index(quote.encode())
        end=start+len(quote)
        loc=f'WS-000.md@{start}-{end}'
        row=dict(start=start,end=end,source='WS-000.md',digest=w.hashlib.sha256(data).hexdigest(),quote=quote,
                 type='description',rule='6.3',words=w.words(quote),decision='approve',reason='Command.',inner=[])
        self.assertFalse(w.passage_decision(loc,row))
        self.assertTrue(w.passage_decision(loc,dict(row,type='instruction',rule='5.1')))

    def test_12_p15(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        result=r.assess(base,f)
        result['submission_hex']=b'{}'.hex()
        with self.assertRaisesRegex(ValueError,'submission object'):
            r.save_review(folder,result,b'{}')

    def test_12_p16(self):
        """REQ-WS-000-197"""
        p=self.root/'record'
        p.write_bytes(b'garbage')
        digest=w.hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertFalse(w.assignment_files(dict(assignment=digest,release=digest),p,[p]))
        q=self.root/'summary'
        p.write_text(json.dumps(dict(type='assignment',document='WS-000',date='2026-01-01',version='2.3')))
        q.write_text(json.dumps(dict(type='release',document='WS-000',date='2026-01-02',version='2.2')))
        a,b=[w.hashlib.sha256(file.read_bytes()).hexdigest() for file in (p,q)]
        self.assertFalse(w.assignment_files(dict(assignment=a,release=b),p,[q]))
        self.assertFalse(w.assignment_files(dict(assignment=b,release=a),q,[p]))
        q.write_text(json.dumps(dict(type='release',document='WS-000',date='2025-12-31',version='2.2')))
        b=w.hashlib.sha256(q.read_bytes()).hexdigest()
        self.assertTrue(w.assignment_files(dict(assignment=a,release=b),p,[q]))
        self.assertFalse(w.assignment_files(dict(assignment=b,release=a),q,[p]))

    def test_13_f01(self):
        """REQ-WS-000-194"""
        plan=Path('vanguard.toml').read_text()
        with self.assertRaisesRegex(ValueError,'testing plan'):
            w.testing_plan(plan.replace(',"WS-000.md"','').replace(', "WS-000.md", "verification/WS-000.md"',''))
        with self.assertRaisesRegex(ValueError,'language inventory'):
            w.language_inventory(b'ASD-STE100 check passed (24 files, 390 sentences checked).')

    def test_13_f02(self):
        """REQ-WS-000-195"""
        data=self.proof_fixture('review')
        data['replays'].pop()
        with self.assertRaisesRegex(ValueError,'replay'):
            contracts.check_proofs(data,contracts.contract())

    def test_13_f03(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_12_p10',['missing correction'])
        self.assertEqual(contracts.report_fault([dict(events=[{},dict(status='open'),{},{}])]),'misplaced opening')

    def test_13_f04(self):
        """REQ-WS-000-152"""
        base,_=self.submission()
        row=self.twice(base)
        with self.assertRaisesRegex(ValueError,'different corrections'):
            contracts.report_fault([row,row])

    def test_13_f05(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_12_p06',[])

    def test_13_f06(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_12_p05',['Use 50 mm.=2']*7)
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_12_p05',[])

    def test_13_f07(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_12_p16',['garbage']*5)
        with self.assertRaisesRegex(ValueError,'record input'):
            contracts.record_input(b'garbage')

    def test_13_f08(self):
        """REQ-WS-000-195"""
        register=contracts.contract()
        data=self.proof_fixture('review')
        data['solutions'][51]['consistent']='True'
        with self.assertRaisesRegex(ValueError,'false solution'):
            contracts.check_proofs(data,register)
        data=self.proof_fixture('review')
        data['replays'][0]['number']+=1
        with self.assertRaisesRegex(ValueError,'replay'):
            contracts.check_proofs(data,register)

    def test_13_f09(self):
        """REQ-WS-000-193"""
        text=Path('WS-000.md').read_text()
        text=text.replace('`184`, `185`','`185`, `184`').replace('`193`, `194`','`194`, `193`')
        with self.assertRaisesRegex(ValueError,'replacement order'):
            w.replacement_order(text,contracts.contract())

    def test_13_f10(self):
        """REQ-WS-000-194"""
        register=contracts.contract()
        register['limits']['solver_time']['exclusion']='\u200b'
        with self.assertRaisesRegex(ValueError,'boundary exclusion'):
            w.validate_limits(register)

    def test_13_f11(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        item=dict(data['draft_conflict'])
        item.pop('status')
        data['conflicts']=[dict(item,editor='\u200b',resolution='corrected')]
        with self.assertRaisesRegex(ValueError,'unresolved conflict'):
            w.validate_conflicts(data)

    def test_13_f12(self):
        """REQ-WS-000-194"""
        register=contracts.contract()
        register['entries']['REQ-WS-000-195']['cases'][0]['id']='\u200b'
        with self.assertRaisesRegex(ValueError,'case name'):
            w.validate_limits(register)

    def test_13_f13(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        item=data['entries']['REQ-WS-000-048']
        item['retention_basis']=item['reason']='\u200b'
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('retention')

    def test_13_f14(self):
        """REQ-WS-000-178"""
        self.edit('For 0.12, reject `must`','For 0.11, reject `must`',w.GUIDE)
        self.reject('verb comparison')
        self.assertEqual(w.verb_results('shall'),('reject','accept','accept'))

    def test_13_f15(self):
        """REQ-WS-000-190"""
        source=Path('WS-000.md').read_bytes()
        new=source.replace(b'Include the input and the result in each case.',b'Include the input or the result in each case.')
        refs=['REQ-WS-000-128/2','REQ-WS-000-128/3']
        item=dict(source=w.hashlib.sha256(source).hexdigest(),corrected=w.hashlib.sha256(new).hexdigest(),
                  criteria=refs,previous_criteria=refs,editor='fixture',resolution='corrected',correction='Change the fuzz count.')
        with self.assertRaisesRegex(ValueError,'correction text'):
            w.draft_resolution(source,new,item)

    def test_13_f16(self):
        """REQ-WS-000-189"""
        from verification import record as r
        with mock.patch.object(r,'decision',self.root/'decision'):
            r.failed_run(self.root,{},[])
            self.assertEqual(r.read_object(r.decision)['priority'],1)
            self.assertEqual(set(r.read_object(self.root/'diagnostics.json')),set(r.INDEPENDENT))
            for name in r.INDEPENDENT:
                self.assertTrue((self.root/(name+'.status')).is_file())

    def test_13_p01(self):
        """REQ-WS-000-160"""
        for text in ('the document','not the file'):
            with self.assertRaisesRegex(ValueError,'missing action'):
                self.sentence_pair('The editor shall '+text+'.')

    def test_13_p02(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall record the digest then erase the file.')

    def test_13_p03(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall compare the source and delete.')

    def test_13_p04(self):
        """REQ-WS-000-161"""
        for verb in ('open','close','send','erase'):
            with self.assertRaisesRegex(ValueError,'paragraph length'):
                w.prose(f'Use the key ({verb}). '+'Keep it. '*5)
        self.assertIsNone(w.prose('Use the key (ID). '+'Keep it. '*5))

    def test_13_p05(self):
        """REQ-WS-000-161"""
        for unit in ('Ω','kΩ','lm','rad','kPa','kg/m²'):
            self.assertEqual(w.words('Use 5 '+unit+'.'),2)

    def test_13_p06(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'paragraph length'):
            w.prose('Use the key “Wait.”. '+'Keep it. '*5)

    def test_13_p07(self):
        """REQ-WS-000-157"""
        self.assertTrue(w.wrong_classification(False,'If the count agrees, do not include the fields.'))
        self.assertFalse(w.wrong_classification(True,'If the count agrees, do not include the fields.'))

    def test_13_p08(self):
        """REQ-WS-000-157"""
        for command in ('Send the file.','Ignore spaces.','Include the start position.'):
            self.assertTrue(w.wrong_classification(False,command))

    def replay_opening(self,field,value,priorities):
        r,folder,base,f=self.history_fixture()
        pair=self.closed('A',base['evidence'])
        modified=self.twice(base)
        index=2 if field=='early' else 0
        modified['events'][index]['date' if index else field]=value
        with mock.patch.object(r,'decision',self.root/'published'):
            for i,row in enumerate([pair,modified,pair,self.twice(base)]):
                outcome=r.assess(base,self.bind(dict(f,defects=[row])))
                self.store_review(folder,outcome)
                r.publish(json.dumps(outcome))
                self.assertEqual(r.read_object(r.decision)['priority'],priorities[i])
                self.assertEqual(outcome['accepted']['A'],pair['events'] if i<3 else row['events'])
                self.assertEqual(len(outcome['pending']),int(i in (1,2) and index==0))
                self.assertEqual(r.review_inventory(),r.inventory_files('reviews'))
                self.assertEqual(r.inventory_files('recovery'),{})

    def test_13_p09(self):
        """REQ-WS-000-201"""
        self.replay_opening('reviewer','',[4,3,3,4])

    def test_13_p10(self):
        """REQ-WS-000-201"""
        self.replay_opening('date','2025-12-31',[4,3,3,4])

    def test_13_p11(self):
        """REQ-WS-000-201"""
        self.replay_opening('early','2026-01-01',[4,3,4,4])

    def test_13_p12(self):
        """REQ-WS-000-200"""
        self.assertFalse(w.person('fixture-technical\ufe0f'))
        self.assertFalse(w.person('\u3164'))
        r,_,base,f=self.history_fixture()
        row=self.closed('\u3164',base['evidence'])
        self.assertEqual(r.assess(base,self.bind(dict(f,defects=[row])))['priority'],3)

    def test_13_p13(self):
        """REQ-WS-000-197"""
        path=self.root/'assignment'
        path.write_bytes(b'not a draft')
        digest=w.hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertFalse(w.assignment_files(dict(assignment=digest,release=None),path,[]))

    def test_13_p14(self):
        """REQ-WS-000-173"""
        path=self.root/'input'
        path.write_bytes(b'x')
        args=['warspite',str(path)]
        before=contracts.launch_input(args,b'')
        path.unlink()
        result=mock.Mock(stdout=b'',stderr=b'',returncode=0)
        with self.assertRaisesRegex(ValueError,'changed compiler input'):
            contracts.launch_values(args,before,result)
        path.mkdir()
        with self.assertRaisesRegex(ValueError,'changed compiler input'):
            contracts.launch_values(args,before,result)
        path.rmdir()
        absent=contracts.launch_input(args,b'')
        self.assertEqual(contracts.launch_values(args,absent,result)['kind'],'absent')
        self.assertEqual(contracts.launch_values(args,absent,result)['input'],contracts.byte_digest(b''))

    def test_13_p15(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        with self.assertRaisesRegex(ValueError,'missing submission'):
            r.save_review(folder,r.assess(base,f))

    def test_13_p16(self):
        """REQ-WS-000-203"""
        r,folder,base,_=self.history_fixture()
        out=r.assess(base,{})
        out.update(priority=4,eligible=True)
        with self.assertRaisesRegex(ValueError,'decision result'):
            self.store_review(folder,out)
        out['submission_hex']=b'{}'.hex()
        with self.assertRaisesRegex(ValueError,'decision result'):
            r.submission_object(out)

    def test_13_p17(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        out=r.assess(base,f)
        out['accepted']={'D':self.closed('D',base['evidence'])['events']}
        with self.assertRaisesRegex(ValueError,'accepted extension'):
            self.store_review(folder,out)

    def test_13_p18(self):
        """REQ-WS-000-203"""
        from verification import record as r
        for raw,kind in [(None,'read'),(b'{','syntax'),(b'\xff','encoding'),(b'[]','type'),(b'{"a":1,"a":2}','duplicate')]:
            obj,error=r.parse_submission(raw)
            self.assertEqual(obj,{})
            self.assertEqual(error['category'],kind)
        self.assertEqual(r.parse_submission(b'{')[1]['offset'],1)
        self.assertEqual(r.parse_submission(b'{}'),({},None))

    def test_13_p19(self):
        """REQ-WS-000-189"""
        from verification import record as r
        log=self.sanitiser_log()
        self.assertTrue(r.check_status('sanitisers',0,0,log))
        self.assertFalse(r.check_status('sanitisers',0,0,log.replace(b'Seed: 9',b'Seed: 2')))
        self.assertFalse(r.check_status('sanitisers',0,0,log.replace(b'[PASS] build',b'skipped')))

    def sanitiser_log(self):
        return (b'[PASS] Sanitiser suite completeness verified (1/1 files)\n'
                b'[PASS] build warspite_fuzz (libFuzzer+ASan+UBSan)\n'
                b'[PASS] run warspite_fuzz (-runs=5000 -max_len=512 -seed=9 -timeout=5)\n'
                b'[PASS] build warspite_host (ASan+UBSan)\n[PASS] run warspite_host (ASan+UBSan)\n\n'
                b'build/warspite_fuzz -runs=5000 -max_len=512 -seed=9 -timeout=5\nINFO: Seed: 9\n'
                b'Done 5000 runs in 0 second(s)\nexit=0\n')

    def test_13_p20(self):
        """REQ-WS-000-189"""
        from verification import record as r
        log=self.sanitiser_log().replace(b'exit=0',b'ERROR: unexpected failure\nexit=0')
        self.assertFalse(r.check_status('sanitisers',0,0,log))

    def test_14_f01(self):
        """REQ-WS-000-195"""
        for calls in ([],['substitute'],['simplify'],['simplify','substitute']):
            with self.assertRaisesRegex(ValueError,'solver replay'):
                contracts.require_replay(calls,True)
        self.assertIsNone(contracts.require_replay(['substitute','simplify'],True))

    def test_14_f02(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p09',[])
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p09',['date:2025-12-31'])

    def test_14_f03(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p11',[])
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p11',['date:invalid'])

    def test_14_f04(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p19',[])

    def test_14_f05(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p20',[])

    def test_14_f06(self):
        """REQ-WS-000-152"""
        from verification import record as r
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p18',[])
        self.assertEqual(r.parse_submission('{"é":}'.encode())[1]['offset'],6)

    def test_14_f07(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_f08',[])
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_f08',['276:consistent=False'])

    def test_14_f08(self):
        """REQ-WS-000-152"""
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence('test_13_p12',[])

    def altered_proof(self,change):
        data=self.proof_fixture('fixture')
        change(data['proofs'])
        with self.assertRaisesRegex(ValueError,'saved decision'):
            contracts.check_proofs(data,contracts.contract())

    def test_14_f09(self):
        """REQ-WS-000-195"""
        self.altered_proof(lambda p:p['REQ-WS-000-048'].update(counterexample=p['REQ-WS-000-048']['valid']))

    def test_14_f10(self):
        """REQ-WS-000-195"""
        self.altered_proof(lambda p:p['REQ-WS-000-048'].update(removed='not the removed comparison'))

    def test_14_f11(self):
        """REQ-WS-000-199"""
        self.altered_proof(lambda p:p['REQ-WS-000-193']['branches']['retired=False'].update(undeclared='999'))

    def test_14_f12(self):
        """REQ-WS-000-199"""
        self.altered_proof(lambda p:p['REQ-WS-000-048']['counterexample'].update(a=False))

    def test_14_f13(self):
        """REQ-WS-000-048"""
        with self.assertRaisesRegex(ValueError,'testing plan'):
            w.testing_plan(Path('vanguard.toml').read_text().replace('enforce_british_english = true','enforce_british_english = 1'))

    def test_14_f14(self):
        """REQ-WS-000-048"""
        with self.assertRaisesRegex(ValueError,'testing plan'):
            w.testing_plan(Path('vanguard.toml').read_text().replace('min_tests = 373','min_tests = 373.0'))

    def test_14_f15(self):
        """REQ-WS-000-194"""
        data=contracts.contract()
        data['entries']['REQ-WS-000-195']['cases'][0]['id']='different-permanent-name'
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('permanent case')

    def test_14_f16(self):
        """REQ-WS-000-194"""
        data=contracts.contract()
        data['boundary_examples']['\u200b']=data['boundary_examples'].pop('digits-63')
        data['limits']['digest_digits']['cases'][0]='\u200b'
        with self.assertRaisesRegex(ValueError,'case name'):
            w.validate_limits(data)

    def test_14_f17(self):
        """REQ-WS-000-193"""
        data=contracts.contract()
        entry=data['entries']['REQ-WS-000-048']
        entry['retention_basis']=entry['reason']='\u3164'
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject('retention')

    def test_14_f18(self):
        """REQ-WS-000-190"""
        data=contracts.contract()
        p=dict(data['draft_conflict'])
        p.pop('status')
        data['conflicts']=[dict(p,resolution='corrected',editor='fixture',criteria=p['criteria']*2,
            previous_criteria=p['previous_criteria']*2,correction=p['correction']+'\n\n'+p['correction'])]
        with self.assertRaisesRegex(ValueError,'unresolved conflict'):
            w.validate_conflicts(data)

    def test_14_p01(self):
        """REQ-WS-000-160"""
        for verb in ('resolve','prevent','remove'):
            with self.assertRaisesRegex(ValueError,'independent actions'):
                self.sentence_pair('The editor shall compare the source and '+verb+'.')

    def test_14_p02(self):
        """REQ-WS-000-160"""
        for word in ('THEN','Then','then'):
            with self.assertRaisesRegex(ValueError,'independent actions'):
                self.sentence_pair('The editor shall record the digest '+word+' erase the file.')

    def test_14_p03(self):
        """REQ-WS-000-161"""
        for quote in ('“Wait”','“Wait.”'):
            with self.assertRaisesRegex(ValueError,'paragraph length'):
                w.prose('Use the key '+quote+'. '+'Keep it. '*5)

    def test_14_p04(self):
        """REQ-WS-000-161"""
        with self.assertRaisesRegex(ValueError,'paragraph length'):
            w.prose('Use the key (print). '+'Keep it. '*5)
        self.assertIsNone(w.prose('Use the key (ID 2). '+'Keep it. '*5))

    def test_14_p05(self):
        """REQ-WS-000-161"""
        for symbol in ('Wb','lx','Bq','T','µF','sr','kΩ','m/s²','min','h','d'):
            self.assertEqual(w.words('Use 5 '+symbol+'.'),2)

    def check_command(self,quote):
        self.assertTrue(w.wrong_classification(False,quote))
        self.assertFalse(w.wrong_classification(True,quote))

    def test_14_p06(self):
        """REQ-WS-000-157"""
        self.check_command('Before an evaluation, remove the earlier permission.')

    def test_14_p07(self):
        """REQ-WS-000-157"""
        self.check_command('First, examine the evidence from section 16.')

    def test_14_p08(self):
        """REQ-WS-000-157"""
        self.check_command('Then examine the decisions from section 15.')

    def test_14_p09(self):
        """REQ-WS-000-157"""
        self.check_command('Always include the input and the result.')

    def test_14_p10(self):
        """REQ-WS-000-157"""
        self.check_command('Escape quotation marks and reverse solidus characters with a reverse solidus.')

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

    def test_14_p11(self):
        """REQ-WS-000-198"""
        ctx=self.history_fixture()
        base=ctx[2]
        row=self.twice(base)
        row['events'][2]['date']='2026-01-01'
        results=[self.history_step(ctx,item) for item in (row,self.closed('A',base['evidence']),self.twice(base))]
        self.assertEqual([o['priority'] for o in results],[3,4,4])
        source=ctx[0].digest(json.dumps(results[0]['review_record']).encode())
        event=dict(id='A',position=2,reason='before closure',event=row['events'][2],copies=[source])
        self.assertEqual(results[1]['discarded'],[event])
        self.assertEqual(results[2]['discarded'],[event])
        self.assertEqual(results[2]['pending'],[])

    def test_14_p12(self):
        """REQ-WS-000-201"""
        ctx=self.history_fixture()
        base=ctx[2]
        self.history_step(ctx,self.closed('A',base['evidence']))
        row=self.twice(base)
        row['events'][2]['date']='2026-01-01'
        row['events']+=self.twice(base)['events'][2:]
        self.assertEqual(self.history_step(ctx,row)['priority'],3)
        result=self.history_step(ctx,self.twice(base))
        self.assertEqual(result['priority'],3)
        self.assertEqual([len(p['events']) for p in result['pending']],[5])
        row['events'][2]['date']='2026-01-02'
        self.assertEqual(self.history_step(ctx,row)['priority'],4)

    def test_14_p13(self):
        """REQ-WS-000-201"""
        ctx=self.history_fixture()
        base=ctx[2]
        row=self.twice(base)
        row['events'][0]['reviewer']=''
        self.assertEqual(self.history_step(ctx,row)['priority'],3)
        self.assertEqual(self.history_step(ctx,self.closed('A',base['evidence']))['priority'],3)
        self.assertEqual(self.history_step(ctx,self.twice(base))['priority'],4)

    def test_14_p14(self):
        """REQ-WS-000-201"""
        for reverse in (False,True):
            with tempfile.TemporaryDirectory() as root, mock.patch.object(self,'root',Path(root)):
                (self.root/w.REGISTER).parent.mkdir()
                shutil.copyfile(w.REGISTER,self.root/w.REGISTER)
                self.report_conflict(reverse)

    def report_conflict(self,reverse):
        ctx=self.history_fixture()
        r,folder,base,f=ctx
        pair=self.closed('A',base['evidence'])
        self.history_step(ctx,pair)
        one,two=self.twice(base),self.twice(base)
        two['events'][2]['reviewer']='other'
        if reverse:
            one,two=two,one
        self.assertEqual(self.history_step(ctx,one,two)['priority'],3)
        for row in (one,two):
            out=self.history_step(ctx,row)
            self.assertEqual(out['priority'],3)
            self.assertEqual(out['accepted']['A'],pair['events'])
        copies=sorted({r.digest(bytes.fromhex(o['submission_hex'])) for o in r.retained_reviews() if o['pending']})
        resolution=dict(id='A',position=2,selected=two['events'][2],editor=f['editor'],
                        date='2026-01-02',reason='Confirmed second report',copies=copies)
        file=self.root/'reconciliation.json'
        file.write_text(json.dumps([resolution]))
        with mock.patch.object(r,'SETTLEMENTS',file):
            self.assertEqual(r.assess(base,self.bind(dict(f,defects=[two])))['priority'],3)
            f['reviews'][1]['date']='2026-01-03'
            for change in (dict(copies=copies[:-1]),dict(selected=one['events'][2]),dict(editor='other')):
                with mock.patch.object(r,'settlements',return_value=[dict(resolution,**change)]):
                    self.assertEqual(r.assess(base,self.bind(dict(f,defects=[two])))['priority'],3)
            self.assertEqual(self.history_step(ctx,two)['priority'],4)

    def test_14_p15(self):
        """REQ-WS-000-196"""
        ctx=self.history_fixture()
        r,folder,base,f=ctx
        pair=self.closed('A',base['evidence'])
        self.history_step(ctx,pair)
        f['reviews'][1]['date']='2026-01-01'
        self.assertEqual(r.assess(base,self.bind(dict(f,defects=[pair])))['priority'],2)

    def test_14_p16(self):
        """REQ-WS-000-200"""
        r,folder,base,f=self.history_fixture()
        for code in (0x180b,0x180c,0x180d,0x180f):
            f['editor']='fixture-technical'+chr(code)
            for a in f['appointments']:
                a['editor']=f['editor']
            self.assertEqual(r.assess(base,self.bind(f))['priority'],2)
            self.assertFalse(w.person('A'+chr(code)))

    def test_14_p17(self):
        """REQ-WS-000-189"""
        from verification import record as r
        log=self.sanitiser_log()
        for bad in (log.split(b'\n',1)[1],log.replace(b'1/1',b'0/9')):
            self.assertFalse(r.check_status('sanitisers',0,0,bad))

    def test_14_p18(self):
        """REQ-WS-000-189"""
        from verification import record as r
        log=self.sanitiser_log()
        for bad in (log.replace(b'UBSan)\n\n',b'UBSan) skipped\n\n'),log.replace(b'exit=0',b'ABORTING\nexit=0')):
            self.assertFalse(r.check_status('sanitisers',0,0,bad))

    def test_14_p19(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        for value in (b'1e999',b'-1',b'0.5',b'9'*4400,b'9223372036854775808'):
            raw=b'{"n":'+value+b'}'
            obj,error=r.parse_submission(raw)
            self.assertEqual(error['category'],'number')
            out=r.assess(base,obj)
            out.update(submission_hex=raw.hex(),input_error=error)
            r.save_review(folder,out,raw)
            self.assertEqual(r.review_inventory(),r.inventory_files('reviews'))
        self.assertEqual(r.parse_submission(b'{"n":"\\ud800"}')[1]['category'],'surrogate')
        self.assertEqual(r.assess(base,f)['priority'],4)

    def test_14_p20(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        loc,row=self.passage()
        out=r.assess(base,dict(f,uncertain=[loc]))
        with self.assertRaisesRegex(ValueError,'location'):
            self.store_review(folder,dict(out,passage_keys=[],sources={}))
        self.store_review(folder,out)
        self.assertEqual(r.assess(base,f)['priority'],2)

    def test_14_p21(self):
        """REQ-WS-000-203"""
        r,folder,base,f=self.history_fixture()
        out=r.assess(base,{})
        out.update(submission_hex='7b7d',priority=4,eligible=True,basis=dict(review=True,defects=False))
        with self.assertRaisesRegex(ValueError,'decision result'):
            r.submission_object(out)

    def test_14_p22(self):
        """REQ-WS-000-190"""
        from verification import record as r
        text=Path('WS-000.md').read_text()
        new=text.replace('Name the person or component','Identify the person or component').replace('For each identifier, count','For each identifier, list')
        refs=['REQ-WS-000-160/2','REQ-WS-000-160/1']
        correction='\n\n'.join(next(line for line in new.splitlines() if line.startswith(k))
                               for k in ('For each identifier, list','Identify the person or component'))
        dec=dict(editor='fixture',resolution='corrected',correction=correction,previous_criteria=refs,criteria=refs,
                 source=r.digest(text.encode()),corrected=r.digest(new.encode()))
        with self.assertRaisesRegex(ValueError,'source order'):
            w.draft_resolution(text.encode(),new.encode(),dec)

    def test_15_f01(self):
        """REQ-WS-000-195"""
        plan=contracts.contract()
        data=self.proof_fixture('replay')
        for group in ('valid','counterexample','branch','single'):
            receipts=list(data['decision_replays'])
            receipts.remove(next(row for row in receipts if row['group']==group))
            with self.assertRaisesRegex(ValueError,'decision replay'):
                contracts.check_proofs(dict(data,decision_replays=receipts),plan)

    def changed_observation(self,name,old,new):
        import inspect
        source=inspect.getsource(getattr(self,name))
        self.assertIn(old,source)
        with self.assertRaisesRegex(ValueError,'review trial'):
            contracts.review_case(name,source.replace(old,new))
        with self.assertRaisesRegex(ValueError,'review inputs'):
            contracts.review_sequence(name,[])

    def test_15_f02(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_f06',"r.parse_submission('{\"é\":}'.encode())[1]['offset']", '6')

    def test_15_f03(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p05',"'Wb','lx'","'T','T'")

    def test_15_f04(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p11',"results[1]['discarded'],[event]","[],[]")

    def test_15_f05(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p12',"[len(p['events']) for p in result['pending']]","[5]")

    def test_15_f06(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p14','False,True','False,False')

    def test_15_f07(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p16','0x180c','0x180b')

    def test_15_f08(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p18','ABORTING','skipped')

    def test_15_f09(self):
        """REQ-WS-000-152"""
        self.changed_observation('test_14_p19',"b'1e999'","b'-1'")

    def test_15_f10(self):
        """REQ-WS-000-152"""
        data=self.proof_fixture('count')
        data['regressions']=float(data['regressions'])
        with self.assertRaisesRegex(ValueError,'regression count'):
            contracts.check_proofs(data,contracts.contract())
        self.bad_plan(lambda d:d['entries']['REQ-WS-000-193'].update(assertions=6.0),'assertion')

    def test_15_f11(self):
        """REQ-WS-000-199"""
        self.altered_proof(lambda p:p['REQ-WS-000-048'].update(arguments=dict(recorded='b',current='a')))

    def test_15_f12(self):
        """REQ-WS-000-195"""
        data=self.proof_fixture('fields')
        data['release_faults'][0]['extra']=True
        for field in ('extra','failed'):
            if field=='failed':
                del data['release_faults'][0]['extra'],data['release_faults'][0]['failed']
            with self.assertRaisesRegex(ValueError,'fault fields'):
                contracts.check_proofs(data,contracts.contract())

    def bad_plan(self,edit,error):
        data=contracts.contract()
        edit(data)
        (self.root/w.REGISTER).write_text(json.dumps(data))
        self.reject(error)

    def test_15_f13(self):
        """REQ-WS-000-194"""
        def rename(data):
            data['boundary_examples']['other']=data['boundary_examples'].pop('digits-63')
            data['limits']['digest_digits']['cases'][0]='other'
        self.bad_plan(rename,'boundary inventory')

    def test_15_f14(self):
        """REQ-WS-000-194"""
        self.bad_plan(lambda d:d['boundary_examples'].update(extra=dict(input=dict(digits=90),expected=True)),'boundary inventory')

    def test_15_f15(self):
        """REQ-WS-000-194"""
        self.bad_plan(lambda d:d['entries']['REQ-WS-000-193']['cases'][0]['input'].update(retired=0),'permanent case')

    def test_15_f16(self):
        """REQ-WS-000-199"""
        def change(data):
            indices=data['entries']['REQ-WS-000-193']['branch_queries']
            indices['retired=False']=indices['retired=True']
        self.bad_plan(change,'branch plan')

    def test_15_f17(self):
        """REQ-WS-000-199"""
        self.bad_plan(lambda d:d['entries']['REQ-WS-000-193'].update(main_start=0),'decision plan')

    def test_15_f18(self):
        """REQ-WS-000-199"""
        self.bad_plan(lambda d:d['search_plan'].pop(),'search plan')

    def test_15_f19(self):
        """REQ-WS-000-048"""
        self.edit('Allow 90 seconds','Allow 10 seconds',w.GUIDE)
        self.reject('guide limit')

    def test_15_p01(self):
        """REQ-WS-000-196"""
        from verification import standard,record
        import contextlib
        for folder in ('verification','models','tests','src','examples'):
            shutil.copytree(ROOT/folder,self.root/folder,dirs_exist_ok=True)
        for name in ('SPEC.md','CMakeLists.txt','Doxyfile','verify.sh','vanguard.toml','test_foundations.py','test_warspite.py'):
            shutil.copyfile(ROOT/name,self.root/name)
        with contextlib.chdir(self.root):
            path=Path('verification/reconciliation.json')
            path.unlink(missing_ok=True)
            self.assertIn('test_ws000.py',standard.audit(Path('.')))
            path.write_text('[]')
            self.assertIn('test_ws000.py',standard.audit(Path('.')))
            self.assertIn(str(path),record.snapshot())
            path.write_text('[{}]')
            self.assertEqual(record.settlements(),[])
            path.write_text('{')
            self.assertEqual(record.settlements(),[])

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

    def test_15_p02(self):
        """REQ-WS-000-201"""
        self.assertEqual(self.selection('third','2026-01-02'),{'fixture-technical','second','third'})

    def test_15_p03(self):
        """REQ-WS-000-200"""
        self.assertEqual(self.selection('second','0001-01-01'),{'fixture-technical','second'})
        from verification import record as r
        for day,expected in [('01',False),('02',True),('03',True),('04',False)]:
            self.assertIs(r.settlement_date('2026-01-'+day,'2026-01-01','2026-01-02','2026-01-03'),expected)

    def test_15_p04(self):
        """REQ-WS-000-198"""
        ctx=self.history_fixture()
        a,b=self.twice(ctx[2]),self.twice(ctx[2])
        for item in (a,b):
            item['events'][2]['date']='2026-01-01'
        b['events'][2]['reviewer']='other'
        submitted=self.history_step(ctx,a,b)
        result=self.history_step(ctx,self.closed('A',ctx[2]['evidence']))
        self.assertEqual({d['event']['reviewer'] for d in result['discarded']},{'fixture-technical','other'})
        for row in result['discarded']:
            self.assertEqual(row['copies'],[ctx[0].digest(json.dumps(submitted['review_record']).encode())])

    def test_15_p05(self):
        """REQ-WS-000-198"""
        ctx=self.history_fixture()
        row=self.twice(ctx[2])
        row['events'][2]['date']='2026-01-01'
        self.history_step(ctx,row)
        pair=self.closed('A',ctx[2]['evidence'])
        result=self.history_step(ctx,pair)
        self.assertEqual(len(result['discarded']),1)
        for item in (pair,self.twice(ctx[2]),self.twice(ctx[2])):
            self.assertEqual(self.history_step(ctx,item)['discarded'],result['discarded'])

    def test_15_p06(self):
        """REQ-WS-000-197"""
        def summary(role,version,**fields):
            return json.dumps(dict(type=role,document='WS-000',date='2026-01-02',version=version,**fields)).encode()
        release=summary('release','1.1',order=1)
        self.assertFalse(w.ordered_records(summary('assignment','1.1'),summary('release','1.1')))
        self.assertFalse(w.ordered_records(summary('assignment','1.1',order=2),release))
        for n in (0,True,1,1.5):
            self.assertFalse(w.ordered_records(summary('assignment','1.2',order=n),release))
        self.assertTrue(w.ordered_records(summary('assignment','1.2',order=2),release))

    def test_15_p07(self):
        """REQ-WS-000-190"""
        text=Path('WS-000.md').read_text()
        a,b,c=[text.index('## '+str(n)+'. ') for n in (3,4,5)]
        old=text[:a]+text[b:c]+text[a:b]+text[c:]
        new=text.replace('Name the person or component','Identify the person or component')
        correction=next(line for line in new.splitlines() if line.startswith('Identify the person or component'))
        refs=['REQ-WS-000-160/1','REQ-WS-000-128/3']
        decision=dict(editor='fixture',resolution='corrected',correction=correction,previous_criteria=refs,
                      criteria=refs,source=w.hashlib.sha256(old.encode()).hexdigest(),corrected=w.hashlib.sha256(new.encode()).hexdigest())
        with self.assertRaisesRegex(ValueError,'source order'):
            w.draft_resolution(old.encode(),new.encode(),decision)

    def test_15_p08(self):
        """REQ-WS-000-203"""
        r,_,base,f=self.history_fixture()
        pair=self.closed('A',base['evidence'])
        out=r.assess(base,self.bind(dict(f,defects=[pair])))
        out.update(submission_hex=json.dumps(out['review_record']).encode().hex())
        for events in ({},dict(out['accepted'],B=pair['events'])):
            bad=dict(out,accepted=events)
            bad['basis_digest']=r.basis_digest(bad)
            with self.assertRaisesRegex(ValueError,'accepted extension'):
                r.submission_object(bad)
        bad=dict(out,priority=2,eligible=False,basis=dict(review=False,defects=False))
        bad['basis_digest']=r.basis_digest(bad)
        with self.assertRaisesRegex(ValueError,'decision result'):
            r.submission_object(bad)

    def test_15_p09(self):
        """REQ-WS-000-203"""
        r,_,base,_=self.history_fixture()
        out=r.assess(base,{})
        out.update(submission_hex='7b7d',eligible=True,priority=4,basis=dict(review=True,defects=False))
        for version in (1,None,5,True,2,3,4.0):
            with self.assertRaisesRegex(ValueError,'inventory version'):
                r.submission_object(dict(out,inventory_version=version))

    def contradictory_output(self,*errors):
        from verification import record as r
        log=self.sanitiser_log()
        self.assertTrue(r.check_status('sanitisers',0,0,log))
        for diagnostic in errors:
            self.assertFalse(r.check_status('sanitisers',0,0,log.replace(b'exit=0',diagnostic+b'\nexit=0')))

    def test_15_p10(self):
        """REQ-WS-000-189"""
        self.contradictory_output(b'Segmentation fault',b'Killed',b'FAILURE')

    def test_15_p11(self):
        """REQ-WS-000-189"""
        self.contradictory_output(b'AddressSanitizer: fatal signal',b'Sanitizer: CHECK failed',  # uk-compat Exact diagnostic from the tool
                                  b'==1==LeakSanitizer: detected memory leaks')

    def instruction_decision(self,quote):
        r,_,base,f=self.history_fixture()
        source=Path('WS-000.md').read_bytes()
        start=source.index(quote.encode())
        end=start+len(quote.encode())
        loc=f'WS-000.md@{start}-{end}'
        for kind,rule,status in [('description','6.3',2),('instruction','5.1',4)]:
            row=dict(source='WS-000.md',start=start,end=end,digest=r.digest(source),quote=quote,type=kind,
                     rule=rule,words=w.words(quote),reason='Fixture sentence',decision='approve',inner=[])
            record=dict(f,uncertain=[loc],language_decisions={loc:row})
            record['reviews'][0]['passages']=w.language_digest([loc],{loc:row})
            self.assertEqual(r.assess(base,record)['priority'],status)

    def test_15_p12(self):
        """REQ-WS-000-157"""
        self.instruction_decision('Calculate each digest from the bytes of the file.')

    def test_15_p13(self):
        """REQ-WS-000-157"""
        self.instruction_decision('Until that decision, use the shorter limit.')

    def test_15_p14(self):
        """REQ-WS-000-157"""
        self.instruction_decision('Copy the initial bytes before a new evaluation.')

    def test_15_p15(self):
        """REQ-WS-000-157"""
        self.instruction_decision('Treat `Include` at the start of an instruction as a command.')

    def test_15_p16(self):
        """REQ-WS-000-157"""
        self.instruction_decision('On storage and retrieval, derive each location from the original submission.')

    def test_15_p17(self):
        """REQ-WS-000-160"""
        with self.assertRaisesRegex(ValueError,'independent actions'):
            self.sentence_pair('The editor shall record the result,then erase it.')

    def test_15_p18(self):
        """REQ-WS-000-161"""
        for label in ('ID 2','REQ 2','ABC 12'):
            self.assertIsNone(w.prose('Use the key ('+label+'). '+'Keep it. '*5))

    def test_15_p19(self):
        """REQ-WS-000-161"""
        for word in ('(calculate)','“Calculate”','(record)'):
            with self.assertRaisesRegex(ValueError,'paragraph length'):
                w.prose('Use the key '+word+'. '+'Keep it. '*5)

    def test_15_p20(self):
        """REQ-WS-000-161"""
        for unit in ('l','m·s⁻¹','m/s²','kPa','mL'):
            self.assertEqual(w.words('Use 5 '+unit+'.'),2)
        for unit in ('mmin','kd'):
            self.assertEqual(w.words('Use 5 '+unit+'.'),3)
            with self.assertRaisesRegex(ValueError,'unit review'):
                w.prose('Use 5 '+unit+'.')

    def test_15_p21(self):
        """REQ-WS-000-202"""
        from verification import record as r
        for token in ('-0','-1','9223372036854775808','0','1','9223372036854775807'):
            raw=('{"n":'+token+'}').encode()
            obj,error=r.parse_submission(raw)
            if token.startswith('-') or int(token)>2**63-1:
                self.assertEqual(error['category'],'number')
            else:
                self.assertEqual(obj,{'n':int(token)})
        _,folder,base,f=self.history_fixture()
        obj,error=r.parse_submission(b'{"n":-0}')
        result=r.assess(base,obj)
        result.update(input_error=error,submission_hex=b'{"n":-0}'.hex())
        r.save_review(folder,result,b'{"n":-0}')
        self.assertEqual(r.assess(base,f)['priority'],4)
        with mock.patch.object(Path,'read_bytes',side_effect=OSError('second read')):
            with self.assertRaisesRegex(OSError,'compiler WS-000.md.*second read'):
                contracts.launch_values(['compiler','WS-000.md'],('file',b'a'),None)

    def test_15_p22(self):
        """REQ-WS-000-193"""
        def change(data):
            data['entries']['REQ-WS-000-048'].update(reason='X',retention_basis='X')
        self.bad_plan(change,'retention')
