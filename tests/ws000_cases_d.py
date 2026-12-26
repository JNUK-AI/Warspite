"""WS-000 regression test mixin module."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from verification import contracts, ws000 as w

ROOT = Path(__file__).resolve().parents[1]


class CasesD:
    """Regression test cases split from test_ws000 for file size compliance."""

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
        current=b'Host test coverage passed: lines 4734/4978 (95.1%), functions 314/314 (100.0%), branches 6694/11681 (57.3%).'
        self.assertTrue(record.check_status('coverage',0,0,current))
        previous=b'Host test coverage passed: lines 4718/4951 (95.3%), functions 311/311 (100.0%), branches 6676/11627 (57.4%).'
        self.assertFalse(record.check_status('coverage',0,0,previous))
        stale=b'Host test coverage passed: lines 4718/4843 (97.4%), functions 311/311 (100.0%), branches 6676/11627 (57.4%).'
        self.assertFalse(record.check_status('coverage',0,0,stale))

    def test_12_p07(self):
        """REQ-WS-000-189"""
        from verification import record
        log=b'Doxygen check passed: 1 HTML files, 1 XML files generated, 1 declarations 100% documented.'
        self.assertFalse(record.check_status('doxygen',0,0,log))
        stale=b'Doxygen check passed: 135 HTML files, 47 XML files generated, 403 declarations 100% documented.'
        self.assertFalse(record.check_status('doxygen',0,0,stale))
        previous=b'Doxygen check passed: 135 HTML files, 47 XML files generated, 416 declarations 100% documented.'
        self.assertFalse(record.check_status('doxygen',0,0,previous))
        current=b'Doxygen check passed: 137 HTML files, 48 XML files generated, 421 declarations 100% documented.'
        self.assertTrue(record.check_status('doxygen',0,0,current))

    def test_12_p08(self):
        """REQ-WS-000-189"""
        from verification import record
        log=b'[PASS] run warspite_host (ASan+UBSan)\n-runs=5000 -max_len=512\nDone 5000 runs in 0 second(s)\nexit=0\n'
        self.assertFalse(record.check_status('sanitisers',0,0,log))
        passes=b'\n'.join([
            b'[PASS] Sanitiser test suites completeness verified (1/1 files)',
            b'[PASS] Fuzz targets completeness verified (1/1 files)',
            b'[PASS] Stateful differential fuzz policy verified (1 target(s), min_runs=5000)',
            b'[PASS] build warspite_fuzz (libFuzzer+ASan+UBSan)',
            b'[PASS] run warspite_fuzz (-runs=5000 -max_len=512 -seed=9 -timeout=5)',
            b'[PASS] build warspite_host (ASan+UBSan)',
            b'[PASS] run warspite_host (ASan+UBSan)'
        ])
        options=b'-runs=5000 -max_len=512 -seed=9 -timeout=5'
        current=(passes+b'\n\nbuild/warspite_fuzz '+options+
                 b'\nINFO: Seed: 9\nDone 5000 runs in 0 second(s)\nexit=0\n')
        self.assertTrue(record.check_status('sanitisers',0,0,current))
        policy=b'[PASS] Stateful differential fuzz policy verified (1 target(s), min_runs=5000)\n'
        self.assertFalse(record.check_status('sanitisers',0,0,current.replace(policy,b'')))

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

