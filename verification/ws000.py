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
# Position is the clause, not the permanent serial number.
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


def register_history(root, entries):
    """Rebuild permanent ownership from all earlier issues.
    @satisfies REQ-WS-000-193 REQ-WS-000-178
    """
    owners, active, retired = {}, set(), set()
    for issue, path in [('0.1', FIRST), ('0.2', SECOND), ('0.3', THIRD), ('0.4', FOURTH), ('0.5', FIFTH), ('0.6', SIXTH), ('0.7', SEVENTH), ('0.8', EIGHTH), ('0.9', NINTH), ('0.10', TENTH), ('0.11', ELEVENTH), ('0.12', TWELFTH), ('0.13', THIRTEENTH), ('0.14', FOURTEENTH), ('0.15', PREVIOUS)]:
        raw = (root / path).read_bytes()
        row = entries[issue]
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == row['digest'], 'wrong previous digest')
        require(issue != '0.1' or digest == PRIOR_DIGEST, 'invalid initial digest')
        keys = {k for k, _ in extract(raw.decode(), 'WS-000').values()}
        require(keys == row['active'].keys(), 'invalid historical register')
        retired.update(active - keys)
        require(not keys & retired, 'retired identifier')
        for key, name in row['active'].items():
            require(owners.setdefault(key, name) == name, 'historical owner changed')
        active = keys
    return owners, active, retired


def change_header(text,register):
    """@satisfies REQ-WS-000-197"""
    record = text.split('**Change record**')[-1].split('| --- | --- |')[-1]
    rows = re.findall(r'^\| ([^|\n]+) \| ([^|\n]+) \|$', record, re.M)
    data = dict(rows)
    require(len(rows) == len(data) == 11 and data.get('Issue') == register['issue'] == '0.16'
            and data.get('Previous issue') == f'[0.15]({PREVIOUS})', 'incorrect revision')
    require(data['Compatibility'] in ('Compatible', 'Incompatible'), 'invalid compatibility')
    require(data['Compatibility']==register['compatibility'], 'incorrect compatibility')
    before = version_number(register['previous'])
    after = version_number(data['Issue'])
    state = version_state('open', False, False, data['Compatibility'] == 'Incompatible')
    require(state == register['state'] == 2, 'incorrect transition state')
    require(before == (0, 15) and version(*before, *after, state), 'invalid pre-release sequence')
    for field in ('Reason', 'Change', 'Effect'):
        require(meaningful(data.get(field)),
                f'invalid {field.lower()}')
    return data


def replacement_example(entry,data):
    """@satisfies REQ-WS-000-193"""
    example = entry['difference']
    require(example.get('new_criterion') in entry['criterion_digests'],'missing new criterion')
    if example['old']=='unspecified':
        require(visible(example.get('missing_rule')),'missing rule for retirement')
    if example['old']=='accept' and example['new']=='reject':
        require(data['Compatibility']=='Incompatible','incorrect compatibility')
    require(example['old'] in ('accept','reject','unspecified')
            and example['new'] in ('accept','reject') and example['old']!=example['new']
            and example['criterion'] in entry['previous_criteria'], 'incorrect retirement')
    require(all(meaningful(example[k]) for k in ('input','old','new'))
            and example['old'] != example['new'] and entry['reason'] == example['input']
            and not entry['reason'].lower().startswith('no change'), 'incorrect retirement')


def previous_links(key,entry,previous_register,removed,owners):
    """@satisfies REQ-WS-000-178"""
    prior_key = entry.get('replaces',key)
    old_blocks = previous_register['entries'][prior_key]['criterion_digests']
    require(entry['previous_criteria'] == list(old_blocks), 'incorrect historical criteria')
    links = entry['changes']['correspondence']
    require(list(links)==list(entry['criterion_digests']),'incorrect correspondence order')
    if link_reason_needed(old_blocks,links):
        link_reasons(affected_links(old_blocks,links),entry.get('link_reasons',{}))
    require(entry['changes'] == block_changes(old_blocks, entry['criterion_digests'],links),
            'incorrect changes')
    require((prior_key in removed or prior_key == key) and owners[prior_key] == entry['owner'] and
            entry['affected'] == list(entry['criterion_digests']), 'replacement criteria')


