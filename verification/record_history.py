"""WS-000 review history, settlements, audit copies and publication."""
import fcntl
import json
import os
import re
import stat
import sys
import uuid
from pathlib import Path

from verification import contracts, ws000 as rules
from verification.ws000 import audit_draft, decode_record, priority, reviewed


def _r():
    from verification import record
    return record


def complete_run(folder,data,full):
    # REQ-WS-000-189. Archive diagnostics even on a separate check failure.
    inputs = data['inputs']
    if full:
        contracts.check_tools(contracts.contract()['tools'], data['versions'])
        data['compilations'] = _r().compilations()
        data['independent'] = _r().independent_results(folder,inputs)
        if _r().snapshot()!=inputs:
            raise SystemExit('inputs changed during independent checks')
    (folder / 'proofs.json').write_bytes(_r().proofs.read_bytes())
    (folder / 'WS-000.md').write_bytes(Path('WS-000.md').read_bytes())
    (folder / 'evidence.json').write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    _r().write_receipt(folder,data)
    if full and not _r().valid_run(data):
        raise SystemExit('incomplete run evidence')
    _r().report.write_bytes((folder / 'evidence.json').read_bytes())
    evaluate()
    if full and not _r().read_object(_r().decision)['complete']:
        raise SystemExit('incomplete automatic checks')

