"""WS-000 draft checks and decision predicates used directly by the solver."""
import ast
import tomllib
import unicodedata
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from verification.standard import fields, require

FIRST = 'history/WS-000/0.1/WS-000.md'


SECOND = 'history/WS-000/0.2/WS-000.md'


THIRD = 'history/WS-000/0.3/WS-000.md'


FOURTH = 'history/WS-000/0.4/WS-000.md'


FIFTH = 'history/WS-000/0.5/WS-000.md'


SIXTH = 'history/WS-000/0.6/WS-000.md'


SEVENTH = 'history/WS-000/0.7/WS-000.md'


EIGHTH = 'history/WS-000/0.8/WS-000.md'


GUIDE = 'verification/WS-000.md'


NINTH = 'history/WS-000/0.9/WS-000.md'


TENTH = 'history/WS-000/0.10/WS-000.md'


ELEVENTH = 'history/WS-000/0.11/WS-000.md'


TWELFTH = 'history/WS-000/0.12/WS-000.md'


THIRTEENTH = 'history/WS-000/0.13/WS-000.md'


FOURTEENTH = 'history/WS-000/0.14/WS-000.md'


PREVIOUS = 'history/WS-000/0.15/WS-000.md'


ARCHIVE = 'history/WS-000/0.15/sources.md'


REGISTER = 'verification/ws000-register.json'


PRIOR_DIGEST = '8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd'


STE = 'https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf'


MODEL = 'models/sysml/drafting_requirements.sysml'


TRACES = 'models/sysml/drafting_verification.sysml'


PROOFS = 'verification/smt/ws000.py'


TESTS = 'test_ws000.py'


COMPONENT = 'verification/ws000.py'


INPUTS = ('WS-000.md', FIRST, SECOND, THIRD, FOURTH, FIFTH, SIXTH, SEVENTH, EIGHTH, NINTH, TENTH, ELEVENTH, TWELFTH, THIRTEENTH, FOURTEENTH, GUIDE, PREVIOUS, ARCHIVE, REGISTER, MODEL, TRACES, PROOFS, TESTS, COMPONENT)


SERIALS = (48, 193, 160, 128, 161, 162, 194, 195, 178, 196, 197, 198, 152, 199, 200, 189, 190, 201, 202, 157, 173, 203)


NAMES = ('document', 'identifier', 'obligation', 'complete', 'writing',
         'matching', 'evidence', 'proof', 'change', 'release', 'version', 'partition',
         'executed', 'domain', 'appointed', 'stages', 'authority', 'closure', 'duty', 'language', 'launch_plan', 'audit')


def audit(expected, observed, differences):
    """@satisfies REQ-WS-000-203"""
    return (expected >= 0) & (expected == observed) & (differences == 0)


def launch_plan(expected, observed, differences):
    """@satisfies REQ-WS-000-173"""
    return (expected > 0) & (expected == observed) & (differences == 0)


def unique_fields(pairs):
    """@satisfies REQ-WS-000-196"""
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate field {key}')
        result[key] = value
    return result


def decode_record(raw):
    """@satisfies REQ-WS-000-196"""
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8')
    return json.loads(raw, object_pairs_hook=unique_fields, parse_constant=reject_constant)


def reject_constant(token):
    """@satisfies REQ-WS-000-196"""
    raise ValueError(f'invalid JSON constant {token}')


def digest_number(value):
    """@satisfies REQ-WS-000-048"""
    require(re.fullmatch('[0-9a-f]{64}', value), 'incorrect digest')
    return int(value, 16) + 1


def typed_inputs(numbers,flag=True):
    """@satisfies REQ-WS-000-048"""
    if all(type(n) is int for n in numbers):
        return type(flag) is bool
    symbolic = all(type(n).__module__=='z3.z3' and hasattr(n,'is_int') and n.is_int() for n in numbers)
    return symbolic and (type(flag) is bool or type(flag).__name__=='BoolRef')


def document(recorded, current):
    """@satisfies REQ-WS-000-048"""
    if not typed_inputs((recorded,current)):
        return False
    return (recorded > 0) & (recorded <= 2**256) & (recorded == current)


def partition(cases, results):
    """@satisfies REQ-WS-000-198"""
    return (cases == 1) & (results == 1)