def check_owners(register,previous_register,groups,owners,retired):
    """@satisfies REQ-WS-000-193"""
    kept,removed,replacements,_ = groups
    data = {'Compatibility':register['compatibility']}
    for key in register['entries']:
        entry = register['entries'][key]
        name = entry['owner']
        if key in kept:
            require(visible(entry.get('retention_basis')) and entry['retention_basis'].startswith(name+' ') and entry.get('retention_basis') == entry['reason'] and 'replaces' not in entry,
                    'incorrect retention')
        if key in replacements:
            replacement_example(entry,data)
        if key in replacements | kept:
            previous_links(key,entry,previous_register,removed,owners)
        require(meaningful(entry['reason']) and name in NAMES, 'missing owner or reason')
        old = owners.get(key)
        require(identifier(1, 0 if old is None else NAMES.index(old)+1,
                           NAMES.index(name)+1, key in retired), 'wrong owner')
    require({owners[k] for k in removed} == {register['entries'][k]['owner'] for k in replacements},
            'incorrect replacement')


def assertion_binding(tests,name,key):
    """@satisfies REQ-WS-000-194"""
    test = tests.get('test_'+name)
    require(test and ast.get_docstring(test) == key and any(
        isinstance(call, ast.Call) and ast.unparse(call.func) == 'w.'+name
        for call in ast.walk(test)), f'test binding {key}')
    direct = [stmt for stmt in test.body if isinstance(stmt, ast.Expr)
              and isinstance(stmt.value, ast.Call) and stmt.value.args
              and ast.unparse(stmt.value.func) in ('self.assertTrue', 'self.assertFalse')
              and isinstance(stmt.value.args[0], ast.Call)
              and ast.unparse(stmt.value.args[0].func) == 'w.'+name]
    require(direct, f'missing direct assertion for {key}')
    return test


def trace_binding(rows,key):
    """@satisfies REQ-WS-000-194"""
    links = [row for row in rows if row.get('requirementId') == key]
    require(len(links) == 1 and links[0].get('component') == COMPONENT
            and links[0].get('testCategories') == 'unit' and links[0].get('testTargets') == 'draft_unit'
            and links[0].get('runtimeTest') == TESTS, f'invalid trace {key}')
    require(links[0].get('smtProof') == PROOFS and links[0].get('status') == 'verified',
            f'missing decision proof {key}')
    return links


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


def history(root, text, rules, register):
    """@satisfies REQ-WS-000-178 REQ-WS-000-193 REQ-WS-000-197"""
    owners, previous, retired = register_history(root, register['history'])
    data = change_header(text,register)
    groups = []
    for field in ('Retained', 'Retired', 'Replacement', 'Additional'):
        keys = ['REQ-WS-000-'+n for n in re.findall(r'`(\d{3,})`', data.get(field, ''))]
        require(len(keys) == len(set(keys)), 'duplicate identifier in record')
        groups.append(set(keys))
    kept, removed, replacements, added = groups
    old_ids, new_ids = [re.findall(r'`(\d{3,})`', data[field]) for field in ('Retired', 'Replacement')]
    require(len(old_ids) == len(new_ids) and all(
        register['entries']['REQ-WS-000-'+new]['replaces'] == 'REQ-WS-000-'+old
        for old, new in zip(old_ids, new_ids)), 'wrong replacement order')
    active = {key for key, _ in rules.values()}
    require(len(active) == len(rules), 'duplicate identifier')
    require(not active.intersection(retired | removed), 'retired identifier')
    expected = register['entries'].keys()
    prior = register['history']['0.15']['digest']
    require(assignment_files(register['assignment_sources'],root/PREVIOUS,[]),'wrong previous digest')
    archive = (root/ARCHIVE).read_bytes().split(b'## verification/ws000-register.json\n\n',1)[1]
    payload = archive.split(b'~~~~~~~~\n',2)[1]
    require(hashlib.sha256(payload).hexdigest() == '0202ac0b501aefcb2976323f4cba7a08dd074aecec771b07e57073572dec4007', 'wrong archived register')
    previous_register = decode_record(payload)
    require(previous_register['text'] == prior, 'wrong previous digest')
    require(change(data.get('Previous digest'), f'`{prior}`', len(expected-active), len(active-expected)),
            'incorrect identifiers or previous digest')
    require(kept == active & previous and removed == previous-active and not replacements & added
            and replacements | added == active-previous
            and set(register['retired']) == retired | removed, 'incorrect change list')
    maximum = max(int(k.split('-')[-1]) for k in owners)
    require(all(int(k.split('-')[-1]) > maximum for k in active-previous), 'serial number reused')
    check_owners(register,previous_register,groups,owners,retired)


