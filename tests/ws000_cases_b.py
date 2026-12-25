"""WS-000 regression test mixin module."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from verification import contracts, ws000 as w

ROOT = Path(__file__).resolve().parents[1]


class CasesB:
    """Regression test cases split from test_ws000 for file size compliance."""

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