def unique_outcome(matches):
    """Compare complete observable outcomes for each selected case.
    @satisfies REQ-WS-000-198"""
    return partition(len(matches), len({(error, value, effects, state)
                                        for outcomes in matches
                                        for error, value, effects, state in outcomes}))


def executed(expected, observed, failures):
    """@satisfies REQ-WS-000-152"""
    return (expected > 0) & (expected == observed) & (failures == 0)


def domain(parameters, distinct, constants):
    """@satisfies REQ-WS-000-199"""
    return (parameters > 0) & (parameters == distinct) & (constants == 0)


def appointed(editor, language, technical, accepted):
    """@satisfies REQ-WS-000-200"""
    return (editor > 0) & (language > 0) & (technical > 0) & (language != technical) & (editor != language) & (editor != technical) & accepted


def stages(expected, observed, wrong):
    """@satisfies REQ-WS-000-189"""
    return (expected > 0) & (expected == observed) & (wrong == 0)


def authority(standard_first, unresolved, stopped):
    """@satisfies REQ-WS-000-190"""
    return (standard_first == True) & ((unresolved == False) | stopped)


def closure(lost, open_count, invalid):
    """@satisfies REQ-WS-000-201"""
    return (lost == 0) & (open_count == 0) & (invalid == 0)


def duty(count, action, reason, results):
    """@satisfies REQ-WS-000-202"""
    return (count == 1) & action & reason & results


def language(uncertain, decided, errors):
    """@satisfies REQ-WS-000-157"""
    return (uncertain >= 0) & (uncertain == decided) & (errors == 0)


def version_state(status, revision, released, breaking):
    """@satisfies REQ-WS-000-197"""
    if type(status) is not str or any(type(flag) is not bool for flag in (revision, released, breaking)):
        return 5
    if status == 'none':
        return 5 if revision or released else 0
    if status not in (('open','released','abandoned') if released else ('open','abandoned')):
        return 5
    if revision:
        return 1 if status == 'open' else 5
    if not released:
        return 2
    return 4 if breaking else 3


def assignment_sources(status,released,assignment,release_digest):
    """@satisfies REQ-WS-000-197"""
    def present(value):
        return isinstance(value,str) and bool(re.fullmatch('[0-9a-f]{64}',value))
    if status == 'abandoned' and not present(assignment):
        return False
    return present(release_digest) if released else release_digest is None


def assignment_files(references,assignment,releases):
    """@satisfies REQ-WS-000-197 REQ-WS-000-048"""
    raw=assignment.read_bytes()
    assigned=hashlib.sha256(raw).hexdigest()
    records={file.read_bytes() for file in releases}
    if not records and assigned!='766f6df4b8625513456f2ba6fef5fbb2efc208b6ad8cd4641262b51c767e1861':
        return False
    if len(records)>1:
        return False
    if records and not ordered_records(raw,next(iter(records))):
        return False
    released=hashlib.sha256(records.pop()).hexdigest() if records else None
    return references==dict(assignment=assigned,release=released)


def ordered_records(assignment,release):
    """@satisfies REQ-WS-000-197"""
    try:
        dates=[]
        versions=[]
        orders=[]
        for raw,role in ((assignment,'assignment'),(release,'release')):
            item=decode_record(raw)
            if not isinstance(item,dict):
                return False
            orders.append(item.pop('order',None))
            if set(item)!={'type','document','date','version'}:
                return False
            if item['document']!='WS-000' or item['type']!=role:
                return False
            dates.append(calendar_date(item['date']))
            versions.append(version_number(item['version']))
        if dates[0]==dates[1]:
            if not all(type(n) is int for n in orders) or not orders[0]>orders[1]>0:
                return False
        elif orders!=[None,None]:
            return False
        return dates[0]>=dates[1] and versions[0]>versions[1]>(0,0)
    except (ValueError,TypeError):
        return False


def version_number(value):
    """@satisfies REQ-WS-000-197"""
    require(re.fullmatch(r'(0|[1-9][0-9]*)[.](0|[1-9][0-9]*)', value), 'invalid version syntax')
    # Accumulate decimal digits without a host string-to-integer digit limit.
    numbers = []
    for digits in value.split('.'):
        number = 0
        for digit in digits:
            number = 10 * number + int(digit)
        numbers.append(number)
    return tuple(numbers)