def affected_links(old,links):
    """@satisfies REQ-WS-000-178"""
    pairs = [(new,ref) for new,refs in links.items() for ref in refs]
    rank = {key:i for i,key in enumerate(old)}
    return {new for i,(new,ref) in enumerate(pairs) if len(links[new])>1 or any(
        i!=j and (i-j)*(rank[ref]-rank[other])<=0 for j,(_,other) in enumerate(pairs))}


def link_reasons(keys,reasons):
    """@satisfies REQ-WS-000-178"""
    require(set(keys)==reasons.keys() and all(map(meaningful,reasons.values())),'missing link reason')


def link_reason_needed(old,links):
    """@satisfies REQ-WS-000-178"""
    chain = [key for refs in links.values() for key in refs]
    return any(len(refs)>1 for refs in links.values()) or chain != [key for key in old if key in chain]


def block_changes(old, new, links=None):
    """@satisfies REQ-WS-000-178"""
    matches = {b:[a for a in old if old[a]==new[b]] for b in new}
    if links is None:
        links = matches
    require(links.keys()==new.keys(),'incomplete correspondence')
    for key, refs in links.items():
        require(type(refs) is list and len(set(refs))==len(refs) and set(refs)<=old.keys(),
                'invalid correspondence')
        require(not matches[key] or set(refs).intersection(matches[key]),'wrong correspondence')
    reverse = {a:[b for b in new if a in links[b]] for a in old}
    return dict(correspondence=links,reverse=reverse,added=[b for b in new if not links[b]],
                removed=[a for a in old if not reverse[a]],
                changed=[[a,b] for b in new for a in links[b] if old[a]!=new[b]])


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


def criteria(text, register, rules):
    """Check the actual table and paragraph text against the independent register.
    @satisfies REQ-WS-000-162 REQ-WS-000-160"""
    require([list(pair) for pair in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text)]
            == register['references'], 'incorrect reference')
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, block in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = register['entries'][key]
        paragraphs = blocks(block,section)
        actual = {f'{key}/{i}':hashlib.sha256(part.encode()).hexdigest()
                  for i, part in enumerate(paragraphs, 1)}
        require(entry['section']==int(section), 'wrong proof section')
        require(actual == entry['criterion_digests'] and sentence == entry['sentence'],
                f'criterion changed without register update {key}')


def bindings(root, rules, register):
    """Bind each trace to a specific function call, proof and executable test.
    @satisfies REQ-WS-000-194 REQ-WS-000-195
    """
    traces = (root / TRACES).read_text()
    rows = [fields(block) for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces)]
    require(len(rows) == len(rules), 'incorrect trace count')
    tree = ast.parse((root / PROOFS).read_text())
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == 'verify']
    tests = {node.name: node for node in ast.walk(ast.parse((root / TESTS).read_text()))
             if isinstance(node, ast.FunctionDef)}
    require('test_boundary_examples' in tests,'missing boundary test')
    require(len(calls) == len(rules), 'proof binding count')
    for section, (key, _) in rules.items():
        number = int(section)
        entry = register['entries'][key]
        name = entry['owner']
        require(SERIALS[NAMES.index(name)] == int(key.split('-')[-1]) and entry['test'] == 'test_'+name, 'incorrect binding')
        links = trace_binding(rows,key)
        matching_calls = [node for node in calls if ast.literal_eval(node.args[0]) == number]
        require(len(matching_calls) == 1 and ast.unparse(matching_calls[0].args[1]) == 'rules.'+name
                and '@satisfies '+key in globals()[name].__doc__, f'proof binding {key}')
        args = matching_calls[0].args[2].elts
        require(len(args) == len(entry['parameters']) and all(isinstance(a, ast.Name) for a in args)
                and len(set(a.id for a in args)) == len(args), f'proof domain {key}')
        test = assertion_binding(tests,name,key)
        proof_name = matching_calls[0].args[1].attr
        test_serial = int(ast.get_docstring(test).split('-')[-1])
        require(evidence(len(links), NAMES.index(name)+1, NAMES.index(proof_name)+1,
                         SERIALS.index(test_serial)+1), 'wrong link')


