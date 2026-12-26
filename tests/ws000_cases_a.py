"""WS-000 regression test mixin module."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from verification import contracts, ws000 as w

ROOT = Path(__file__).resolve().parents[1]


class CasesA:
    """Regression test cases split from test_ws000 for file size compliance."""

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
            shutil.copytree(ROOT/'benchmarks','benchmarks')
            for filename in ('SPEC.md', 'WS-001.md', 'WS-002.md', 'CMakeLists.txt', 'Doxyfile', 'vanguard.toml',
                             'verify.sh', 'test_foundations.py', 'test_warspite.py', 'test_benchmarks.py'):
                shutil.copyfile(ROOT / filename, filename)
            run = '1'*32
            results=self.proof_fixture(run)
            data,logdir=self.stage_fixture(run,results)
            self.check_saved_stages(data,logdir)
            keys,reviews=self.check_publication(data,logdir)
            self.check_priorities(data,keys,reviews)
            self.check_resubmission(keys,self.review_fixture(reviews))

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