def version(major, minor, next_major, next_minor, state):
    """@satisfies REQ-WS-000-197"""
    for value in (major, minor, next_major, next_minor, state):
        if type(value) is not int and not (type(value).__module__ == 'z3.z3' and type(value).__name__ in ('ArithRef','IntNumRef') and value.is_int()):
            return False
    positive = (major > 0) | (minor > 0)
    same = (next_major == major) & (next_minor == minor)
    increment = (next_major == major) & (next_minor == minor + 1)
    return ((major >= 0) & (minor >= 0) &
            (((state == 0) & (major == 0) & (minor == 0) & increment) |
             (positive & (((state == 1) & same) |
                          (((state == 2) | (state == 3)) & increment) |
                          ((state == 4) & (next_major == major + 1) & (next_minor == 0))))))


def identifier(count, previous_owner, owner, retired):
    """@satisfies REQ-WS-000-193"""
    return ((count == 1) & (owner > 0) & (retired == False)
            & ((previous_owner == 0) | (previous_owner == owner)))


def wording(sentences, mandatory, other):
    """@satisfies REQ-WS-000-160"""
    return (sentences == 1) & (mandatory == 1) & (other == 0)


def obligation(sentences, mandatory, other, duties):
    """@satisfies REQ-WS-000-160"""
    return (duties == 1) & wording(sentences, mandatory, other)


def complete(specified, excluded, reasons, essential):
    """Per key, with exclusions subject to technical review.
    @satisfies REQ-WS-000-128
    """
    return ((specified >= 0) & (excluded >= 0) & (specified + excluded == 1)
            & (reasons == excluded) & ((essential == False) | (excluded == 0)))


def writing(instruction, words, sentences):
    """@satisfies REQ-WS-000-161"""
    return ((words > 0) & (words <= 25) & ((instruction == False) | (words <= 20))
            & (sentences > 0) & (sentences <= 6))


def matching(source_count, model_count, differences):
    """@satisfies REQ-WS-000-162"""
    return (source_count == 1) & (model_count == 1) & (differences == 0)


def evidence(traces, owner, proof_owner, test_owner):
    """@satisfies REQ-WS-000-194"""
    return (traces == 1) & (owner > 0) & (proof_owner == owner) & (test_owner == owner)


def proof(counterexample, witness, fault):
    """@satisfies REQ-WS-000-195"""
    return (counterexample == -1) & (witness == 1) & (fault == 1)


def change(previous, expected, missing, extra):
    """@satisfies REQ-WS-000-178"""
    return (previous == expected) & (missing == 0) & (extra == 0)


def release(*references):
    """@satisfies REQ-WS-000-196"""
    text, report, language_text, language_report, tech_text, tech_report, defects, passed = references
    if not typed_inputs((text,report,language_text,language_report,tech_text,tech_report,defects),passed):
        return False
    return ((text > 0) & (text <= 2**256) & (report > 0) & (report <= 2**256) & (text == language_text) & (text == tech_text)
            & (report == language_report) & (report == tech_report) & (defects == 0) & passed)


def eligible(baseline, reviews, defects):
    """Evaluate records supplied by the editor. This does not authenticate reviewers.
    @satisfies REQ-WS-000-196
    """
    if len(reviews) != 2 or not isinstance(defects, list):
        return False
    try:
        roles = {row['role']: row for row in reviews}
        if set(roles) != {'language', 'technical'} or baseline['passed'] is not True:
            return False
        if not reviewer_pair(reviews):
            return False
        keys = []
        for row in (baseline, roles['language'], roles['technical']):
            for field in ('text', 'evidence'):
                if not re.fullmatch('[0-9a-f]{64}', row[field]):
                    return False
                keys.append(digest_number(row[field]))
        return (document(keys[0], keys[2]) and document(keys[0], keys[4])
                and release(*keys, len(defects), baseline['passed']))
    except (KeyError, AttributeError, TypeError, ValueError):
        return False


UNIT = r'(?:da|[QRYZEPTGMkhdcmμµnpfazyrq])?(?:g|s|m|K|A|V|Hz|N|Pa|l|L|W|J|mol|cd|Ω|lm|rad|Wb|lx|Bq|T|F|sr|S|C|H|Gy|Sv|kat)(?:[²³]|⁻[¹²³])?'