def verb_results(verb):
    """@satisfies REQ-WS-000-193. Historical source profiles in sections 3 of 0.10 and 0.11."""
    return tuple('accept' if verb==expected else 'reject' for expected in ('must','shall','shall'))


def comparison_record(root,register):
    """@satisfies REQ-WS-000-193"""
    rows = []
    for entry in register['entries'].values():
        if 'difference' in entry:
            example = entry['difference']
            rows.append("| `{criterion}` | {old} | `{new_criterion}` | {new} | {input} |".format(**example))
    limits=re.findall(r'Allow (\d+) seconds for the (?:complete proof|combined proof)',(root/GUIDE).read_text())
    require(limits==['90','90'],'incorrect guide limit')
    guide = (root/GUIDE).read_text().split('**Replacement comparisons**',1)[-1]
    actual = [line for line in guide.splitlines() if line.startswith('| `REQ-WS-000-')]
    require(rows == actual, 'incorrect comparison record')
    profiles = [verb_results(verb) for verb in ('must','shall')]
    for issue,results in zip(('0.10','0.11','0.12'),zip(*profiles),strict=True):
        archive = (root / {'0.10':TENTH,'0.11':ELEVENTH,'0.12':TWELFTH}[issue]).read_text()
        expected = ('must','shall')[results.index('accept')]
        require(all(' '+expected+' ' in sentence for _,sentence in extract(archive,'WS-000').values()),'verb comparison')
        require(f'For {issue}, {results[0]} `must` and {results[1]} `shall`.' in guide,'verb comparison')
    differences=[e['difference'] for e in register['entries'].values() if 'difference' in e]
    require(differences==register['replacement_plan'],'incorrect comparison record')
    for example in register['replacement_plan']:
        entry=register['entries'][example['new_criterion'].split('/')[0]]
        require(example==entry['difference'],'incorrect comparison record')


def replacement_order(text,register):
    """@satisfies REQ-WS-000-193"""
    record=change_header(text,register)
    for field,ref in [('Retired','criterion'),('Replacement','new_criterion')]:
        serials=re.findall(r'`(\d+)`',record[field])
        require(serials==[row[ref].split('/')[0][-3:] for row in register['replacement_plan']],'replacement order')


def language_inventory(output):
    """@satisfies REQ-WS-000-194"""
    planned=set(re.findall(r'^## (\S+\.(?:py|sysml|cpp|hpp))$',Path(ARCHIVE).read_text(),re.M))
    planned.update(('SPEC.md','WS-000.md',GUIDE))
    plan=tomllib.loads(Path('vanguard.toml').read_text())['ste100']
    actual={path for path in plan['markdown_files'] if Path(path).is_file()}
    for entry in plan['comment_targets']:
        for ext in entry['extensions']:
            actual.update(str(p) for p in Path(entry['dir']).rglob('*'+ext))
    for roots,ext in [('sysml_doc_roots','.sysml'),('python_roots','.py')]:
        for root in map(Path,plan[roots]):
            actual.update(str(p) for p in ([root] if root.is_file() else root.rglob('*'+ext)))
    require(actual==planned and len(actual)==26,'language inventory')
    require(re.fullmatch(rb'ASD-STE100 check passed \(26 files, [1-9]\d* sentences checked\)\.',output.strip()),
            'language inventory')


