"""WS-000 review authority, duty and language passage checks."""
import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path

from verification.standard import require
from verification.ws000 import (
    COMMANDS, MODEL, REGISTER, TRACES, appointed, appointment_ref, blocks, calendar_date,
    closure, decode_record, duty, duty_digest, eligible, language,
    leading_word, meaningful, obligation, quotations, words, writing,
)
from verification.ws000 import MEASUREMENT

def reviewer_pair(reviews):
    """@satisfies REQ-WS-000-200"""
    if len({row['name'].strip().casefold() for row in reviews}) != 2:
        return False
    for row in reviews:
        if not row['name'].strip() or row['decision'] != 'approve':
            return False
        calendar_date(row['date'])
    return True


def event_list(row,earlier):
    """@satisfies REQ-WS-000-201"""
    events = row.get('events')
    if (set(row) != {'id','events'} or not person(row['id']) or not isinstance(events,list)
            or not events or events[:len(earlier)] != earlier):
        return False
    return True


def bound_events(record):
    """@satisfies REQ-WS-000-200"""
    technical, = [r for r in record['reviews'] if r['role']=='technical']
    appointment, = [a for a in record['appointments'] if a['role']=='technical']
    return (technical.get('appointment')==appointment_ref(appointment)
            and technical.get('events')==duty_digest(record['defects']))


def appointment_matches(entry,review,editor):
    """@satisfies REQ-WS-000-200"""
    return (set(entry)=={'name','role','accepted','date','editor'} and person(entry['name'])
            and entry['accepted'] is True and entry['editor']==editor and entry['name']==review['name']
            and calendar_date(entry['date']) <= calendar_date(review['date']))


def visible(name):
    """@satisfies REQ-WS-000-202 REQ-WS-000-201 REQ-WS-000-193"""
    return meaningful(name) and any((c.isalpha() or c.isdecimal()) and c not in '\u115f\u1160\u3164\uffa0' for c in name)


def person(name):
    """@satisfies REQ-WS-000-200"""
    return visible(name) and not re.search('[\u180b-\u180d\u180f\u115f\u1160\u3164\uffa0\ufe00-\ufe0f\U000e0100-\U000e01ef]',name) and not any(
        unicodedata.category(c)=="Cf" for c in name)


def authorised(records):
    """Check appointment records. The editor authenticates the people.
    @satisfies REQ-WS-000-200"""
    try:
        editor = records['editor'].strip()
        appointments = records['appointments']
        reviews = records['reviews']
        if not person(editor) or len(appointments) != 2 or len(reviews) != 2:
            return False
        names = {}
        for role in ('language', 'technical'):
            entry, = [a for a in appointments if a['role'] == role]
            review, = [r for r in reviews if r['role'] == role]
            if not appointment_matches(entry,review,editor):
                return False
            names[role] = entry['name'].strip().casefold()
        people = [unicodedata.normalize('NFC',n) for n in (editor.casefold(),*names.values())]  # uk-compat Python Unicode API
        return appointed(*(people.index(name)+1 for name in people),True)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def passage_bytes(location, row):
    """@satisfies REQ-WS-000-157"""
    register = decode_record(Path(REGISTER).read_bytes())
    if row['source'] in (MODEL, TRACES, 'WS-000.md', 'verification/WS-000.md'):
        data = Path(row['source']).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
    else:
        owner, index = row['source'].split('/')
        digest = register['text']
        text = Path('WS-000.md').read_bytes().decode()
        require(hashlib.sha256(text.encode()).hexdigest() == digest, 'stale passage')
        section, = [part for part in re.split(r'^## [^\n]+\n', text, flags=re.M)[1:]
                    if part.startswith('\n`'+owner+'`\n')]
        data = blocks(section)[int(index)-1].encode()
        require(hashlib.sha256(data).hexdigest() == register['entries'][owner]['criterion_digests'][row['source']],
                'wrong passage')
    start, end = row['start'], row['end']
    require(type(start) is int and type(end) is int and 0 <= start < end <= len(data)
            and location == f"{row['source']}@{start}-{end}" and digest == row['digest'], 'invalid location')
    return data[start:end].decode()


def language_digest(locations, rows):
    """@satisfies REQ-WS-000-157"""
    return duty_digest(dict(uncertain=locations,language_decisions=rows))


def counted_words(quote,row):
    """@satisfies REQ-WS-000-157"""
    fields = {'source','digest','start','end','quote','type','words','decision','rule','previous','reason','inner'}
    if words(quote)==row['words']:
        return row.keys()<=fields
    if not row.keys()<=fields|{'count_rule','counted'}:
        return False
    if row.get('count_rule')=='8.6' and meaningful(row.get('reason')):
        tokens = re.findall(MEASUREMENT+'|'+r'"[^"]+"|“[^”]+”|\w+(?:[-.’]\w+)*',quote)
        return tokens==row.get('counted') and len(tokens)==row['words'] and any(
            word.startswith(('"','“')) or re.fullmatch(MEASUREMENT,word) for word in tokens)
    # Rule 8.5 permits the expansion of a parenthesis as its own sentence.
    if not meaningful(row.get('reason')) or row.get('count_rule')!='8.5':
        return False
    match = re.fullmatch(r'\(([^()]+)\)',quote)
    if not match:
        return False
    tokens = re.findall(r"\w+(?:[-.'’]\w+)*|[+×=<>≤≥]",match[1])
    return tokens==row.get('counted') and len(tokens)==row['words']


def correct_counts(counts,quote):
    """@satisfies REQ-WS-000-157"""
    return all(type(n) is int and 0<n<=25 for n in counts) and counts==list(map(words,quotations(quote)))


def wrong_classification(instruction,quote):
    """@satisfies REQ-WS-000-157"""
    return not instruction and leading_word(quote) in COMMANDS