MEASUREMENT = rf'(?<!\w)[+-]?\d+(?:\.\d+)? (?:{UNIT}(?:[·/]{UNIT})*|min|h|d|°C|degrees Celsius|%)(?!\w)'


def words(sentence):
    """Count the notation used in this draft. Reviewers resolve other forms.
    @satisfies REQ-WS-000-161
    """
    original = sentence
    sentence = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', sentence)
    sentence = re.sub(r'"[^"]+"|“[^”]+”', 'token', sentence)
    sentence = re.sub(r'`[^`]+`|\([^()]*\)', 'token', sentence)
    sentence = re.sub(MEASUREMENT, 'measurement', sentence)
    return len(re.findall(r"\w+(?:[-.'’]\w+)*|[+×=<>≤≥]", sentence))


def table_prose(paragraph):
    """@satisfies REQ-WS-000-161"""
    for row in paragraph.splitlines():
        for cell in row.strip('| ').split('|'):
            if cell.strip() and cell.strip() != '---':
                prose(cell.strip())


def quotations(text):
    """@satisfies REQ-WS-000-161"""
    return [a or b for a,b in re.findall(r'"([^"]+)"|“([^”]+)”',text)]


COMMANDS = ('calculate copy treat derive print escape open close send erase ignore delete read go continue wait add apply compare correct count define divide do enter examine find get give '
                'identify include inspect increase issue keep list name obtain put record reject remove '
                'run save separate set show state stop test use write').split()


def leading_word(sentence):
    """@satisfies REQ-WS-000-157 REQ-WS-000-161"""
    if sentence.startswith(('If ', 'For ', 'After ', 'When ', 'Before ', 'Until ', 'On ')):
        sentence = sentence.split(', ', 1)[-1]
    sentence = re.sub(r'^(?:First,|Then|Finally,|Always) +','',sentence)
    return sentence.split()[0].strip('“').lower() if sentence.split() else ''


def prose(text):
    """Apply limits to paragraphs and list items, including unnumbered commands.
    @satisfies REQ-WS-000-161
    """
    require(not re.search(r'\bobtain(?:s|ed)?\b', text, re.I), 'dictionary: use get')
    require(not re.search(r'\d+ (?:da|[QRYZEPTGMkhdcmμµnpfazyrq])(?:min|h|d)\b',text),'unit review')
    commands = COMMANDS
    for paragraph in re.split(r'\n\s*\n|\n(?=(?:- |\d+\. ))', text.strip()):
        if paragraph.startswith(('#', '`REQ-')):
            continue
        if paragraph.startswith('|'):
            table_prose(paragraph)
            continue
        plain = re.sub(r'^(?:- |\d+\. )', '', paragraph).strip('* ')
        sentences = re.split(r'(?<=[.!?])\s+', plain)
        inner_count = len(re.findall(r'\([^()]*\s[^()]*\)',re.sub(r'\]\([^)]+\)',']',plain)))
        inner_count += sum(word.lower() in commands for word in re.findall(r'(?<!\])\((\w+)\)', plain))
        inner_count -= len(re.findall(r'\([A-Z]+ +[0-9]+\)',plain))
        for quotation in quotations(plain):
            inner_count += max(int(leading_word(quotation) in commands),len(re.findall(r"[.!?](?: |$)",quotation)))
            prose(quotation)
        require(len(sentences)+inner_count<=6,'paragraph length')
        for sentence in sentences:
            plain_inner = re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',sentence)
            for group in re.findall(r'\(([^()]+)\)',plain_inner):
                prose(group)
            verb = leading_word(sentence)
            # A sentence above the command limit needs a recognised descriptive subject.
            subject = verb in {'both','a','an','the','this','these','it','each','its','no','one','all','they'}
            require(writing(verb in commands or not subject, words(sentence), len(sentences)),
                    f'text length outside limits: {sentence}')


def extract(text, document_id):
    """Read numbered clauses independently of the number of requirements.
    @satisfies REQ-WS-000-162 REQ-WS-000-160
    """
    sections = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    rules = {}
    for clause, body in zip(sections[1::2], sections[2::2]):
        found = re.match(r'\n`(REQ-' + re.escape(document_id) + r'-\d{3,})`\n\n\*\*(.+)\*\*\n', body)
        require(found and clause not in rules, f'bad section {clause}')
        rules[clause] = found.groups()
    require(rules and len(rules) == len(re.findall('^## ', text, re.M)), 'missing section')
    return rules


