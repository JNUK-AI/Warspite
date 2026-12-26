"""WS-000 regression test mixin module."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from verification import contracts, ws000 as w

ROOT = Path(__file__).resolve().parents[1]


class CasesC:
    """Regression test cases split from test_ws000 for file size compliance."""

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
        self.assertFalse(r.check_status('format',0,0,b'WebKit format check passed (18 files).'))
        self.assertFalse(r.check_status('format',0,0,b'WebKit format check passed (21 files).'))
        self.assertTrue(r.check_status('format',0,0,b'WebKit format check passed (22 files).'))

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