def testing_plan(text):
    """@satisfies REQ-WS-000-194 REQ-WS-000-189. Pin the independent previous plan."""
    archive=Path(ARCHIVE).read_bytes().split(b'## vanguard.toml\n\n',1)[1]
    raw=archive.split(b'~~~~~~~~\n',2)[1]
    require(hashlib.sha256(raw).hexdigest()=='2b9a343c2550f6aa4a7a7fe8cfd17923ca25fb6583a3c16fe807573906deaeb3',
            'incorrect archived testing plan')
    expected=tomllib.loads(raw.decode().replace('min_tests = 332','min_tests = 373'))
    for gate in expected['testing']['gates']:
        if gate['id']=='compiler_ctest':
            gate['label']='compiler'
    expected['hooks']={
        'build_dir':'build',
        'pre_commit':{'gates':['format','ste100','code-standards']},
        'commit_msg':{'gates':['commit-report']},
        'pre_push':{'gates':['sysml-verify']},
    }
    current=tomllib.loads(text)
    require(json.dumps(current,sort_keys=True)==json.dumps(expected,sort_keys=True),'incorrect testing plan')


def audit_draft(root: Path):
    """Check the exact issue before the proof run. No release authority.
    @satisfies REQ-WS-000-048 REQ-WS-000-162 REQ-WS-000-196
    """
    testing_plan(Path("vanguard.toml").read_text())
    raw_bytes = (root / 'WS-000.md').read_bytes()
    require(b'\r' not in raw_bytes, 'criterion line ending')
    text = raw_bytes.decode('utf-8')
    require(text.startswith('# `WS-000` · How to write and change Warspite standards\n\n'
                            '**Issue 0.16 · Draft**\n') and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    raw = extract(text, 'WS-000')
    require(set(raw) == {str(i) for i in range(1, len(SERIALS)+1)}, 'wrong clause set')
    register = decode_record((root / REGISTER).read_bytes())
    history(root, text, raw, register)
    comparison_record(root,register)
    replacement_order(text,register)
    content(text)
    rules = references(text, (root / MODEL).read_text(), 'WS-000', '0.16', 'WS-000.md')
    criteria(text, register, rules)
    bindings(root, rules, register)
    for entry in register['entries'].values():
        cases = entry['cases']
        require(type(entry['assertions']) is int,'wrong assertion count')
        require(len({case['id'] for case in cases}) == len(cases) == entry['assertions'] > 0
                and all(meaningful(case['id']) for case in cases), 'invalid assertion identifiers')
    require(hashlib.sha256(raw_bytes).hexdigest() == register['text'], 'unregistered source change')
    for operation, cases in {'version':range(6), 'release':range(1,5)}.items():
        items = 'Input Execution Result Limit Error Verification'.split()
        keys = [(operation, str(i), item) for i in cases for item in items]
        coverage(keys, [((operation, case, item), value, '')
                        for case, row in register['operations'][operation].items()
                        for item, value in row.items()])
    validate_operations(register['operations'],register['examples'])
    validate_limits(register)
    archive=(root/ARCHIVE).read_bytes().split(b'## verification/ws000-register.json\n\n',1)[1]
    prior=decode_record(archive.split(b'~~~~~~~~\n',2)[1])
    for key,entry in register['entries'].items():
        require(json.dumps(entry['cases'],sort_keys=True)==json.dumps(
            prior['entries'][entry.get('replaces',key)]['cases'],sort_keys=True),'permanent case')
    from verification.contracts import verify_plan
    verify_plan(register,prior)
    validate_release_samples(register)
    validate_outputs(register)
    validate_conflicts(register)
    return {key for key, _ in rules.values()}


def correction_matches(register,item):
    """@satisfies REQ-WS-000-190"""
    entries=register['entries']
    old=item.get('previous_criteria',[])
    refs=item.get('criteria',[])
    links={k:v for e in entries.values() for k,v in e['changes']['correspondence'].items()}
    changed={b for e in entries.values() for _,b in e['changes']['changed']}
    if refs!=[ref for ref in links if ref in refs] or not set(refs)<=links.keys() or old!=[a for b in refs for a in links[b]]:
        return False
    parts=re.split(r'^## (\d+)\. [^\n]+\n',Path('WS-000.md').read_text(),flags=re.M)
    texts={body.split('`')[1]+'/'+str(i):part for sec,body in zip(parts[1::2],parts[2::2],strict=True)
           for i,part in enumerate(blocks(body,sec),1)}
    return bool(changed.intersection(refs)) and item.get('correction')=='\n\n'.join(texts[b] for b in refs if b in changed)


def validate_conflicts(register):
    """@satisfies REQ-WS-000-190"""
    old = {ref for e in register['entries'].values() for ref in e.get('previous_criteria',[])}
    current = {ref for e in register['entries'].values() for ref in e['criterion_digests']}
    for conflict in register['conflicts']:
        require(correction_matches(register,conflict),'unresolved conflict')
        previous = set(conflict.get('previous_criteria',[]))
        require(len(previous)>=2 and previous<=old and conflict.get('criteria')
                and set(conflict['criteria'])<=current and conflict.get('source')==register['history']['0.15']['digest']
                and conflict.get('corrected')==register['text'] and person(conflict.get('editor'))
                and meaningful(conflict.get('correction')) and conflict.get('resolution')=='corrected',
                'unresolved conflict')
    check_proposal(register,old,current)


def check_proposal(register,old,current):
    """@satisfies REQ-WS-000-190"""
    proposal = register['draft_conflict']
    require(proposal['source']==register['history']['0.15']['digest'] and proposal['corrected']==register['text']
            and proposal['previous_criteria']==['REQ-WS-000-191/14','REQ-WS-000-191/16']
            and set(proposal['previous_criteria'])<=old and set(proposal['criteria'])<=current
            and proposal['criteria']==['REQ-WS-000-201/14','REQ-WS-000-201/16']
            and correction_matches(register,proposal) and proposal['status']=='pending editor decision',
            'incorrect draft conflict')


def draft_resolution(source,corrected,decision):
    """Compare a separate resolution with two revisions of the same issue.
    @satisfies REQ-WS-000-190"""
    old,new = extract(source.decode(),'WS-000'),extract(corrected.decode(),'WS-000')
    require(source!=corrected and old.keys()==new.keys() and
            source.splitlines()[2]==corrected.splitlines()[2],'different issue')
    require(person(decision['editor']) and meaningful(decision['correction'])
            and decision['resolution']=='corrected','unresolved conflict')
    affected = []
    orders=[]
    for raw,field,refs in [(source,'source','previous_criteria'),(corrected,'corrected','criteria')]:
        parts = re.split(r'^## (\d+)\. [^\n]+\n',raw.decode(),flags=re.M)
        rules = extract(raw.decode(),'WS-000')
        keys = {rules[sec][0]+'/'+str(i):block for sec,body in zip(parts[1::2],parts[2::2],strict=True)
                for i,block in enumerate(blocks(body,sec),1)}
        require(hashlib.sha256(raw).hexdigest()==decision[field] and set(decision[refs])<=keys.keys()
                and len(set(decision[refs]))>=(2 if field=='source' else 1),'conflict revision')
        affected.append({ref:keys[ref] for ref in decision[refs]})
        orders.append([k for k in keys if k in decision[refs]])
    before,after = affected
    require(decision['criteria']==decision['previous_criteria'] and len(after)==len(decision['criteria']), 'unrelated correction')
    require(orders==[list(before),list(after)],'incorrect source order')
    require(any(text != before[key] for key,text in after.items()),'unchanged conflict')
    require(decision['correction']=='\n\n'.join(t for k,t in after.items() if t!=before[k]),'correction text')


OUTPUTS = {'document': 'Source reference', 'identifier': 'Identifier decision', 'obligation': 'Requirement sentence', 'complete': 'Operation table', 'writing': 'Language check', 'matching': 'Source link', 'evidence': 'Evidence link', 'proof': 'Proof result', 'change': 'Change record', 'release': 'Eligibility decision', 'version': 'Version selection', 'partition': 'Case result', 'executed': 'Assertion record', 'domain': 'Solver log', 'appointed': 'Appointment decision', 'stages': 'Run receipt', 'authority': 'Conflict resolution', 'closure': 'Accepted events', 'duty': 'Duty decision', 'language': 'Passage decision', 'launch_plan': 'Launch comparison', 'audit': 'Audit copy'}


def validate_outputs(register):
    """@satisfies REQ-WS-000-160 REQ-WS-000-202"""
    for row in register['entries'].values():
        require(meaningful(row['output']),'missing first output')
    key = 'REQ-WS-000-048'
    entry = register['entries'][key]
    example = register['encoding'][4]['record'][key]
    require(example['output']==entry['output'] and example['action']==entry['sentence']
            and example['criteria']==dict.fromkeys(entry['criterion_digests'],'approve')
            and type(example['count']) is int and example['count']==1 and meaningful(example['reason']),
            'wrong duty example')
    require(all(row['output']==OUTPUTS[row['owner']] for row in register['entries'].values()),'owner output')


def validate_limits(register):
    """@satisfies REQ-WS-000-194"""
    limits = register['limits']
    boundary_targets(register,limits)
    names = [case['id'] for row in register['entries'].values() for case in row['cases']]
    names.extend(register['boundary_examples'])
    require(all(map(visible,names)),'case name')
    require(len(names)==len(set(names)),'duplicate case')
    require(visible(limits['solver_time'].get('exclusion')) and
            visible(limits['version_components'].get('upper_exclusion')),'boundary exclusion')
    for key,limit in [('review_integer',2**63-1),('passage_bytes',len(Path('WS-000.md').read_bytes()))]:
        row = limits[key]
        require(type(row['lower']) is int and type(row['upper']) is int
                and all(type(v) is int for v in row['values']) and row==dict(lower=0,upper=limit,test='test_08_boundary',values=[-1,0,1,limit-1,limit,limit+1])
                and 'test_ws000.Rules.test_08_boundary' in register['tests']['draft'],'incorrect boundary')
    table = {case['id']:case for entry in register['entries'].values() for case in entry['cases']}
    range_cases(limits,table)
    adjacent_cases(register,limits,table)


def boundary_targets(register,limits):
    """@satisfies REQ-WS-000-194"""
    for row in limits.values():
        for field in ('lower','upper','count','milliseconds'):
            if field in row:
                require(type(row[field]) is int, 'incorrect boundary')
    targets = {'reference':'document','instruction_words':'writing','description_words':'writing',
               'paragraph_sentences':'writing','single_case':'partition','reviewers':'boundary_examples',
               'version_components':'boundary_examples','digest_digits':'boundary_examples'}
    owners = {entry['owner']:entry['cases'] for entry in register['entries'].values()}
    for key,target in targets.items():
        row = limits[key]
        cases = ({c['id'] for c in owners[target]} if target in owners else register['boundary_examples'].keys())
        require(row['test']=='test_'+target and set(row['cases'])<=cases
                and 'test_ws000.Rules.'+row['test'] in register['tests']['draft'],'wrong boundary target')


def range_cases(limits,table):
    """@satisfies REQ-WS-000-194"""
    for name, field, upper, flag in [('instruction_words','words',20,True),
                                     ('description_words','words',25,False),
                                     ('paragraph_sentences','sentences',6,None),
                                     ('reference','recorded',2**256,None)]:
        row = limits[name]
        require(row['lower'] == 1 and row['upper'] == upper, 'incorrect boundary')
        for case_id, value in zip(row['cases'],(0,1,2,upper-1,upper,upper+1),strict=True):
            case = table[case_id]
            inputs = case['input']
            require(inputs[field] == value and (flag is None or inputs['instruction'] is flag)
                    and case['expected'] is (1 <= value <= upper), 'wrong boundary case')


def adjacent_cases(register,limits,table):
    """@satisfies REQ-WS-000-194"""
    require(set(limits) == {'reference','instruction_words','description_words','paragraph_sentences',
                            'digest_digits','single_case','reviewers','version_components','solver_time','review_integer','passage_bytes'},
            'boundary inventory')
    for name, field, count in [('digest_digits','digits',64),('reviewers','count',2),
                               ('version_components','minor',0),('single_case','cases',1)]:
        for case_id, value in zip(limits[name]['cases'],range(count-1,count+2),strict=True):
            case = table.get(case_id) or register['boundary_examples'][case_id]
            require(type(case['input'][field]) is int and case['input'][field]==value
                    and case['expected'] is (value==count or (name=='version_components' and value>0)),
                    'incorrect boundary example')
    require(limits['digest_digits']['count'] == 64 and limits['single_case']['count'] == 1
            and limits['reviewers']['count'] == 2 and limits['version_components']['lower'] == 0
            and limits['solver_time']['milliseconds'] == 2000, 'incorrect boundary')


def check_version_fields(state,row):
    """@satisfies REQ-WS-000-128"""
    labels = (
        'No assignment, base 0.0.',
        'Revision of an open assignment.',
        'New draft before a release.',
        'Compatible new draft after release.',
        'Incompatible new draft after release.',
        'Incorrect syntax, state or base.',
    )
    require(row['Input']==labels[state]+' The base is a pair of nonnegative integers unless the input is incorrect.'
            and row['Execution']=='Read assignment history. Select the state before arithmetic.'
            and row['Limit']=='No machine bound. Reject negative components or a zero base outside state 0.'
            and row['Error']=='Reject syntax before state and state before arithmetic. Preserve history.','version operation fields')


def validate_operations(operations, examples):
    """@satisfies REQ-WS-000-128"""
    formulas = ['0.1', 'major.minor', 'major.(minor+1)', 'major.(minor+1)', '(major+1).0', 'error']
    require(set(examples)==set(map(str,range(6))), 'version example count')
    for state, formula in enumerate(formulas):
        row = operations['version'][str(state)]
        check_version_fields(state,row)
        sample = examples[str(state)]
        base, result = sample['base'], sample['result']
        for pair in ([base,result] if state < 5 else [base]):
            require(type(pair) is list and len(pair)==2 and all(type(v) is int for v in pair),
                    'version example type')
        if state == 5:
            require(result == 'error' and base == [1,2] and version_state('released',True,True,False)==5
                    and row['Verification']=='Reject a revision of a released issue.', 'version example error')
        else:
            require(version(*base,*result,state) and row['Verification'] ==
                    f'Test {base[0]}.{base[1]} for {result[0]}.{result[1]}.', 'version example mismatch')
        require(row['Result'] == formula + ' with unchanged input history', 'version operation result')
    check_release_operations(operations)


def check_release_operations(operations):
    """@satisfies REQ-WS-000-128"""
    for number in range(1, 5):
        row = operations['release'][str(number)]
        require(row['Execution']=='Read evidence first. On success, record the submission and valid events before publication. Apply section 10.'
                and row['Limit']=='One complete run, two different reviewers, zero open defects. Reject any shortfall.'
                and row['Error']=='Preserve the source. On history failure, deny permission without a new event. On publication failure, keep the saved history.',
                'release operation fields')
        actual = priority(number == 1, number == 2, number == 3)
        action = 'Block permission.' if actual < 4 else 'Permit the editor to issue the record.'
        require(row['Result'] == f'Write priority {actual}. {action}' and
                row['Verification'].endswith(f'Expect priority {actual}.'), 'release operation result')


def validate_release_samples(register):
    """@satisfies REQ-WS-000-128"""
    labels = ['bad evidence','good evidence and bad reviews',
              'good evidence and reviews with an open or lost defect','complete evidence, approvals and closure']
    require(set(register['release_examples'])==set('1234'),'release example count')
    for index,label in enumerate(labels,1):
        sample = register['release_examples'][str(index)]
        require(set(sample)=={'flags','source','history','permission'},'release operation fields')
        flags = sample['flags']
        require(type(flags) is list and len(flags)==3 and all(type(v) is bool for v in flags),
                'release flag type')
        result = priority(*flags)
        row = register['operations']['release'][str(index)]
        require(result==index and flags==[index==i for i in (1,2,3)]
                and row['Input']=='File records and history with '+label
                and row['Verification']==f'Test {label}. Expect priority {result}.'
                and sample['permission'] is (result==4) and sample['source']=='unchanged'
                and sample['history']==('unchanged' if result==1 else 'retain submission'),
                'release operation result')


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


def priority(bad_evidence, bad_review, defect):
    """@satisfies REQ-WS-000-198 REQ-WS-000-196"""
    return next(i for i, flag in enumerate((bad_evidence, bad_review, defect, True), 1) if flag)
