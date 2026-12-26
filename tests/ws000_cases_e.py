"""WS-000 regression test mixin module."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from verification import contracts, ws000 as w

ROOT = Path(__file__).resolve().parents[1]


class CasesE:
    """Regression test cases split from test_ws000 for file size compliance."""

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
        for folder in ('history','verification','models','tests','src','examples','docs/assets','.github','docker','benchmarks'):
            shutil.copytree(ROOT/folder,self.root/folder,dirs_exist_ok=True)
        for name in ('LICENSE','SPEC.md','WS-001.md','WS-002.md','CMakeLists.txt','Doxyfile','verify.sh','vanguard.toml','test_foundations.py','test_warspite.py','test_benchmarks.py'):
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