ACTIONS=(*COMMANDS,'connect','prevent','select','make','resolve')


def references(text, model, document_id, version, filename):
    """Compare the complete model with the requirement sentences in the source.
    @satisfies REQ-WS-000-162 REQ-WS-000-160
    """
    rules = extract(text, document_id)
    entries = re.findall(r"requirement def <'([^']+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                         r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(rules) == len(entries) == model.count('requirement def'), 'model count')
    ids = [key for key, _ in rules.values()]
    require(len(set(ids)) == len(ids), 'duplicate identifier')
    for section, (key, sentence) in rules.items():
        tokens = re.findall(r'\b[\w-]+\b', sentence.lower())
        require(wording(len(re.findall(r'[.!?]', sentence)), tokens.count('shall'),
                        sum(tokens.count(v) for v in ('must', 'should', 'might', 'may')))
                and sentence.endswith('.'), f'invalid wording {key}')
        if document_id == 'WS-000':
            require(re.match(r'(?:The |If [^,]+, the )(?:compiler|editor|author|verifier|technical reviewer|language reviewer) shall ',sentence),
                    f'unknown actor in {key}')
            # The current requirements use no coordinated predicate.
            action = sentence.split(' shall ')[-1]
            verb = action.removeprefix('not ').split()[0]
            require(verb in ACTIONS,'missing action')
            require(';' not in action and not re.search(r',\S|\bthen\b',action,re.I),'independent actions')
            comparison = re.fullmatch(r'compare the [\w-]+ and (?:the )?[\w-]+\.',action)
            require((comparison and action[:-1].split()[-1].lower() not in ACTIONS) or not re.search(r', (?!Issue 9|with )|\b(?:and|or)\b',action.replace('text and evidence','evidence')),
                    f'independent actions in {key}')
        expected = {'standard': document_id, 'clause': section, 'volume': version,
                    'normType': 'shall', 'uri': filename}
        rows = []
        for rid, doc, block in entries:
            if rid != key:
                continue
            field = r"""(?:'standard'|standard|volume|clause|normType|uri)\s*=\s*"[^"]*"\s*;"""
            require(re.fullmatch(rf'[ \n]*{field}(?:[ \n]+{field}){{4}}[ \n]*',block),'reference fields')
            require(block.count(';')==5 and block.count('=')==5 and len(fields(block))==5,'reference fields')
            require(doc.count(' shall ')==1 and sentence.count(' shall ')==1,'wrong reference verb')
            rows.append((doc.strip(' '),fields(block)))
        require(matching(ids.count(key), len(rows), sum(row != (sentence, expected) for row in rows)),
                f'wrong reference or text for {key}')
    return rules


def meaningful(value):
    """@satisfies REQ-WS-000-128"""
    return isinstance(value, str) and value.strip(' .\n\t').casefold() not in {
        '', 'pending', 'none', 'unknown', 'n/a', 'tbd', 'todo', '-', 'not assessed'}


def coverage(expected, rows):
    """Each row supplies a key, value and exclusion reason.
    @satisfies REQ-WS-000-128
    """
    require(expected and {key for key, _, _ in rows} == set(expected), 'coverage mismatch')
    for key in expected:
        group = [(value, reason) for k, value, reason in rows if k == key]
        require(len(group) == 1, 'duplicate coverage')
        value, reason = group[0]
        require(not value.strip() or meaningful(value), 'placeholder item')
        require(complete(int(bool(value.strip())), int(not value.strip()), int(meaningful(reason)),
                         key[-1] in ('Input', 'Result')), f'invalid coverage {key}')


def content(text):
    """Check the normative tables and the release prohibition.
    @satisfies REQ-WS-000-128 REQ-WS-000-161 REQ-WS-000-196
    """
    table = text.partition('| Item | Information for the reader |')[2].split('\n\n')[0]
    rows = re.findall(r'^\| (\w+) \| ([^|]+) \|$', table, re.M)
    keys = [('standard', 'template', item) for item in 'Input Execution Result Limit Error Verification'.split()]
    coverage(keys, [(('standard', 'template', item), value, '') for item, value in rows])
    require('| Instruction | 20 words |' in text and '| Descriptive sentence | 25 words |' in text
            and '| Paragraph | 6 sentences |' in text, 'incorrect instruction limit')
    require('A missing decision prevents release.' in text, 'incorrect decision rule')
    require('An open defect prevents release.' in text, 'incorrect defect rule')
    require(re.findall(r'\[writing rules and dictionary\]\(([^)]+)\)', text) == [STE],
            'incorrect external reference')
    require('[' not in re.sub(r'\[[^\]]+\]\([^)]+\)', '', text), 'unsupported reference')
    require(authority('The standard has priority over the implementation, examples and tests.' in text,
                      True, 'If two rules disagree, stop work on the affected operation.' in text),
            'authority conflict')
    prose_only = re.sub(r'^`REQ-WS-000-\d+`\n\n\*\*[^\n]+\*\*$', '', text, flags=re.M)
    for line in prose_only.splitlines():
        if re.fullmatch(r'- (One obligation|Two obligations)\. “[^”]+”', line):
            continue
        require(not re.search(r'\b(?:must|shall)\b', line.replace('`must`','').replace('`must not`','').replace('`shall`', '').replace('`shall not`', ''), re.I),
                'uncontrolled obligation')
    prose(text)


def blocks(block, section=None):
    """@satisfies REQ-WS-000-162"""
    if '**Change record**' in block and not block.endswith('\n\n'):
        block += '\n'
    require(block.startswith('\n') and block.endswith('\n\n'), 'criterion delimiter')
    parts = block[1:-2].split('\n\n')
    require(all(part and not part.startswith('\n') and not part.endswith('\n') for part in parts),
            'criterion spacing')
    headings = {'**Informative examples**':'3','**Change record**':'22'}
    body = parts[2:]
    end = len(body)
    for index,part in enumerate(body):
        if re.fullmatch(r'\*\*[^\n]+\*\*',part):
            require(part in headings and end==len(body) and section in (None,headings[part]),'invalid heading')
            end = index
        else:
            require(not re.search(r'^[ \t]*(?:#|\*\*[^\n]+\*\*$)',part,re.M),'unknown heading')
    return body[:end]


def calendar_date(value):
    """@satisfies REQ-WS-000-200"""
    require(re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',value), 'incorrect date')
    return date.fromisoformat(value)


def duty_digest(duties):
    """@satisfies REQ-WS-000-202"""
    stack = [duties]
    while stack:
        value = stack.pop()
        if type(value) is dict:
            require(all(type(k) is str for k in value), 'invalid digest key')
            stack.extend(value.values())
        elif type(value) is list:
            stack.extend(value)
        else:
            require(type(value) is str or (type(value) is int and 0<=value<2**63),'invalid digest value')
    data = json.dumps(duties, sort_keys=True, ensure_ascii=False, separators=(',',':'))
    return hashlib.sha256(data.encode()).hexdigest()


def appointment_ref(entry):
    """@satisfies REQ-WS-000-200"""
    require(type(entry['accepted']) is bool,'appointment type')
    return duty_digest(dict(entry,accepted=int(entry['accepted'])))


def priority(bad_evidence, bad_review, defect):
    """@satisfies REQ-WS-000-198 REQ-WS-000-196"""
    return next(i for i, flag in enumerate((bad_evidence, bad_review, defect, True), 1) if flag)



from verification.ws000_review import (  # noqa: E402,F401
    appointment_matches, authorised, bound_events, closed_defect,
    complete_history, correct_counts, counted_words, decision_fields,
    event_list, language_digest, language_record, passage_bytes,
    passage_decision, person, reviewer_pair, valid_closure, valid_duties,
    valid_events, visible, wrong_classification, reviewed,
)
from verification.ws000_audit import (  # noqa: E402,F401
    OUTPUTS, adjacent_cases, affected_links, assertion_binding, audit_draft,
    bindings, block_changes, boundary_targets, change_header, check_owners,
    check_proposal, comparison_record, correction_matches, criteria,
    draft_resolution, history, language_inventory, link_reason_needed,
    link_reasons, previous_links, range_cases, register_history,
    replacement_example, replacement_order, testing_plan, trace_binding,
    validate_conflicts, validate_limits, validate_operations,
    validate_outputs, validate_release_samples, verb_results,
    check_version_fields, check_release_operations,
)