def read_object(path):
    data = decode_record(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError('expected an object')
    return data


def review_inventory():
    path = _r().logs/'review-index.json'
    check_copy_path(path)
    if path.exists():
        return _r().read_object(path)
    # Only the empty, pre-inventory review records from earlier issues can migrate.
    initial = {}
    for file in _r().logs.glob('*/reviews/*.json'):
        row = _r().read_object(file)
        if row.get('inventory_version') or row['review_record'].get('defects') or row['review_record'].get('reviews'):
            raise ValueError('missing review inventory')
        initial[str(file.relative_to(_r().logs))] = _r().digest(file.read_bytes())
    return initial


def inventory_files(area):
    files = {}
    for folder in _r().logs.glob('*/'+area):
        if folder.is_symlink() or not folder.is_dir() or folder.parent.is_symlink():
            raise ValueError('incorrect audit directory')
        for path in folder.iterdir():
            if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1 or not re.fullmatch('[0-9a-f]{64}[.]json',path.name):
                raise ValueError('unexpected audit entry')
            files[str(path.relative_to(_r().logs))] = _r().digest(path.read_bytes())
    return files


def indexed_reviews(area):
    recovery = _r().logs/'recovery-index.json'
    check_copy_path(recovery)
    expected = review_inventory() if area=='reviews' else (_r().read_object(recovery) if recovery.exists() else {})
    actual = inventory_files(area)
    if not rules.audit(len(expected),len(actual),int(actual!=expected)):
        raise ValueError('review inventory mismatch')
    for name in sorted(expected):
        path = _r().logs/name
        outcome = _r().read_object(path)
        if _r().signature(outcome) != path.stem:
            raise ValueError('modified history')
        checked_copy(outcome,archived=True)
        yield outcome


def retained_reviews():
    yield from indexed_reviews('reviews')
    yield from indexed_reviews('recovery')


def recovery_openings(known,outcome):
    """A recovery copy cannot supply closure authority. Keep reports pending."""
    rows = outcome['review_record'].get('defects',[])
    if not isinstance(rows,list):
        return
    for row in rows:
        if not isinstance(row,dict) or not rules.person(row.get('id')):
            continue
        recover_sequence(known.setdefault(row['id'],[]),row)


def recover_sequence(prior,row):
    events = row.get('events')
    if not isinstance(events,list):
        return
    for i,event in enumerate(events):
        if i%2 or not isinstance(event,dict) or event.get('status') not in ('open','reopened'):
            continue
        if i<len(prior) and prior[i]==event:
            continue
        if i>len(prior):
            # An intervening closure needs a new decision. Keep the later report in recovery.
            continue
        if i<len(prior):
            raise ValueError('unresolved recovery sequence')
        prefix = dict(id=row['id'],events=events[:i+1])
        if not rules.valid_events(prefix,None,None,prior,(rules.date.min,rules.date.max)):
            raise ValueError('incorrect recovery prefix')
        prior.append(event)
def defect_history():
    """Only validated prefixes advance the history. Retain identifiers even after refusal."""
    known = {}
    for outcome in indexed_reviews('reviews'):
        for key, events in outcome.get('accepted',{}).items():
            prior = known.setdefault(key,[])
            common = min(len(prior),len(events))
            if prior[:common] != events[:common]:
                raise ValueError('inconsistent accepted events')
            if len(events) > len(prior):
                known[key] = events
        if 'accepted' not in outcome and outcome['review_record'].get('defects'):
            raise ValueError('earlier history requires review')
    for outcome in indexed_reviews('recovery'):
        recovery_openings(known,outcome)
    return known


def recovery_reports():
    for outcome in indexed_reviews('recovery'):
        rows = outcome.get('review_record',{}).get('defects',[])
        for row in rows if isinstance(rows,list) else []:
            if isinstance(row,dict) and isinstance(row.get('events'),list):
                yield row


def pending_reports():
    # REQ-WS-000-201. Preserve a valid reopening even if the closure before it
    # still needs a separate decision. An edit cannot replace an accepted prefix.
    for key,pos,events in valid_reports(list(recovery_reports())):
        yield dict(id=key,events=events[:pos+1])
    for outcome in indexed_reviews('reviews'):
        rows=outcome.get('pending',{})
        if isinstance(rows,dict):
            for key,events in rows.items():
                yield dict(id=key,events=events)
        else:
            yield from rows


def report_prefix(events,position):
    event=events[position]
    if not isinstance(event,dict) or set(event)!={'status','reviewer','date'}:
        return False
    rules.calendar_date(event['date'])
    return event['status']==('reopened' if position else 'open') and rules.person(event['reviewer'])


def event_rows(rows):
    if isinstance(rows,list):
        for row in rows:
            if isinstance(row,dict) and isinstance(row.get('events'),list):
                yield row


def valid_reports(rows,accepted=None):
    """REQ-WS-000-201. A closure cannot change the identity of a report."""
    for row in event_rows(rows):
        events,key=row['events'],row.get('id')
        if not rules.person(key):
            continue
        prefix=(accepted or {}).get(key,[])
        events=prefix+events[len(prefix):]
        for pos in range(len(prefix)+len(prefix)%2,len(events),2):
            try:
                if report_prefix(events,pos):
                    yield key,pos,events
            except (ValueError,TypeError,KeyError):
                continue


SETTLEMENTS=Path('verification/reconciliation.json')


def settlements():
    # REQ-WS-000-201. The evidence includes the file before a technical decision.
    fields={'id','position','selected','copies','date','editor','reason'}
    try:
        check_copy_path(_r().SETTLEMENTS)
        rows=decode_record(_r().SETTLEMENTS.read_bytes())
        if not isinstance(rows,list) or any(not isinstance(row,dict) or set(row)!=fields for row in rows):
            return []
        return rows
    except (OSError,ValueError,TypeError):
        return []


def settlement_date(day,appointment,latest,approval):
    return max(map(rules.calendar_date,[appointment,latest]))<=rules.calendar_date(day)<=rules.calendar_date(approval)


def previous_reports(known):
    for row in pending_reports():
        events=row['events']
        key=row['id']
        if len(events)>len(known.get(key,[])) and len(events)%2:
            yield key,len(events)-1,events


def conflicting_inputs(key,pos,choices):
    copies,decisions,members=set(),set(),set()
    for outcome in _r().retained_reviews():
        record=outcome['review_record']
        for name,index,events in valid_reports(record.get('defects')):
            token=_r().signature(events[index])
            if (name,index)==(key,pos) and token in choices:
                copies.add(_r().digest(bytes.fromhex(outcome['submission_hex'])))
                decisions.add(outcome.get('decision_refs',{}).get('technical'))
                members.add(token)
    return sorted(copies),decisions,members


def selected_report(out,key,pos,choices):
    # REQ-WS-000-201. The current proposal has no vote in the earlier set.
    accepted=out['accepted'].get(key,[])
    technical=out.get('decision_refs',{}).get('technical')
    copies,prior,members=conflicting_inputs(key,pos,choices)
    if not technical or technical in prior or len(accepted)<=pos+1:
        return None
    if len(members)<2 or members!=set(choices) or _r().signature(accepted[pos]) not in members:
        return None
    return dict(id=key,position=pos,copies=copies,selected=accepted[pos],editor=out['review_record']['editor'])


def settlement(out,key,pos,choices):
    record=out['review_record']
    rows=[r for r in _r().settlements() if (r['id'],r['position'])==(key,pos)]
    if len(rows)!=1:
        return False
    expected=selected_report(out,key,pos,choices)
    if not expected:
        return False
    row=rows[0]
    decision=next(r for r in record['reviews'] if r['role']=='technical')
    appointment=next(a for a in record['appointments'] if a['role']=='technical')
    latest=max(events[pos]['date'] for events in choices.values())
    try:
        expected.update(reason=row['reason'],date=row['date'])
        if (_r().signature(expected)!=_r().signature(row) or not rules.person(row['reason'])
                or not settlement_date(row['date'],appointment['date'],latest,decision['date'])):
            return False
    except (KeyError,ValueError,TypeError):
        return False
    out['settled'].append(row)
    return True


def previous_dispositions():
    result={}
    for old in indexed_reviews('reviews'):
        for item in old.get('discarded',[]):
            if 'event' in item:
                token=(item['id'],item['position'],_r().signature(item['event']))
                saved=result.setdefault(token,dict(item,copies=[]))
                saved['copies']=sorted(set(saved['copies']+item['copies']))
    return result


def discard_early(out,groups,current,raw):
    # REQ-WS-000-198. Keep the original copy references after a later repair.
    discarded=previous_dispositions()
    for (key,pos),choices in sorted(groups.items()):
        prefix=out['accepted'].get(key,out['prior'].get(key,[]))[:pos]
        for token,events in list(choices.items()):
            if prefix and events[pos]['date']<prefix[-1]['date']:
                copies,_,_=conflicting_inputs(key,pos,{token})
                if (key,pos,token) in current:
                    copies.append(_r().digest(raw))
                discarded[key,pos,token]=dict(id=key,position=pos,event=events[pos],
                    copies=sorted(set(copies)),reason='before closure')
                del choices[token]
    out['discarded']=[discarded[k] for k in sorted(discarded)]


def report_state(out,known,raw):
    rows=out['review_record'].get('defects')
    groups={}
    for key,pos,events in previous_reports(known):
        groups.setdefault((key,pos),{})[_r().signature(events[pos])]=events
    current=set()
    for key,pos,events in valid_reports(rows,known):
        token=_r().signature(events[pos])
        groups.setdefault((key,pos),{})[token]=events
        current.add((key,pos,token))
    discard_early(out,groups,current,raw)
    for (key,pos),choices in sorted(groups.items()):
        accepted=out['accepted'].get(key,known.get(key,[]))
        if len(choices)>1 and not settlement(out,key,pos,choices):
            out['accepted'][key]=known.get(key,[])
            accepted=out['accepted'][key]
        if pos>=len(accepted):
            for events in choices.values():
                out['pending'].append(dict(id=key,events=accepted+events[len(accepted):pos+1]))


def approval_dates(records,known):
    cutoff=min(r['date'] for r in records['reviews'])
    return all(event['date']<=cutoff for events in known.values() for event in events[1::2])


def closure_authority(record,baseline,end):
    if end % 2:
        return None, rules.date.min, rules.date.max
    if not rules.authorised(record) or not rules.decision_fields(record) or not rules.valid_duties(record) or not rules.bound_events(record):
        raise ValueError('missing closure authority')
    technical, = [r for r in record['reviews'] if r['role']=='technical']
    appointment, = [a for a in record['appointments'] if a['role']=='technical']
    if (technical['decision']!='approve' or technical['text']!=baseline['text']
            or technical['evidence']!=baseline['evidence']
            or technical['duties']!=rules.duty_digest(record['duties'])):
        raise ValueError('wrong closure approval')
    cutoff = min(rules.calendar_date(d['date']) for d in record['reviews'])
    return technical['name'],rules.calendar_date(appointment['date']),cutoff


def extension_limit(prior,events):
    # A decision for several new closures cannot be replayed as separate approvals.
    if len(events)//2-len(prior)//2>1:
        return len(prior)+1+(1-len(prior)%2)
    return len(events)+1


def extensions(baseline,record,known):
    accepted = {}
    rows = record.get('defects')
    if not isinstance(rows,list):
        return accepted
    for row in rows:
        if not isinstance(row,dict) or not rules.person(row.get('id')):
            continue
        key = row['id']
        prior = known.get(key,[])
        accepted[key] = prior
        if (set(row) != {'id','events'} or not isinstance(row['events'],list)
                or sum(isinstance(d,dict) and d.get('id')==key for d in rows)!=1):
            continue
        stop = extension_limit(prior,row['events'])
        for end in range(len(prior)+1,stop):
            prefix = dict(id=key,events=row['events'][:end])
            try:
                reviewer,start,stop = closure_authority(record,baseline,end)
                if not rules.valid_events(prefix,reviewer,baseline['evidence'],accepted[key],(start,stop)):
                    break
                accepted[key] = prefix['events']
            except (KeyError,TypeError,ValueError,AttributeError):
                break
    return accepted


def locations(record):
    """Derive identities from the source even when the report has no decision."""
    rows = record.get('language_decisions')
    names = record.get('uncertain')
    names = names if isinstance(names,list) else []
    sources = {}
    for loc in [*names,*(rows if isinstance(rows,dict) else {})]:
        if not isinstance(loc,str):
            continue
        try:
            source,span = loc.rsplit('@',1)
            start,end = map(int,span.split('-'))
            filename = 'WS-000.md' if source.startswith('REQ-WS-000-') else source
            if filename not in ('WS-000.md',rules.MODEL,rules.TRACES,'verification/WS-000.md'):
                continue
            checksum = _r().digest(Path(filename).read_bytes())
            row = dict(source=source,digest=checksum,start=start,end=end)
            if rules.passage_bytes(loc,row).strip():
                sources[checksum+':'+loc] = filename
        except (OSError,KeyError,TypeError,ValueError,AttributeError,IndexError):
            continue
    return sources


def resolved(records,sources):
    required = {}
    for prior in _r().retained_reviews():
        for key in prior.get('passage_keys',[]):
            required[key] = prior['sources'][key]
    covered = set(sources)
    for key,filename in sources.items():
        row = records['language_decisions'][key.split(':',1)[1]]
        links = row.get('previous',[])
        if not isinstance(links,list):
            return False
        for previous in links:
            if not valid_move(previous,key,filename,required,row):
                return False
            covered.add(previous)
    return required.keys() <= covered


def valid_move(previous,key,filename,required,row):
    if not isinstance(previous,str) or required.get(previous)!=filename:
        return False
    checksum = previous.split(':',1)[0]
    if checksum==key.split(':',1)[0] or not rules.meaningful(row.get('reason')):
        return False
    copies = list(_r().logs.glob('*/inputs/'+filename))
    if filename=='WS-000.md':
        copies.append(Path(rules.PREVIOUS))
    return any(path.is_file() and _r().digest(path.read_bytes())==checksum for path in copies)


def assess(baseline,records):
    return assess_state(baseline,records)


def assess_state(baseline,records,raw=None):
    sources = locations(records)
    outcome = dict(**baseline,eligible=False,priority=2,review_record=records,
                   accepted={},passage_keys=sorted(sources),sources=sources,inventory_version=4,pending=[],discarded=[],settled=[])
    approved = reviewed(baseline,records,approvals_only=True)
    complete = False
    defects = False
    try:
        if approved:
            outcome['appointment_refs'] = {a['role']:rules.appointment_ref(a) for a in records['appointments']}
            outcome['decision_refs'] = {d['role']:rules.duty_digest(d) for d in records['reviews']}
        known = defect_history()
        outcome['prior'] = known
        outcome['accepted'] = extensions(baseline,records,known)
        report_state(outcome,known,raw if raw is not None else json.dumps(records).encode())
        complete = approved and approval_dates(records,known) and resolved(records,sources)
        if complete:
            defects = not reviewed(baseline,records,known) or bool(outcome['pending'])
    except (OSError,KeyError,ValueError,TypeError,AttributeError):
        complete,defects = approved,True
        outcome['damaged'] = True
        outcome.update(accepted={},pending=[],discarded=[],settled=[])
    outcome['basis']=dict(review=complete,defects=defects)
    outcome['basis_digest']=basis_digest(outcome)
    outcome['priority']=priority(False,not complete,defects)
    outcome['eligible']=outcome['priority']==4
    return outcome


def atomic_copy(path,payload):
    temporary = path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_bytes(payload)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def review_number(token):
    if not token.isdecimal() or len(token)>19 or int(token)>9223372036854775807:
        raise ValueError('number')
    return int(token)


def basis_digest(out):
    fields=('passed','text','evidence','review_record','basis','prior','pending','damaged','sources',
            'appointment_refs','decision_refs','settled','discarded')
    if out.get('inventory_version')==4:
        fields+=('accepted','passage_keys','inventory_version')
    return _r().signature({field:out.get(field) for field in fields})


def parse_submission(raw):
    """REQ-WS-000-203. Report positions in bytes when the decoder supplies a position."""
    if raw is None:
        return {},dict(category='read',offset=None)
    try:
        decoded=json.loads(raw.decode(),object_pairs_hook=rules.unique_fields,parse_constant=rules.reject_constant,
                           parse_float=review_number,parse_int=review_number)
        json.dumps(decoded,ensure_ascii=False).encode()
    except UnicodeEncodeError:
        return {},dict(category='surrogate',offset=None)
    except UnicodeDecodeError as exc:
        return {},dict(category='encoding',offset=exc.start)
    except json.JSONDecodeError as exc:
        return {},dict(category='syntax',offset=len(exc.doc[:exc.pos].encode()))
    except ValueError as exc:
        category='duplicate' if str(exc).startswith('duplicate field') else 'syntax'
        return {},dict(category='number' if str(exc)=='number' else category,offset=None)
    if not isinstance(decoded,dict):
        return {},dict(category='type',offset=None)
    return decoded,None


def stored_decision(outcome):
    """REQ-WS-000-203. Check the recorded decision before use of the history."""
    basis=outcome['basis']
    allowed=basis['review'] and not outcome.get('editor_blocked',False)
    result=priority(False,not allowed,basis['defects'])
    if type(outcome['priority']) is not int or outcome['priority']!=result or outcome['eligible'] is not (result==4):
        raise ValueError('incorrect decision result')


def decision_inputs(outcome,decoded):
    if outcome['text']==_r().digest(Path('WS-000.md').read_bytes()):
        sources=locations(decoded)
        if sources!=outcome['sources'] or sorted(sources)!=outcome['passage_keys']:
            raise ValueError('incorrect location')
    if outcome['basis_digest']!=basis_digest(outcome):
        if outcome.get('accepted') and not decoded.get('defects'):
            raise ValueError('incorrect accepted extension')
        raise ValueError('incorrect decision result')
    if outcome['basis']['review'] and not rules.eligible(outcome,decoded.get('reviews',[]),[]):
        raise ValueError('incorrect decision result')


def submission_object(outcome):
    # A standalone object has no trusted inventory. Rebuild from the earlier state.
    checked_copy(outcome)
    repeat_decision(outcome)


def check_format(outcome,archived):
    version=outcome.get('inventory_version')
    if archived and ('inventory_version' not in outcome or (type(version) is int and version==1)) and not any(outcome['review_record'].values()) and outcome['priority']==2 and not outcome['eligible']:
        return False
    if type(version) is not int or version not in ((2,3,4) if archived else (4,)):
        raise ValueError('incorrect inventory version')
    return True


def checked_copy(outcome,archived=False):
    current=check_format(outcome,archived)
    if 'submission_hex' not in outcome and not current:
        return
    raw=bytes.fromhex(outcome['submission_hex']) if 'submission_hex' in outcome else None
    decoded,error=parse_submission(raw)
    if current:
        stored_decision(outcome)
    if current and error!=outcome.get('input_error'):
        raise ValueError('missing submission or incorrect input error')
    if error and (outcome['priority']!=2 or outcome['eligible']):
        raise ValueError('incorrect submission object')
    if _r().signature(decoded)!=_r().signature(outcome['review_record']):
        raise ValueError('incorrect submission object')
    if outcome.get('inventory_version') in (3,4):
        decision_inputs(outcome,decoded)


def verify_outcome(outcome,submission):
    """REQ-WS-000-203. Repeat the decision under the same inventory lock."""
    if outcome.get('inventory_version')!=4 or (submission is None and 'input_error' not in outcome):
        raise ValueError('missing submission')
    if outcome.get('submission_hex')!=(None if submission is None else submission.hex()):
        raise ValueError('incorrect submission bytes')
    submission_object(outcome)


def repeat_decision(outcome):
    base={k:outcome[k] for k in ('passed','text','evidence')}
    raw=bytes.fromhex(outcome['submission_hex']) if 'submission_hex' in outcome else None
    expected=assess_state(base,outcome['review_record'],raw)
    if outcome.get('editor_blocked'):
        expected.update(priority=2,eligible=False)
    for field in ('accepted','prior','pending','damaged','discarded','settled'):
        if _r().signature(outcome.get(field))!=_r().signature(expected.get(field)):
            raise ValueError('incorrect accepted extension')
    for field in ('eligible','priority','basis','appointment_refs','decision_refs'):
        if _r().signature(outcome.get(field))!=_r().signature(expected.get(field)):
            raise ValueError('incorrect decision result')


def compare_submission(path,submission):
    if submission is not None and _r().read_object(path).get('submission_hex')!=submission.hex():
        raise ValueError('incorrect submission bytes')
    checked_copy(_r().read_object(path))


def check_copy_path(path):
    """REQ-WS-000-203. Refuse aliases before writing or restoring a copy."""
    if any(parent.is_symlink() for parent in path.parents):
        raise ValueError("unexpected audit entry")
    if path.is_symlink() or (path.exists() and path.stat().st_nlink!=1):
        raise ValueError('unexpected audit entry')


def save_review(folder,outcome,submission=None):
    history = folder/('recovery' if outcome.get('damaged') else 'reviews')
    if history.is_symlink() or folder.is_symlink():
        raise ValueError('unexpected audit entry')
    history.mkdir(exist_ok=True)
    target = history/(_r().signature(outcome)+'.json')
    raw = (json.dumps(outcome,indent=2,sort_keys=True)+'\n').encode()
    index = _r().logs/('recovery-index.json' if outcome.get('damaged') else 'review-index.json')
    check_copy_path(index)
    inventory = _r().read_object(index) if index.exists() else ({} if outcome.get('damaged') else review_inventory())
    name = str(target.relative_to(_r().logs))
    check_copy_path(target)
    if target.exists():
        compare_submission(target,submission)
        if _r().digest(target.read_bytes())!=inventory.get(name):
            raise ValueError('modified history')
        return
    if name in inventory:
        raise ValueError('missing history')
    verify_outcome(outcome,submission)
    inventory[name] = _r().digest(raw)
    if submission is not None and outcome.get('submission_hex')!=submission.hex():
        raise ValueError('incorrect submission bytes')
    checked_copy(outcome)
    _r().atomic_copy(target,raw)
    compare_submission(target,submission)
    _r().atomic_copy(index,json.dumps(inventory,sort_keys=True).encode())


def repair_copy(folder,outcome):
    """Compare an interrupted write with an independently retained outcome before repair."""
    area = 'recovery' if outcome.get('damaged') else 'reviews'
    path = folder/area/(_r().signature(outcome)+'.json')
    check_copy_path(path)
    raw = (json.dumps(outcome,indent=2,sort_keys=True)+'\n').encode()
    if path.read_bytes()!=raw:
        raise ValueError('incorrect repair copy')
    index = _r().logs/('recovery-index.json' if area=='recovery' else 'review-index.json')
    check_copy_path(index)
    inventory = _r().read_object(index) if index.exists() else {}
    name = str(path.relative_to(_r().logs))
    actual = inventory_files(area)
    inventory.setdefault(name,_r().digest(raw))
    if inventory!=actual:
        raise ValueError('incomplete repair')
    _r().atomic_copy(index,json.dumps(inventory,sort_keys=True).encode())


def publish(payload):
    temporary = _r().decision.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_text(payload)
        temporary.replace(_r().decision)
    finally:
        temporary.unlink(missing_ok=True)


def baseline_matches(data,current):
    return (current == data['inputs']
            and re.fullmatch('[0-9a-f]{32}',data['run']) is not None
            and _r().live_outputs(_r().directory,_r().logs/data['run'])
            and _r().signature(data['results']) == _r().signature(_r().read_object(_r().proofs))
            and _r().valid_run(data) and data['results']['proofs'].keys() == audit_draft(Path('.')))


def prerequisites(data):
    try:
        if not _r().independent_pass(data):
            return 1
        return _r().release_stop(True,_r().editor_clear(contracts.contract()))
    except (ValueError,OSError,KeyError,AttributeError,TypeError):
        return 1


def evaluate():
    """REQ-WS-000-203. Hold the lock until the replacement is complete."""
    with (_r().directory/'review.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return evaluate_locked()


def evaluate_locked():
    """Evaluate in priority order. Never consult decisions after an evidence error."""
    _r().decision.unlink(missing_ok=True)
    baseline = dict(text=None, evidence=None, passed=False)
    records = {}
    result = 1
    try:
        current = _r().snapshot()
        raw = _r().report.read_bytes()
        data = decode_record(raw)
        baseline.update(text=current['WS-000.md'], evidence=_r().digest(raw))
        baseline['passed'] = baseline_matches(data,current)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        baseline['passed'] = False
    stop = prerequisites(data) if baseline['passed'] else 1
    if stop!=1:
        submission = None
        try:
            submission = Path('verification/decisions.json').read_bytes()
        except OSError:
            submission = None
        records,error=parse_submission(submission)
        outcome = assess_state(baseline,records,submission)
        if error:
            outcome['input_error']=error
        if stop==2 or not records.get('editor') or not _r().editor_clear(contracts.contract(),editor=records['editor']):
            outcome.update(priority=2,eligible=False,editor_blocked=True)
        if submission is not None:
            outcome['submission_hex'] = submission.hex()
        result = outcome['priority']
        _r().save_review(_r().logs/data['run'],outcome,submission)
        outcome.pop('submission_hex',None)
    else:
        outcome = dict(**baseline,eligible=False,priority=1,review_record={},independent=False)
    outcome['complete'] = stop!=1
    payload = json.dumps(outcome,indent=2)+'\n'
    _r().publish(payload)
    print('WS-000 release eligibility:', 'eligible for editor review' if result == 4 else 'blocked')
    return result == 4