def passage_decision(loc,row):
    """@satisfies REQ-WS-000-157"""
    quote = passage_bytes(loc,row)
    instruction = row['type']=='instruction'
    if wrong_classification(instruction,quote):
        return False
    counts = row.get('inner')
    if not visible(row.get('reason')) or type(counts) is not list:
        return False
    if not correct_counts(counts,quote):
        return False
    return (row['quote']==quote and bool(quote.strip()) and row['decision']=='approve'
            and row['rule']=={'instruction':'5.1','description':'6.3'}[row['type']]
            and type(row['words']) is int and writing(instruction,row['words'],1)
            and counted_words(quote,row))


def language_record(record):
    """@satisfies REQ-WS-000-157"""
    locations = record['uncertain']
    rows = record['language_decisions']
    if not isinstance(locations, list) or not isinstance(rows, dict) or set(locations) != rows.keys():
        return False
    try:
        for loc, row in rows.items():
            if not passage_decision(loc,row):
                return False
        return language(len(locations), len(rows), 0)
    except (IndexError, ValueError, KeyError, TypeError, AttributeError, OSError):
        return False


def valid_closure(event,earlier,reviewer,evidence,period):
    """@satisfies REQ-WS-000-201"""
    start,end = period
    day = calendar_date(event['date'])
    if day>end or not visible(event['correction']) or not re.fullmatch('[a-f0-9]{64}',event['evidence']):
        return False
    return earlier or (event['reviewer']==reviewer and event['evidence']==evidence and start<=day)


def valid_events(row, reviewer, evidence, earlier, period):
    """@satisfies REQ-WS-000-201"""
    events = row.get('events')
    if not event_list(row,earlier):
        return False
    last_date = date.min
    for i,event in enumerate(events):
        if not isinstance(event,dict):
            return False
        expected = 'open' if i == 0 else ('closed' if i % 2 else 'reopened')
        fields = {'status','date','reviewer'}
        if expected == 'closed':
            fields.update(('correction','evidence'))
            if not valid_closure(event,i<len(earlier),reviewer,evidence,period):
                return False
        current = calendar_date(event['date'])
        if (set(event) != fields or event['status'] != expected or current < last_date
                or not person(event['reviewer'])):
            return False
        last_date = current
    return True


def closed_defect(row, reviewer, evidence, earlier, period=(date.min,date.max)):
    """@satisfies REQ-WS-000-201"""
    if not valid_events(row,reviewer,evidence,earlier,period):
        return False
    events = row['events']
    if sum(event['status']=='closed' for event in events[len(earlier):])>1:
        return False
    return events[-1]['status'] == 'closed'


def valid_duties(record):
    """@satisfies REQ-WS-000-202"""
    try:
        entries = decode_record(Path(REGISTER).read_bytes())['entries']
        duties = record['duties']
        if duties.keys() != entries.keys():
            return False
        for key, row in duties.items():
            entry = entries[key]
            results = {ref:'approve' for ref in entry['criterion_digests']}
            if set(row)!={'count','action','output','reason','criteria'} or row['output']!=entry['output']:
                return False
            if (type(row['count']) is not int or not obligation(1, 1, 0, row['count'])
                    or not duty(row['count'], row['action'] == entry['sentence'], visible(row['reason']),
                                row['criteria'] == results)):
                return False
        return True
    except (ValueError,KeyError,TypeError,AttributeError):
        return False


def decision_fields(record):
    """@satisfies REQ-WS-000-200 REQ-WS-000-196"""
    common = {'name','role','decision','text','evidence','date'}
    extra = {'language':{'passages','appointment'},'technical':{'appointment','events','duties'}}
    if set(record)!={'editor','reviews','appointments','duties','defects','uncertain','language_decisions'}:
        return False
    for decision in record['reviews']:
        keys = extra[decision['role']]
        appointment, = [a for a in record['appointments'] if a['role']==decision['role']]
        if decision.get('appointment')!=appointment_ref(appointment):
            return False
        if set(decision)!=common|keys:
            return False
        if not all(re.fullmatch('[0-9a-f]{64}',decision[k]) for k in keys):
            return False
    return True


def complete_history(record,known,baseline,technical,appointment):
    """@satisfies REQ-WS-000-201"""
    reviewer = technical['name']
    defects = record['defects']
    if not isinstance(defects, list):
        return False
    ids = {d['id'] for d in defects}
    prior = known if isinstance(known,dict) else {}
    cutoff = min(calendar_date(d['date']) for d in record['reviews'])
    incomplete = sum(not closed_defect(d,reviewer,baseline['evidence'],prior.get(d['id'],[]),
                                      (calendar_date(appointment['date']),cutoff))
                     for d in defects)
    return closure(len(set(known)-ids), incomplete, len(defects)-len(ids))


def reviewed(baseline, record, known=(), *, approvals_only=False):
    """@satisfies REQ-WS-000-160 REQ-WS-000-196 REQ-WS-000-200 REQ-WS-000-201 REQ-WS-000-202"""
    if not isinstance(record, dict) or not authorised(record):
        return False
    try:
        if not decision_fields(record) or not valid_duties(record) or not language_record(record):
            return False
        technical, = [r for r in record['reviews'] if r['role'] == 'technical']
        appointment, = [a for a in record['appointments'] if a['role']=='technical']
        language_review, = [r for r in record['reviews'] if r['role']=='language']
        if (technical['duties'] != duty_digest(record['duties']) or language_review['passages'] !=
                language_digest(record['uncertain'],record['language_decisions'])):
            return False
        # decision_fields has checked both appointment references.
        if not eligible(baseline,record['reviews'],[]):
            return False
        if approvals_only:
            return True
        return bound_events(record) and complete_history(record,known,baseline,technical,appointment)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


