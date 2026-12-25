# Issue 0.2 · frozen source and evidence

## models/sysml/drafting_requirements.sysml

`c5b21a318d913882e15575b3c723e0da54366b8145fcb76d5622533e1d67d7b3`

````
package DraftingRequirements {
    doc /* Requirements for the preparation of Warspite standards. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-000-011'> DocumentControl {
        doc /* The editor must give each revision a reference to its exact text. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "1";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-002'> PermanentIdentifier {
        doc /* Each requirement must have a permanent identifier that no other requirement uses. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "2";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-003'> SingleObligation {
        doc /* Each requirement must give one obligation in one sentence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "3";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-004'> TechnicalContent {
        doc /* The author must specify the result of each operation for all input conditions. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "4";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-005'> WritingRules {
        doc /* The author must obey the rules of Simplified Technical English, Issue 9. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "5";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-006'> ExactReference {
        doc /* Each requirement in the model must refer to exactly one matching requirement in the applicable issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "6";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-017'> EvidenceTrace {
        doc /* The verifier must connect each requirement to the evidence for its own acceptance decision. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "7";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-018'> ProofResults {
        doc /* The verifier must demonstrate that each proof detects a fault in its decision function. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "8";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-019'> ChangeRecord {
        doc /* The editor must connect each change record to the exact previous issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "9";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-020'> ReleaseDecision {
        doc /* The editor must prevent release without approval of the exact text and evidence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.2";
            clause = "10";
            normType = "must";
            uri = "WS-000.md";
        }
    }
}

````

## models/sysml/drafting_verification.sysml

`e133ffd4c6f6e15269a99335b249bfbe2a63161d4389630f7e6dff0b8c5cfa76`

````
package DraftingVerification {
    doc /* Verification of the rules for Warspite standards. */
    private import VanguardNormative::*;

    verification def VerifyDocumentControl {
        doc /* This trace identifies the check, proof and test for section 1. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-011";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyPermanentIdentifier {
        doc /* This trace identifies the check, proof and test for section 2. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-002";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifySingleObligation {
        doc /* This trace identifies the check, proof and test for section 3. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-003";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyTechnicalContent {
        doc /* This trace identifies the check, proof and test for section 4. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-004";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyWritingRules {
        doc /* This trace identifies the check, proof and test for section 5. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-005";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyExactReference {
        doc /* This trace identifies the check, proof and test for section 6. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-006";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyEvidenceTrace {
        doc /* This trace identifies the check, proof and test for section 7. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-017";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyProofResults {
        doc /* This trace identifies the check, proof and test for section 8. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-018";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyChangeRecord {
        doc /* This trace identifies the check, proof and test for section 9. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-019";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyReleaseDecision {
        doc /* This trace identifies the check, proof and test for section 10. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-020";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }
}

````

## verification/ws000.py

`e966df1216c4ccf70695544b1fdc4b377feb330bc139dbec7abf4a247e10ad08`

````
"""WS-000 draft checks and decision predicates used directly by the solver."""
import ast
import hashlib
import re
from datetime import date
from pathlib import Path

from verification.standard import fields, require

PREVIOUS = 'history/WS-000/0.1/WS-000.md'
PRIOR_DIGEST = '8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd'
STE = 'https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf'
MODEL = 'models/sysml/drafting_requirements.sysml'
TRACES = 'models/sysml/drafting_verification.sysml'
PROOFS = 'verification/smt/ws000.py'
TESTS = 'test_ws000.py'
COMPONENT = 'verification/ws000.py'
INPUTS = ('WS-000.md', PREVIOUS, MODEL, TRACES, PROOFS, TESTS, COMPONENT)
# Position is the clause, not the permanent serial number.
SERIALS = (11, 2, 3, 4, 5, 6, 17, 18, 19, 20)
NAMES = ('document', 'identifier', 'obligation', 'complete', 'writing',
         'matching', 'evidence', 'proof', 'change', 'release')


def document(major, minor, next_major, next_minor, breaking):
    """@satisfies REQ-WS-000-011"""
    return ((major >= 0) & (minor >= 0) &
            ((breaking & (next_major > major) & (next_minor == 0)) |
             ((breaking == False) & (next_major == major) & (next_minor > minor))))


def identifier(count, previous_owner, owner, retired):
    """@satisfies REQ-WS-000-002"""
    return ((count == 1) & (owner > 0) & (retired == False)
            & ((previous_owner == 0) | (previous_owner == owner)))


def wording(sentences, mandatory, other):
    """@satisfies REQ-WS-000-003"""
    return (sentences == 1) & (mandatory == 1) & (other == 0)


def obligation(sentences, mandatory, other, duties):
    """@satisfies REQ-WS-000-003"""
    return (duties == 1) & wording(sentences, mandatory, other)


def complete(specified, excluded, reasons, essential):
    """Per key, with exclusions subject to technical review.
    @satisfies REQ-WS-000-004
    """
    return ((specified >= 0) & (excluded >= 0) & (specified + excluded == 1)
            & (reasons == excluded) & ((essential == False) | (excluded == 0)))


def writing(instruction, words, sentences):
    """@satisfies REQ-WS-000-005"""
    return ((words > 0) & (words <= 25) & ((instruction == False) | (words <= 20))
            & (sentences > 0) & (sentences <= 6))


def matching(source_count, model_count, differences):
    """@satisfies REQ-WS-000-006"""
    return (source_count == 1) & (model_count == 1) & (differences == 0)


def evidence(traces, owner, proof_owner, test_owner):
    """@satisfies REQ-WS-000-017"""
    return (traces == 1) & (owner > 0) & (proof_owner == owner) & (test_owner == owner)


def proof(counterexample, witness, fault):
    """@satisfies REQ-WS-000-018"""
    return (counterexample == -1) & (witness == 1) & (fault == 1)


def change(previous, expected, missing, extra):
    """@satisfies REQ-WS-000-019"""
    return (previous == expected) & (missing == 0) & (extra == 0)


def release(text, report, language_text, language_report, tech_text, tech_report, defects, passed):
    """@satisfies REQ-WS-000-020"""
    return ((text > 0) & (report > 0) & (text == language_text) & (text == tech_text)
            & (report == language_report) & (report == tech_report) & (defects == 0) & passed)


def eligible(baseline, reviews, defects):
    """Evaluate records supplied by the editor. This does not authenticate reviewers.
    @satisfies REQ-WS-000-020
    """
    if len(reviews) != 2 or not isinstance(defects, list):
        return False
    try:
        roles = {row['role']: row for row in reviews}
        if set(roles) != {'language', 'technical'} or baseline['passed'] is not True:
            return False
        if len({row['name'].strip().casefold() for row in reviews}) != 2:
            return False
        for row in reviews:
            if not row['name'].strip() or row['decision'] != 'approve':
                return False
            date.fromisoformat(row['date'])
        keys = []
        for row in (baseline, roles['language'], roles['technical']):
            for field in ('text', 'evidence'):
                if not re.fullmatch('[0-9a-f]{64}', row[field]):
                    return False
                keys.append(int(row[field], 16))
        return release(*keys, len(defects), True)
    except (KeyError, AttributeError, TypeError, ValueError):
        return False


def words(sentence):
    """Count the notation used in this draft. Reviewers resolve other forms.
    @satisfies REQ-WS-000-005
    """
    sentence = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', sentence)
    sentence = re.sub(r'`[^`]+`|\([^()]*\)', 'token', sentence)
    return len(re.findall(r"\w+(?:[-.'’]\w+)*|[+×=<>≤≥]", sentence))


def prose(text):
    """Apply limits to paragraphs and list items, including unnumbered commands.
    @satisfies REQ-WS-000-005
    """
    commands = ('add apply compare correct count define divide do enter examine find get give '
                'identify include increase issue keep list name obtain put record reject remove '
                'run save separate set show state stop test use write').split()
    for paragraph in re.split(r'\n\s*\n|\n(?=(?:- |\d+\. ))', text.strip()):
        if paragraph.startswith(('#', '|', '`REQ-')):
            continue
        plain = re.sub(r'^(?:- |\d+\. )', '', paragraph).strip('* ')
        sentences = re.split(r'(?<=[.!?])\s+', plain)
        for sentence in sentences:
            first = sentence.rsplit(', ', 1)[-1] if sentence.startswith(('If ', 'For ', 'After ')) else sentence
            verb = first.split()[0].lower() if first.split() else ''
            require(writing(verb in commands, words(sentence), len(sentences)),
                    f'text length outside limits: {sentence}')


def extract(text, document_id):
    """Read numbered clauses independently of the number of requirements.
    @satisfies REQ-WS-000-006 REQ-WS-000-003
    """
    sections = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    rules = {}
    for clause, body in zip(sections[1::2], sections[2::2]):
        found = re.match(r'\n`(REQ-' + re.escape(document_id) + r'-\d{3,})`\n\n\*\*(.+)\*\*\n', body)
        require(found and clause not in rules, f'bad section {clause}')
        rules[clause] = found.groups()
    require(rules and len(rules) == len(re.findall('^## ', text, re.M)), 'missing section')
    return rules


def references(text, model, document_id, version, filename):
    """Compare the complete model with the requirement sentences in the source.
    @satisfies REQ-WS-000-006 REQ-WS-000-003
    """
    rules = extract(text, document_id)
    entries = re.findall(r"requirement def <'([^']+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                         r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(rules) == len(entries) == model.count('requirement def'), 'model count')
    ids = [key for key, _ in rules.values()]
    require(len(set(ids)) == len(ids), 'duplicate identifier')
    for section, (key, sentence) in rules.items():
        tokens = re.findall(r'\b[\w-]+\b', sentence.lower())
        require(wording(len(re.findall(r'[.!?]', sentence)), tokens.count('must'),
                        sum(tokens.count(v) for v in ('shall', 'should', 'might', 'may')))
                and sentence.endswith('.'), f'invalid wording {key}')
        require(not re.search(r'\b(?:and|or) (?:delete|write|create|send|release|reject|approve)\b',
                              sentence.lower()), f'independent actions in {key}')
        expected = {'standard': document_id, 'clause': section, 'volume': version,
                    'normType': 'must', 'uri': filename}
        rows = [(doc.strip(), fields(block)) for rid, doc, block in entries if rid == key]
        require(matching(ids.count(key), len(rows), sum(row != (sentence, expected) for row in rows)),
                f'wrong reference or text for {key}')
    return rules


def coverage(expected, rows):
    """Each row supplies a key, value and exclusion reason.
    @satisfies REQ-WS-000-004
    """
    require(expected and {key for key, _, _ in rows} == set(expected), 'coverage mismatch')
    for key in expected:
        group = [(value, reason) for k, value, reason in rows if k == key]
        require(len(group) == 1, 'duplicate coverage')
        value, reason = group[0]
        require(complete(int(bool(value.strip())), int(not value.strip()), int(bool(reason.strip())),
                         key[-1] in ('Input', 'Result')), f'invalid coverage {key}')


def content(text):
    """Check the normative tables and the release prohibition.
    @satisfies REQ-WS-000-004 REQ-WS-000-005 REQ-WS-000-020
    """
    table = text.partition('| Item | Information for the reader |')[2].split('\n\n')[0]
    rows = re.findall(r'^\| (\w+) \| ([^|]+) \|$', table, re.M)
    keys = [('standard', 'template', item) for item in 'Input Execution Result Limit Error Verification'.split()]
    coverage(keys, [(('standard', 'template', item), value, '') for item, value in rows])
    require('| Instruction | 20 words |' in text and '| Descriptive sentence | 25 words |' in text
            and '| Paragraph | 6 sentences |' in text, 'incorrect instruction limit')
    require('An open defect prevents release.' in text, 'incorrect defect rule')
    require(re.findall(r'\[writing rules and dictionary\]\(([^)]+)\)', text) == [STE],
            'incorrect external reference')
    prose_only = re.sub(r'^`REQ-WS-000-\d+`\n\n\*\*[^\n]+\*\*$', '', text, flags=re.M)
    for line in prose_only.splitlines():
        if re.fullmatch(r'- (One obligation|Two obligations)\. “[^”]+”', line):
            continue
        require(not re.search(r'\bmust\b', line.replace('`must`', '').replace('`must not`', ''), re.I),
                'uncontrolled obligation')
    prose(text)


def history(text, previous, rules):
    """Use the first issue as the register of previous owners.
    @satisfies REQ-WS-000-019 REQ-WS-000-002 REQ-WS-000-011
    """
    digest = hashlib.sha256(previous).hexdigest()
    require(digest == PRIOR_DIGEST, 'wrong previous digest')
    old = extract(previous.decode(), 'WS-000')
    owners = {key: int(section) for section, (key, _) in old.items()}
    record = text.split('**Change record**')[-1].split('| --- | --- |')[-1]
    rows = re.findall(r'^\| ([^|\n]+) \| ([^|\n]+) \|$', record, re.M)
    data = dict(rows)
    require(len(rows) == len(data) == 9 and data.get('Issue') == '0.2'
            and data.get('Previous issue') == f'[0.1]({PREVIOUS})', 'incorrect revision')
    versions = [re.search(r'^\*\*Issue (\d+)\.(\d+) · Draft\*\*$', value, re.M)
                for value in (previous.decode(), text)]
    require(all(versions) and document(*(int(x) for v in versions for x in v.groups()), False),
            'invalid draft sequence')
    for field in ('Reason', 'Change', 'Compatibility'):
        require(data.get(field, '').strip(' .').lower() not in ('', 'none', 'tbd', 'n/a', 'todo', '-'),
                f'invalid {field.lower()}')
    groups = []
    for field in ('Retained with corrections', 'Retired', 'Replacements in the same order'):
        keys = re.findall(r'`(REQ-WS-000-\d+)`', data.get(field, ''))
        require(len(keys) == len(set(keys)), 'duplicate identifier in record')
        groups.append(keys)
    kept, retired, new = groups
    expected = {f'REQ-WS-000-{n:03}' for n in SERIALS}
    active = {key for key, _ in rules.values()}
    require(len(active) == len(rules), 'duplicate identifier')
    require(not active.intersection(retired), 'retired identifier')
    require(change(data.get('Previous digest'), f'`{digest}`', len(expected-active), len(active-expected)),
            'incorrect identifiers or previous digest')
    require(set(kept) == active.intersection(owners) and set(retired) == owners.keys()-active
            and set(new) == active-owners.keys() and len(new) == len(retired), 'incorrect change list')
    for section, (key, _) in rules.items():
        owner = int(section)
        require(identifier(1, owners.get(key, 0), owner, key in retired)
                and key == f'REQ-WS-000-{SERIALS[owner-1]:03}', 'wrong owner')
        if key in new:
            require(owners[retired[new.index(key)]] == owner and int(key.split('-')[-1]) > 10,
                    'incorrect replacement')


def bindings(root, rules):
    """Bind each trace to a specific function call, proof and executable test.
    @satisfies REQ-WS-000-017 REQ-WS-000-018
    """
    traces = (root / TRACES).read_text()
    rows = [fields(block) for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces)]
    require(len(rows) == len(rules), 'incorrect trace count')
    tree = ast.parse((root / PROOFS).read_text())
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == 'verify']
    tests = {node.name: node for node in ast.walk(ast.parse((root / TESTS).read_text()))
             if isinstance(node, ast.FunctionDef)}
    require(len(calls) == len(rules), 'proof binding count')
    for section, (key, _) in rules.items():
        number = int(section)
        name = NAMES[number-1]
        links = [row for row in rows if row.get('requirementId') == key]
        require(len(links) == 1 and links[0].get('component') == COMPONENT
                and links[0].get('runtimeTest') == TESTS, f'invalid trace {key}')
        require(links[0].get('smtProof') == PROOFS and links[0].get('status') == 'verified',
                f'missing decision proof {key}')
        matching_calls = [node for node in calls if ast.literal_eval(node.args[0]) == number]
        require(len(matching_calls) == 1 and ast.unparse(matching_calls[0].args[1]) == 'rules.'+name
                and '@satisfies '+key in globals()[name].__doc__, f'proof binding {key}')
        test = tests.get('test_'+name)
        require(test and ast.get_docstring(test) == key and any(
            isinstance(call, ast.Call) and ast.unparse(call.func) == 'w.'+name
            for call in ast.walk(test)), f'test binding {key}')
        proof_name = matching_calls[0].args[1].attr
        test_serial = int(ast.get_docstring(test).split('-')[-1])
        require(evidence(len(links), number, NAMES.index(proof_name)+1,
                         SERIALS.index(test_serial)+1), 'wrong link')


def audit_draft(root: Path):
    """Check the exact issue before the proof run. No release authority.
    @satisfies REQ-WS-000-011 REQ-WS-000-006 REQ-WS-000-020
    """
    text = (root / 'WS-000.md').read_text()
    require(text.startswith('# `WS-000` · How to write and maintain Warspite standards\n\n'
                            '**Issue 0.2 · Draft**\n') and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    raw = extract(text, 'WS-000')
    require(set(raw) == {str(i) for i in range(1, len(SERIALS)+1)}, 'wrong clause set')
    history(text, (root / PREVIOUS).read_bytes(), raw)
    content(text)
    rules = references(text, (root / MODEL).read_text(), 'WS-000', '0.2', 'WS-000.md')
    bindings(root, rules)
    return {key for key, _ in rules.values()}


def reviewed(baseline, record):
    """Use explicit review inputs. No decision defaults to approval.
    @satisfies REQ-WS-000-003 REQ-WS-000-020
    """
    keys = {f'REQ-WS-000-{serial:03}' for serial in SERIALS}
    duties = record.get('duties')
    return (isinstance(duties, dict) and duties.keys() == keys
            and all(type(count) is int and obligation(1, 1, 0, count) for count in duties.values())
            and isinstance(record.get('reviews'), list)
            and eligible(baseline, record['reviews'], record.get('defects')))

````

## verification/smt/ws000.py

`393e26b8929bb92b352e343807bdd81f4fe948ea87f170fe28d6fe7109af9e3b`

````
"""Vanguard entry point for WS-000 decision proofs and regression checks."""
import ast
import inspect
import json
import sys
import unittest
from pathlib import Path

import z3 as z

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from verification import ws000 as rules
import test_ws000

records = {}


def faulty_copy(function):
    """Remove the first comparison from a copy of a local predicate's return expression."""
    tree = ast.parse(inspect.getsource(function))
    body = tree.body[0].body[-1]
    if not isinstance(body, ast.Return):
        raise ValueError('Expected a decision expression')
    for node in ast.walk(body):
        for field, child in ast.iter_fields(node):
            if isinstance(child, ast.Compare):
                fault = ast.unparse(child)
                setattr(node, field, ast.copy_location(ast.Name(id='always', ctx=ast.Load()), child))
                scope = {'__builtins__': {}, 'always': z.BoolVal(True), 'wording': rules.wording}
                exec(compile(tree, '<WS-000 fault>', 'exec'), scope)
                return scope[function.__name__], fault
    raise ValueError('No comparison to remove')


def query(expr):
    solver = z.Solver()
    solver.set(timeout=2000)
    solver.add(expr)
    result = solver.check()
    if result == z.unsat:
        return -1, {}
    if result != z.sat:
        raise ValueError(solver.reason_unknown())
    model = solver.model()
    return 1, {str(x): str(model[x]) for x in model}


def verify(section, function, inputs, reject):
    name = rules.NAMES[section-1]
    key = f'REQ-WS-000-{rules.SERIALS[section-1]:03}'
    if function is not getattr(rules, name) or key in records:
        raise ValueError(f'wrong function or repeated proof {key}')
    accept = function(*inputs)
    mutant, removed = faulty_copy(function)
    disagreement, example = query(accept == reject)
    witness, valid = query(z.And(accept, z.Not(reject)))
    # Keep the domain and original property fixed. Only the implementation changes.
    fault, counterexample = query(z.And(mutant(*inputs), reject, z.Not(accept)))
    results = [disagreement, witness, fault]
    if results != [-1, 1, 1] or not rules.proof(*results):
        raise ValueError(f'{key} failed {results} {example}')
    records[key] = dict(section=section, function=name, test='test_'+name,
                        expected=[-1, 1, 1], actual=results, valid=valid,
                        arguments=dict(zip(inspect.signature(function).parameters, map(str, inputs))),
                        removed=removed, counterexample=counterexample)


ids = rules.audit_draft(ROOT)
a, b, c, d, e, f, g = z.Ints('a b c d e f g')
p = z.Bool('p')
verify(1, rules.document, (a, b, c, d, p),
       z.Or(a < 0, b < 0, z.If(p, z.Or(c <= a, d != 0), z.Or(c != a, d <= b))))
verify(2, rules.identifier, (a, b, c, p),
       z.Or(a != 1, c <= 0, z.And(b != 0, b != c), p))
verify(3, rules.obligation, (a, b, c, d),
       z.Or(a != 1, b != 1, c != 0, d != 1))
verify(4, rules.complete, (a, b, c, p),
       z.Not(z.Or(z.And(a == 1, b == 0, c == 0),
                  z.And(z.Not(p), a == 0, b == 1, c == 1))))
verify(5, rules.writing, (p, a, b),
       z.Or(a < 1, b < 1, b > 6, a > z.If(p, 20, 25)))
verify(6, rules.matching, (a, b, c),
       z.Or(a != b, a != 1, c != 0))
verify(7, rules.evidence, (a, b, c, d),
       z.Or(a != 1, b <= 0, c != d, d != b))
verify(8, rules.proof, (a, b, c),
       z.Or(a != -1, b != 1, c != 1))
verify(9, rules.change, (a, b, c, d),
       z.Or(a != b, c != 0, d != 0))
verify(10, rules.release, (a, b, c, d, e, f, g, p),
       z.Or(a <= 0, b <= 0, a != c, c != e, b != d, d != f, g != 0, z.Not(p)))

if records.keys() != ids:
    raise ValueError('Incomplete decision proofs')
suite = unittest.defaultTestLoader.loadTestsFromModule(test_ws000)
result = unittest.TextTestRunner().run(suite)
if not result.wasSuccessful() or result.skipped or result.expectedFailures:
    raise ValueError('WS-000 regression failed')
target = ROOT / 'build/verification/ws000-proofs.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(dict(proofs=records, regressions=result.testsRun), indent=2) + '\n')

````

## verification/record.py

`6aa6ce19d675dd88841520f677ed885b6de09f77a83c3e4776f9ee27eb8ed459`

````
"""WS-000 sections 1, 7, 9 and 10. Bind a completed run to its inputs."""
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

from verification.ws000 import audit_draft, reviewed

CHECKS = ['standard', 'ste100', 'regression', 'sysml-verify', 'conformance']
directory = Path('build/verification')
report = directory / 'ws000-evidence.json'
start = directory / 'ws000-start.json'
proofs = directory / 'ws000-proofs.json'
decision = directory / 'ws000-decision.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    files = [Path(name) for name in ('WS-000.md', 'SPEC.md', 'CMakeLists.txt', 'Doxyfile',
                                      'vanguard.toml', 'verify.sh', 'test_ws000.py',
                                      'test_foundations.py', 'test_warspite.py')]
    for folder in ('models', 'src', 'verification', 'examples', 'history'):
        files.extend(path for path in Path(folder).rglob('*') if path.is_file()
                     and '__pycache__' not in path.parts and path.name != 'decisions.json')
    return {str(path): digest(path.read_bytes()) for path in sorted(files)}


def versions():
    tools = json.loads(Path('verification/toolchain.lock').read_text())['tools']
    result = {key: data['version'] for key, data in tools.items()}
    result['python'] = platform.python_version()
    for name in ('node', 'doxygen', 'cmake'):
        result[name] = subprocess.check_output([name, '--version'], text=True).splitlines()[0]
    vg = Path(os.environ.get('VANGUARD_DIR', '../Vanguard'))
    result['vanguard'] = digest(b''.join(f.read_bytes() for f in [vg/'vanguard.py', *sorted((vg/'vanguard').glob('*.py'))]))
    for folder in ['build', 'build/sanitised'] if os.getenv('WARSPITE_SANITISE') == 'ON' else ['build']:
        cache = Path(folder, 'CMakeCache.txt').read_text().splitlines()
        compiler = next(line.split('=', 1)[1] for line in cache if line.startswith('CMAKE_CXX_COMPILER:'))
        result[folder] = subprocess.check_output([compiler, '--version'], text=True).splitlines()[0]
    return result


def finish():
    inputs = snapshot()
    if json.loads(start.read_text()) != inputs:
        raise SystemExit('Verification inputs changed during this run')
    # The shell reaches this point only after every selected stage returns success.
    sanitised = os.getenv('WARSPITE_SANITISE') == 'ON'
    evidence = dict(issue='0.2', inputs=inputs, versions=versions(),
                    sanitised=sanitised, asan_options=os.getenv('ASAN_OPTIONS', ''),
                    results=json.loads(proofs.read_text()),
                    checks=CHECKS
                    + (['sanitised'] if sanitised else []))
    report.write_text(json.dumps(evidence, indent=2, sort_keys=True) + '\n')
    start.unlink()


def evaluate():
    decision.unlink(missing_ok=True)
    current = snapshot()
    raw = report.read_bytes()
    data = json.loads(raw)
    if current != data['inputs'] or data['results'] != json.loads(proofs.read_text()):
        raise SystemExit('Stale evidence. Run sh verify.sh again.')
    rows = data['results']['proofs']
    passed = (data['sanitised'] is True and data['checks'] == CHECKS + ['sanitised']
              and rows.keys() == audit_draft(Path('.')) and data['results']['regressions'] > 0
              and all(row.get('actual') == [-1, 1, 1] for row in rows.values()))
    baseline = dict(text=current['WS-000.md'], evidence=digest(raw), passed=passed)
    records = json.loads(Path('verification/decisions.json').read_text())
    ready = reviewed(baseline, records)
    outcome = dict(**baseline, eligible=ready, review_record=records)
    decision.write_text(json.dumps(outcome, indent=2) + '\n')
    print('WS-000 release eligibility:', 'eligible for editor review' if ready else 'blocked')
    return ready


if __name__ == '__main__':
    mode, = sys.argv[1:]
    directory.mkdir(parents=True, exist_ok=True)
    if mode == 'start':
        for path in (report, decision, proofs):
            path.unlink(missing_ok=True)
        start.write_text(json.dumps(snapshot()))
    elif mode == 'finish':
        finish()
        evaluate()
    elif mode == 'review':
        if not evaluate():
            sys.exit(1)
    else:
        sys.exit('Expected start, finish or review')

````

## verification/standard.py

`b369eec764c8d0f288b32af910fa8de1c54947f3806fc41943190797d31ea5e8`

````
"""Check the Warspite-specific standard links before Vanguard validates SysML."""
import re
import sys
import tomllib
import unittest
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(block):
    return dict(re.findall(r"'?(\w+)'?\s*=\s*\"([^\"]*)\"\s*;", block))


def read_contract(spec, model):
    version = re.search(r'^# Warspite ([0-9.]+) ', spec)
    require(version, 'missing standard version')
    headings = re.findall(r'^#{2,3} (\d+(?:\.\d+)*)\.? ', spec, re.M)
    clauses = set(headings)
    require(len(clauses) == len(headings), 'duplicate standard clause')
    references = {}
    # Only the local, flat requirement profile is accepted. Vanguard checks syntax.

    blocks = re.findall(r"requirement def <'(REQ-WS-\d+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                        r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(blocks) == model.count('requirement def'), 'unsupported requirement format')
    for key, description, block in blocks:
        verbs = re.findall(r'\b(?:must|shall|should|may|might)\b', description.lower())
        require(verbs == ['must'], f'{key} must contain exactly one mandatory verb (must)')
        ref = fields(block)
        require(key not in references, f'duplicate {key}')
        require(ref.get('uri') == 'SPEC.md' and ref.get('standard') == 'Warspite'
                and ref.get('volume') == version[1] and ref.get('normType') == 'must',
                f'{key} references the wrong standard, version or modality')
        require(ref.get('clause') in clauses, f'{key} missing standard clause')
        references[key] = ref['clause']
    leaves = {c for c in clauses if not any(h.startswith(c + '.') for h in clauses)}
    missing = leaves - set(references.values()) - {'8'}
    require(not missing, f'clauses without requirements {sorted(missing)}')
    return clauses, references


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def audit(root):
    models = root / 'models/sysml'
    clauses, refs = read_contract((root / 'SPEC.md').read_text(),
                                 (models / 'warspite_requirements.sysml').read_text())
    inventory = tomllib.loads((root / 'verification/inventory.toml').read_text())['files']
    for path, links in inventory.items():
        require(links and set(links) <= clauses, f'invalid support references for {path}')
    from verification.ws000 import audit_draft
    drafting = audit_draft(root)
    known = set(inventory) | {"models/sysml/drafting_requirements.sysml",
                              "models/sysml/drafting_verification.sysml", "verification/ws000.py",
                              "verification/smt/ws000.py", "test_ws000.py"}
    tests = {"test_ws000.py": drafting}
    seen = set()
    traces = (models / 'warspite_verification.sysml').read_text()
    for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces):
        trace = fields(block)
        key = trace['requirementId']
        require(key in refs and key not in seen, f'unexpected trace {key}')
        seen.add(key)
        require(trace['status'] in ('runtime', 'verified'), f'incomplete evidence {key}')
        source = trace['component']
        require(source.startswith('src/compiler/') and source.endswith(('.cpp', '.hpp', '.h')),
                f'add a Vanguard symbol audit for {source}')
        known.add(source)
        test = trace['runtimeTest']
        tests.setdefault(test, set()).add(key)
        known.add(test)
        if trace['status'] == 'verified':
            proof = trace['smtProof']
            require(re.fullmatch(r'verification/smt/\w+\.py', proof), f'missing SMT proof {key}')
            known.add(proof)
    require(seen == refs.keys(), f'missing traces {refs.keys() - seen}')
    require(known == {p for p in known if (root / p).is_file()}, 'missing inventory or evidence file')
    for folder in root.iterdir():
        if folder.name in {'.git', '.agents', '.aws', '.codex', 'build', '__pycache__'}:
            continue
        for path in folder.rglob('*') if folder.is_dir() else [folder]:
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            if rel in known or rel in {'.gitignore', 'models/sysml/warspite_requirements.sysml',
                                      'models/sysml/warspite_verification.sysml'}:
                continue
            require(path.suffix == '.md' and not rel.startswith('src/'), f'untraced file {rel}')
    return tests


def run():
    root = Path(__file__).resolve().parents[1]
    tests = audit(root)
    suite = unittest.TestSuite()
    for path, required in tests.items():
        entries = unittest.defaultTestLoader.loadTestsFromName(Path(path).stem)
        covered = set()
        for case in cases(entries):
            tags = set(re.findall(r'REQ-WS-\d+(?:-\d+)?', case.shortDescription() or ''))
            require(tags and tags <= required, f'invalid test trace {case.id()}')
            covered.update(tags)
            suite.addTest(case)
        require(covered == required, f'missing executable tests {required - covered}')
    if '--check' in sys.argv:
        print(f'[PASS] Standard references and inventory checked, {suite.countTestCases()} linked tests')
        return
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()

````

## test_ws000.py

`0f6954aaa78feefe270df66f8fcc9a589a953dcfdd78e2a8a875f5e2deeaedd5`

````
"""Executable decisions and negative examples from the Issue 0.1 review."""
import shutil
import tempfile
import unittest
from pathlib import Path

from verification import ws000 as w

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

    def test_document(self):
        """REQ-WS-000-011"""
        self.assertTrue(w.document(0, 1, 0, 2, False))
        self.assertTrue(w.document(1, 2, 2, 0, True))
        self.assertFalse(w.document(1, 2, 1, 3, True))
        self.assertFalse(w.document(1, 2, 2, 1, True))
        self.assertFalse(w.document(1, 2, 1, 2, False))
        self.edit('**How to use this document**', 'The editor must release every draft.')
        self.reject('uncontrolled obligation')

    def test_identifier(self):
        """REQ-WS-000-002"""
        self.assertTrue(w.identifier(1, 3, 3, False))
        self.assertFalse(w.identifier(1, 3, 4, False))
        self.assertFalse(w.identifier(1, 3, 3, True))
        self.edit('REQ-WS-000-003', 'REQ-WS-000-001')
        self.reject('retired')

    def test_obligation(self):
        """REQ-WS-000-003"""
        self.assertTrue(w.obligation(1, 1, 0, 1))
        self.assertFalse(w.obligation(1, 1, 0, 2))
        for path in ['WS-000.md', 'models/sysml/drafting_requirements.sysml']:
            self.edit('give one obligation in one sentence', 'write a sentence and delete a test', path)
        self.reject('independent actions')

    def test_complete(self):
        """REQ-WS-000-004"""
        self.assertTrue(w.complete(1, 0, 0, False))
        self.assertFalse(w.complete(0, 0, 0, False))
        self.assertFalse(w.complete(1, 1, 1, False))
        self.assertFalse(w.complete(0, 1, 1, True))
        self.assertTrue(w.complete(0, 1, 1, False))
        self.edit('| Error | Causes, order of priority, visible effects and final state |', '')
        self.reject('coverage')
        self.edit('| Limit |', '| Input |')
        self.reject('coverage')

    def test_writing(self):
        """REQ-WS-000-005"""
        for instruction, limit in [(True, 20), (False, 25)]:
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
        """REQ-WS-000-006"""
        self.assertTrue(w.matching(1, 1, 0))
        for args in [(0, 1, 0), (1, 2, 0), (1, 1, 1)]:
            self.assertFalse(w.matching(*args))
        self.edit(w.STE, 'missing.pdf')
        self.reject('external reference')

    def test_evidence(self):
        """REQ-WS-000-017"""
        self.assertTrue(w.evidence(1, 4, 4, 4))
        self.assertFalse(w.evidence(1, 4, 10, 4))
        self.assertFalse(w.evidence(1, 4, 4, 10))
        path = 'verification/smt/ws000.py'
        self.edit('verify(4, rules.complete', 'verify(10, rules.complete', path)
        self.edit('verify(10, rules.release', 'verify(4, rules.release', path)
        self.reject('proof binding')

    def test_proof(self):
        """REQ-WS-000-018"""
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
        """REQ-WS-000-019"""
        self.assertTrue(w.change(1, 1, 0, 0))
        self.assertFalse(w.change(1, 2, 0, 0))
        self.assertFalse(w.change(1, 1, 1, 0))
        self.edit('The review found incorrect drafts that passed verification.', 'None')
        self.reject('reason')

    def test_release(self):
        """REQ-WS-000-020"""
        self.assertTrue(w.release(1, 2, 1, 2, 1, 2, 0, True))
        for index in range(8):
            values = [1, 2, 1, 2, 1, 2, 0, True]
            values[index] = 3 if index != 7 else False
            self.assertFalse(w.release(*values))
        self.edit('An open defect prevents release.', 'An open defect permits release.')
        self.reject('defect rule')

    def test_permission(self):
        """REQ-WS-000-020"""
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
        """REQ-WS-000-005"""
        self.edit('Save the counterexample.',
                  'Record the name of the author and the number of the applicable issue in the first column of the change record.')
        self.reject('length')

    def test_history(self):
        """REQ-WS-000-019"""
        self.edit('Keep the document identifier', 'Remove the document identifier', w.PREVIOUS)
        self.reject('previous digest')

    def test_coverage_keys(self):
        """REQ-WS-000-004"""
        keys = [('read', 'empty', item) for item in ('Input', 'Error', 'Result')]
        rows = [(key, 'specified', '') for key in keys]
        w.coverage(keys, rows)
        for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                    rows[:-1] + [(keys[-1], '', 'exclusion')]):
            with self.assertRaises(ValueError):
                w.coverage(keys, bad)

    def test_reference_pair(self):
        """REQ-WS-000-006"""
        text = '## 1. Title\n\n`REQ-EX-999-001`\n\n**The editor must sign.**\n'
        model = """requirement def <'REQ-EX-999-001'> Sign {
            doc /* The editor must sign. */
            @NormativeRef {
              standard = "EX-999"; clause = "1"; volume = "1.2";
              normType = "must"; uri = "example.md";
            }
        }"""
        w.references(text, model, 'EX-999', '1.2', 'example.md')
        for bad in ['', model + model, model.replace('sign.', 'sign!'), model.replace('1.2', '1.3')]:
            with self.assertRaises(ValueError):
                w.references(text, bad, 'EX-999', '1.2', 'example.md')

    def test_stale_decision(self):
        """REQ-WS-000-020"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        record = dict(reviews=reviews, defects=[], duties={key:1 for key in w.audit_draft(self.root)})
        self.assertTrue(w.reviewed(baseline, record))
        key = next(iter(record['duties']))
        record['duties'][key] = 2
        self.assertFalse(w.reviewed(baseline, record))
        record['duties'][key] = 1
        for bad in [dict(record, reviews=[]), dict(record, defects=['open']),
                    dict(record, duties={}), dict(record, reviews=[reviews[0], dict(reviews[1], date='')])]:
            self.assertFalse(w.reviewed(baseline, bad))

    def test_uncontrolled_bold(self):
        """REQ-WS-000-003"""
        self.edit('**How to use this document**', '**The editor must release every draft.**')
        self.reject('uncontrolled obligation')

    def test_wrong_test_owner(self):
        """REQ-WS-000-017"""
        self.edit('"""REQ-WS-000-004"""', '"""REQ-WS-000-020"""', 'test_ws000.py')
        self.reject('test binding')

    def test_review_inputs(self):
        """REQ-WS-000-020"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        for field in ('date','role','name','decision','text','evidence'):
            bad = reviews[1].copy()
            del bad[field]
            self.assertFalse(w.eligible(baseline, [reviews[0],bad], []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],decision='reject')], []))

    def test_review_files(self):
        """REQ-WS-000-020"""
        import contextlib
        import io
        import json
        from verification import record
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            record.directory.mkdir(parents=True)
            for filename in ('SPEC.md', 'CMakeLists.txt', 'Doxyfile', 'vanguard.toml',
                             'verify.sh', 'test_foundations.py', 'test_warspite.py'):
                shutil.copyfile(ROOT / filename, filename)
            results = {'proofs': {key: {'actual': [-1, 1, 1]} for key in w.audit_draft(self.root)},
                       'regressions': 20}
            record.proofs.write_text(json.dumps(results))
            data = {'inputs': record.snapshot(), 'results': results, 'sanitised': True,
                    'checks': record.CHECKS + ['sanitised']}
            record.report.write_text(json.dumps(data))
            decisions = Path('verification/decisions.json')
            decisions.write_text('{}')
            self.assertFalse(record.evaluate())
            keys = json.loads(record.decision.read_text())
            reviews = [dict(text=keys['text'], evidence=keys['evidence'], name='fixture-'+role,
                            date='2026-01-01', role=role, decision='approve')
                       for role in ('language','technical')]
            decisions.write_text(json.dumps(dict(reviews=reviews, defects=[],
                                                 duties=dict.fromkeys(w.audit_draft(self.root), 1))))
            self.assertTrue(record.evaluate())
            self.edit('priority', 'precedence')
            with self.assertRaisesRegex(SystemExit, 'Stale evidence'):
                record.evaluate()
            self.assertFalse(record.decision.exists())
            self.edit('precedence', 'priority')
            self.assertTrue(record.evaluate())
            record.report.write_text(record.report.read_text() + ' ')
            self.assertFalse(record.evaluate())

````

## verification/test_standard.py

`0ad63c260c0cdc2bbd885943fe47cbe54ef8ed3c12a2b415c59d996cf6c7b6c4`

````
"""Negative checks for SPEC.md section 8, using isolated project copies."""
import shutil
import tempfile
import unittest
from pathlib import Path

from verification.standard import audit


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'project'
        shutil.copytree(Path(__file__).resolve().parents[1], self.root,
                        ignore=shutil.ignore_patterns('build', '.git', '.codex', '.agents',
                                                     '.aws', '__pycache__'))
        audit(self.root)

    def test_untraced_header(self):
        (self.root / 'src/compiler/orphan.hpp').write_text('void orphan();')
        with self.assertRaisesRegex(ValueError, 'untraced file'):
            audit(self.root)

    def test_invalid_reference(self):
        model = self.root / 'models/sysml/warspite_requirements.sysml'
        original = model.read_text()
        for field in ['volume', 'clause', 'uri']:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'standard'):
                model.write_text(original.replace(field + ' = "', field + ' = "broken', 1))
                audit(self.root)

    def test_requirement_wording(self):
        model = self.root / 'models/sysml/warspite_requirements.sysml'
        original = model.read_text()
        for verb in ['shall', 'should', 'can', 'must also must']:
            with self.subTest(verb=verb), self.assertRaisesRegex(ValueError, 'mandatory verb'):
                model.write_text(original.replace('compiler must', 'compiler ' + verb, 1))
                audit(self.root)

    def test_uncovered_clause(self):
        with (self.root / 'SPEC.md').open('a') as spec:
            spec.write('\n## 99. Uncovered rule\n')
        with self.assertRaisesRegex(ValueError, 'without requirements'):
            audit(self.root)

    def test_draft_cannot_claim_release(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('0.2 · Draft', '0.2 · Released'))
        with self.assertRaisesRegex(ValueError, 'release requires'):
            audit(self.root)

    def test_missing_decision_proof(self):
        traces = self.root / 'models/sysml/drafting_verification.sysml'
        traces.write_text(traces.read_text().replace('verification/smt/ws000.py', '', 1))
        with self.assertRaisesRegex(ValueError, 'missing decision proof'):
            audit(self.root)

    def test_duplicate_drafting_id(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('REQ-WS-000-003', 'REQ-WS-000-002'))
        with self.assertRaisesRegex(ValueError, 'duplicate identifier'):
            audit(self.root)

````

## verify.sh

`a73ba0340d89741b1ffe7d4f54c3babd9a303d901f5220e71861566b6f603c0e`

````
#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset WARSPITE_TEST_BINARY
vg=${VANGUARD_DIR:-../Vanguard}
export VANGUARD_TOOLS_DIR=${VANGUARD_TOOLS_DIR:-"$vg/.cache/verify-tools"}
export CCACHE_DIR="${CCACHE_DIR:-$PWD/build/ccache}"
python3 -m verification.record start
python3 -m verification.standard --check
python3 "$vg/vanguard.py" ste100 .
python3 -m unittest verification.test_standard
cmake -S . -B build -DWARSPITE_SANITISE=OFF
cmake --build build
mkdir -p build/docs
doxygen Doxyfile
python3 "$vg/vanguard.py" sysml-verify . build
python3 -m verification.standard
if [ "${WARSPITE_SANITISE:-OFF}" = ON ]; then
    cmake -S . -B build/sanitised -DWARSPITE_SANITISE=ON
    cmake --build build/sanitised
    WARSPITE_TEST_BINARY="$PWD/build/sanitised/warspite" python3 -m verification.standard
fi
python3 -m verification.record finish

````

## vanguard.toml

`85f417a6e672397c07ecf637602ceedb313e3cd169385573c6ba365b6c8d66e1`

````
[project]
name = "warspite"

[toolchain]
lock_file = "verification/toolchain.lock"

[sysml]
roots = ["models/sysml"]
include_vanguard_normative = true
stdlib_mode = "none"
require_direct_doc = true
require_wired_defs = true
strict_hygiene = true

[traceability]
impl_roots = ["src", "verification/ws000.py"]
python_symbol_roots = ["verification/ws000.py"]
ratcheted_modules = ["compiler"]
module_path_regex = "src/([a-z]+)/"
inline_req_roots = ["src"]
inline_req_regex = "\\bREQ-WS-\\d+(?:-\\d+)?\\b"
satisfies_id_regex = "\\bREQ-WS-\\d+(?:-\\d+)?\\b"
strict_symbol_component_match = true
strict_tcb_paths = true
extensions = [".py", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh", ".hxx", ".ipp", ".inl", ".inc", ".cppm"]
tcb_files = []
tcb_path_regex = "TCB_FILE:\\s*`([^`]+)`"
normative_ref_fields = ["standard", "volume", "clause", "normType", "uri"]

[granularity]
enabled = true
max_sentences = 1
max_words = 25
# The local standard check counts one mandatory verb per requirement (ASD-STE100 Issue 9).
max_conjunctions = 2
forbid_and_or = true
enforce_ste100_on_requirements = true
min_children_per_parent = 2
require_leaf_symbol_binding = true
forbid_directory_components = true
max_components_per_leaf = 1
max_symbols_per_leaf = 10

[proofs]
smt_dirs = ["verification/smt"]
timeout_s = 30

[ste100]
markdown_files = ["SPEC.md", "WS-000.md", "verification/WS-000.md"]
sysml_doc_roots = ["models/sysml"]
project_identifiers = ["Warspite", "Vanguard", "SysML", "JavaScript", "Doxygen"]
enforce_british_english = false
enforce_metric_si_units = true

````

## build/verification/sysml_verify_report.json

`667785cc4ce2a550f63f641f57934d099c5d7fcf4b378471bf2557a6d9c6493e`

````
{
  "status": "PASS",
  "sysml_files": [
    "../Vanguard/sysml/vanguard_normative.sysml",
    "models/sysml/drafting_requirements.sysml",
    "models/sysml/drafting_verification.sysml",
    "models/sysml/warspite_requirements.sysml",
    "models/sysml/warspite_verification.sysml"
  ],
  "requirements_count": 24,
  "status_counts": {
    "verified": 15,
    "audited_tcb": 0,
    "planned": 0,
    "runtime": 9
  },
  "abi_refinement": {
    "enums": 0,
    "layout_constants": 0
  },
  "orphan_code_audit": {
    "files_checked": 2,
    "orphans": 0,
    "ratcheted_modules": [
      "compiler"
    ],
    "dangling_ids": 0,
    "component_mismatches": 0,
    "granularity": {
      "parents": 0,
      "leaves": 24,
      "max_leaf_symbols": 8
    },
    "symbols_checked": 45
  },
  "traceability": [
    {
      "id": "REQ-WS-000-011",
      "name": "DocumentControl",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "1",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-002",
      "name": "PermanentIdentifier",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "2",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-003",
      "name": "SingleObligation",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "3",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-004",
      "name": "TechnicalContent",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "4",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-005",
      "name": "WritingRules",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "5",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-006",
      "name": "ExactReference",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "6",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-017",
      "name": "EvidenceTrace",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "7",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-018",
      "name": "ProofResults",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "8",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-019",
      "name": "ChangeRecord",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "9",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-000-020",
      "name": "ReleaseDecision",
      "subsystem": "Drafting decision model",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.2",
      "clause": "10",
      "component": "verification/ws000.py",
      "proofs": [
        "verification/smt/ws000.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_ws000.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-001",
      "name": "SourceSyntax",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "1",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-002",
      "name": "BindingScope",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "3",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-003",
      "name": "TypeSafety",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "4",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-004",
      "name": "ControlFlow",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "3",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-005",
      "name": "CheckedArithmetic",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "4",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-006",
      "name": "ModuleBoundary",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "5",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-007",
      "name": "IntegerRange",
      "subsystem": "Core",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "4",
      "component": "src/compiler/main.cpp",
      "proofs": [
        "verification/smt/integer_range.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-008",
      "name": "ResourceBound",
      "subsystem": "Core",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "6.1",
      "component": "src/compiler/main.cpp",
      "proofs": [
        "verification/smt/budget.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_foundations.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-009",
      "name": "MemorySafety",
      "subsystem": "Core",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "6.2",
      "component": "src/compiler/main.cpp",
      "proofs": [
        "verification/smt/memory.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_foundations.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-010",
      "name": "DeterministicExecution",
      "subsystem": "Core",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "6.3",
      "component": "src/compiler/main.cpp",
      "proofs": [
        "verification/smt/determinism.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_foundations.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-011",
      "name": "ExplicitCapabilities",
      "subsystem": "Core",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "6.4",
      "component": "src/compiler/main.cpp",
      "proofs": [
        "verification/smt/authority.py"
      ],
      "proof_scope": "",
      "runtime_test": "test_foundations.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-012",
      "name": "Grammar",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "2",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-013",
      "name": "TranslationLimits",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "7.1",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    },
    {
      "id": "REQ-WS-014",
      "name": "CompilerInterface",
      "subsystem": "Core",
      "status": "runtime",
      "target_phase": "Phase 1",
      "standard": "Warspite",
      "volume": "0.1",
      "clause": "7.2",
      "component": "src/compiler/main.cpp",
      "proofs": [],
      "proof_scope": "",
      "runtime_test": "test_warspite.py",
      "test_categories": [],
      "test_targets": [],
      "parent_id": "",
      "is_parent": false
    }
  ],
  "smt": [
    {
      "file": "verification/smt/authority.py",
      "seconds": 0.081,
      "status": "PASS"
    },
    {
      "file": "verification/smt/budget.py",
      "seconds": 0.093,
      "status": "PASS"
    },
    {
      "file": "verification/smt/determinism.py",
      "seconds": 0.089,
      "status": "PASS"
    },
    {
      "file": "verification/smt/integer_range.py",
      "seconds": 0.086,
      "status": "PASS"
    },
    {
      "file": "verification/smt/memory.py",
      "seconds": 0.088,
      "status": "PASS"
    },
    {
      "file": "verification/smt/ws000.py",
      "seconds": 0.27,
      "status": "PASS"
    }
  ],
  "tla": [],
  "bmc": []
}

````

## build/verification/ws000-proofs.json

`7f1266b631b9ebe495296e902df4fc765a652e13fc5da4bf97e21c54a3ebe7bc`

````
{
  "proofs": {
    "REQ-WS-000-011": {
      "section": 1,
      "function": "document",
      "test": "test_document",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "d": "1",
        "p": "False",
        "a": "0",
        "c": "0",
        "b": "0"
      },
      "arguments": {
        "major": "a",
        "minor": "b",
        "next_major": "c",
        "next_minor": "d",
        "breaking": "p"
      },
      "removed": "major >= 0",
      "counterexample": {
        "d": "1",
        "p": "False",
        "a": "-1",
        "c": "-1",
        "b": "0"
      }
    },
    "REQ-WS-000-002": {
      "section": 2,
      "function": "identifier",
      "test": "test_identifier",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "c": "1",
        "b": "1",
        "a": "1",
        "p": "False"
      },
      "arguments": {
        "count": "a",
        "previous_owner": "b",
        "owner": "c",
        "retired": "p"
      },
      "removed": "retired == False",
      "counterexample": {
        "c": "1",
        "b": "1",
        "a": "1",
        "p": "True"
      }
    },
    "REQ-WS-000-003": {
      "section": 3,
      "function": "obligation",
      "test": "test_obligation",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1",
        "c": "0",
        "d": "1"
      },
      "arguments": {
        "sentences": "a",
        "mandatory": "b",
        "other": "c",
        "duties": "d"
      },
      "removed": "duties == 1",
      "counterexample": {
        "d": "2",
        "a": "1",
        "b": "1",
        "c": "0"
      }
    },
    "REQ-WS-000-004": {
      "section": 4,
      "function": "complete",
      "test": "test_complete",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "p": "False",
        "c": "0",
        "a": "1",
        "b": "0"
      },
      "arguments": {
        "specified": "a",
        "excluded": "b",
        "reasons": "c",
        "essential": "p"
      },
      "removed": "reasons == excluded",
      "counterexample": {
        "p": "False",
        "b": "0",
        "c": "2",
        "a": "1"
      }
    },
    "REQ-WS-000-005": {
      "section": 5,
      "function": "writing",
      "test": "test_writing",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "p": "True",
        "b": "1",
        "a": "20"
      },
      "arguments": {
        "instruction": "p",
        "words": "a",
        "sentences": "b"
      },
      "removed": "sentences <= 6",
      "counterexample": {
        "p": "False",
        "b": "7",
        "a": "21"
      }
    },
    "REQ-WS-000-006": {
      "section": 6,
      "function": "matching",
      "test": "test_matching",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1",
        "c": "0"
      },
      "arguments": {
        "source_count": "a",
        "model_count": "b",
        "differences": "c"
      },
      "removed": "differences == 0",
      "counterexample": {
        "c": "1",
        "a": "1",
        "b": "1"
      }
    },
    "REQ-WS-000-017": {
      "section": 7,
      "function": "evidence",
      "test": "test_evidence",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "d": "1",
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "arguments": {
        "traces": "a",
        "owner": "b",
        "proof_owner": "c",
        "test_owner": "d"
      },
      "removed": "test_owner == owner",
      "counterexample": {
        "b": "1",
        "d": "2",
        "a": "1",
        "c": "1"
      }
    },
    "REQ-WS-000-018": {
      "section": 8,
      "function": "proof",
      "test": "test_proof",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "-1",
        "b": "1",
        "c": "1"
      },
      "arguments": {
        "counterexample": "a",
        "witness": "b",
        "fault": "c"
      },
      "removed": "fault == 1",
      "counterexample": {
        "c": "2",
        "a": "-1",
        "b": "1"
      }
    },
    "REQ-WS-000-019": {
      "section": 9,
      "function": "change",
      "test": "test_change",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "0",
        "a": "0",
        "c": "0",
        "d": "0"
      },
      "arguments": {
        "previous": "a",
        "expected": "b",
        "missing": "c",
        "extra": "d"
      },
      "removed": "extra == 0",
      "counterexample": {
        "d": "1",
        "b": "0",
        "a": "0",
        "c": "0"
      }
    },
    "REQ-WS-000-020": {
      "section": 10,
      "function": "release",
      "test": "test_release",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "f": "1",
        "e": "1",
        "a": "1",
        "c": "1",
        "p": "True",
        "g": "0",
        "b": "1",
        "d": "1"
      },
      "arguments": {
        "text": "a",
        "report": "b",
        "language_text": "c",
        "language_report": "d",
        "tech_text": "e",
        "tech_report": "f",
        "defects": "g",
        "passed": "p"
      },
      "removed": "defects == 0",
      "counterexample": {
        "g": "1",
        "d": "1",
        "c": "1",
        "a": "1",
        "e": "1",
        "f": "1",
        "p": "True",
        "b": "1"
      }
    }
  },
  "regressions": 20
}

````

## build/verification/ws000-evidence.json

`535450f54a83ab6f06a0b98efd692c5170886541c772f611e5e6bbeaa61c7e1d`

````
{
  "asan_options": "detect_leaks=0",
  "checks": [
    "standard",
    "ste100",
    "regression",
    "sysml-verify",
    "conformance",
    "sanitised"
  ],
  "inputs": {
    "CMakeLists.txt": "4484b0a98f58521f97f4938bcd605d544830bf5a53f21900a1cda69a40ecc1c5",
    "Doxyfile": "817e12f6f9ddb95c005877eb1bea03591fad67cfa3af94c7786c84a6f262aef8",
    "SPEC.md": "7012d925ecd63efeccdae3e7d2ac32d3d9de45abf4a6b648218e7f0005835005",
    "WS-000.md": "531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a",
    "examples/cart.wsp": "ca7e7e2c807909b19cb6a57e026cd60fb24151a9a6a278c89dbdcd4243f93e1c",
    "history/WS-000/0.1/WS-000.md": "8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd",
    "history/WS-000/0.1/evidence.md": "ff47ffc7313fee0b1d62277d4f8562ce79080f49280c1cbf7ca3564a56159f28",
    "history/WS-000/0.1/matrix.md": "7ae87f9012bace5996ad99a1617a69f8fdf69ce22a503b51f48fcc53c33d4d1b",
    "history/WS-000/0.1/sources.md": "da9a6a7fe07964c92cfda0beed9f118e8d891e80c72f9d78b9ebb3af02996e4f",
    "models/sysml/drafting_requirements.sysml": "c5b21a318d913882e15575b3c723e0da54366b8145fcb76d5622533e1d67d7b3",
    "models/sysml/drafting_verification.sysml": "e133ffd4c6f6e15269a99335b249bfbe2a63161d4389630f7e6dff0b8c5cfa76",
    "models/sysml/warspite_requirements.sysml": "13c45a1ba2ab704edb931e0102aa5b5d2e39eb55239a366f5ac542a123d46921",
    "models/sysml/warspite_verification.sysml": "d7e0a46a8b79871568412bfd520ae834be820a32ce3603fbfa584b4f0b9698a8",
    "src/compiler/main.cpp": "38a94495a3170d797cab728d10eb8cff0739832b5efa2ee2459df0f2b56449d3",
    "test_foundations.py": "bcb0bdbc74ff3e56107475e9eb6ea7ed70ddd98c4f097440f77c70346b3735e0",
    "test_warspite.py": "3c0d631e454d12445f74d3acdf4037cfdf0ca0393306a411b1be882fbf3f6623",
    "test_ws000.py": "0f6954aaa78feefe270df66f8fcc9a589a953dcfdd78e2a8a875f5e2deeaedd5",
    "vanguard.toml": "85f417a6e672397c07ecf637602ceedb313e3cd169385573c6ba365b6c8d66e1",
    "verification/WS-000-review.md": "75c6f98afbf327804c616addb70ff49eb39222db0415aa46e0ef9f14e9b1da73",
    "verification/WS-000.md": "a26836f6d2daad44f8c87e0ce2d23d91e95b7ba5b343f0f6c57c82ebef28223c",
    "verification/driver.py": "cc980eb531e6d1457f88e6cbe8a13d44ac0f26fe9ed6806598fa605226ffa90e",
    "verification/inventory.toml": "8e52586d10094bb9162d3bd80f79cd2e5994c25c13306b01515286ca9380fed1",
    "verification/obligation.py": "078e1cd243bbcccc9a826a5784f6992462a62ac12980296ac2e6799a2755f478",
    "verification/record.py": "6aa6ce19d675dd88841520f677ed885b6de09f77a83c3e4776f9ee27eb8ed459",
    "verification/smt/authority.py": "5e1f6f7959c4fbabb1b4042f4b7e79642ca8f4de1c6c0fec9649ac9d9650c0b2",
    "verification/smt/budget.py": "68d0d4ed771798e9bc090b580642076850f7454650b13ecab4f5fb8344393b92",
    "verification/smt/determinism.py": "726a2c90b317d52e05480a1c9c93d31139791bae51ae0a63be10e1ae7f4b986d",
    "verification/smt/integer_range.py": "af5cc1131979598f324653402415c902f0cc30d70f635207584a38e23097c9c1",
    "verification/smt/memory.py": "93b28cde7ea0fad986206cb247ce95694befcc16cac812761df16812d31541e0",
    "verification/smt/ws000.py": "393e26b8929bb92b352e343807bdd81f4fe948ea87f170fe28d6fe7109af9e3b",
    "verification/standard.py": "b369eec764c8d0f288b32af910fa8de1c54947f3806fc41943190797d31ea5e8",
    "verification/test_standard.py": "0ad63c260c0cdc2bbd885943fe47cbe54ef8ed3c12a2b415c59d996cf6c7b6c4",
    "verification/toolchain.lock": "2478377a2e54ebedd47a6c139b1d9c247e95cfb0729eecac946086a988774e74",
    "verification/ws000.py": "e966df1216c4ccf70695544b1fdc4b377feb330bc139dbec7abf4a247e10ad08",
    "verify.sh": "a73ba0340d89741b1ffe7d4f54c3babd9a303d901f5220e71861566b6f603c0e"
  },
  "issue": "0.2",
  "results": {
    "proofs": {
      "REQ-WS-000-002": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "count": "a",
          "owner": "c",
          "previous_owner": "b",
          "retired": "p"
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "p": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "identifier",
        "removed": "retired == False",
        "section": 2,
        "test": "test_identifier",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "p": "False"
        }
      },
      "REQ-WS-000-003": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "duties": "d",
          "mandatory": "b",
          "other": "c",
          "sentences": "a"
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "0",
          "d": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "obligation",
        "removed": "duties == 1",
        "section": 3,
        "test": "test_obligation",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0",
          "d": "1"
        }
      },
      "REQ-WS-000-004": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "essential": "p",
          "excluded": "b",
          "reasons": "c",
          "specified": "a"
        },
        "counterexample": {
          "a": "1",
          "b": "0",
          "c": "2",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "complete",
        "removed": "reasons == excluded",
        "section": 4,
        "test": "test_complete",
        "valid": {
          "a": "1",
          "b": "0",
          "c": "0",
          "p": "False"
        }
      },
      "REQ-WS-000-005": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "instruction": "p",
          "sentences": "b",
          "words": "a"
        },
        "counterexample": {
          "a": "21",
          "b": "7",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "writing",
        "removed": "sentences <= 6",
        "section": 5,
        "test": "test_writing",
        "valid": {
          "a": "20",
          "b": "1",
          "p": "True"
        }
      },
      "REQ-WS-000-006": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "differences": "c",
          "model_count": "b",
          "source_count": "a"
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "matching",
        "removed": "differences == 0",
        "section": 6,
        "test": "test_matching",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-011": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "breaking": "p",
          "major": "a",
          "minor": "b",
          "next_major": "c",
          "next_minor": "d"
        },
        "counterexample": {
          "a": "-1",
          "b": "0",
          "c": "-1",
          "d": "1",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "document",
        "removed": "major >= 0",
        "section": 1,
        "test": "test_document",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "1",
          "p": "False"
        }
      },
      "REQ-WS-000-017": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "owner": "b",
          "proof_owner": "c",
          "test_owner": "d",
          "traces": "a"
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "evidence",
        "removed": "test_owner == owner",
        "section": 7,
        "test": "test_evidence",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1"
        }
      },
      "REQ-WS-000-018": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "counterexample": "a",
          "fault": "c",
          "witness": "b"
        },
        "counterexample": {
          "a": "-1",
          "b": "1",
          "c": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "proof",
        "removed": "fault == 1",
        "section": 8,
        "test": "test_proof",
        "valid": {
          "a": "-1",
          "b": "1",
          "c": "1"
        }
      },
      "REQ-WS-000-019": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "expected": "b",
          "extra": "d",
          "missing": "c",
          "previous": "a"
        },
        "counterexample": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "change",
        "removed": "extra == 0",
        "section": 9,
        "test": "test_change",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "0"
        }
      },
      "REQ-WS-000-020": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "defects": "g",
          "language_report": "d",
          "language_text": "c",
          "passed": "p",
          "report": "b",
          "tech_report": "f",
          "tech_text": "e",
          "text": "a"
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "1",
          "p": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "release",
        "removed": "defects == 0",
        "section": 10,
        "test": "test_release",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      }
    },
    "regressions": 20
  },
  "sanitised": true,
  "versions": {
    "build": "clang version 22.1.8 (Fedora 22.1.8-4.fc44)",
    "build/sanitised": "clang version 22.1.8 (Fedora 22.1.8-4.fc44)",
    "cmake": "cmake version 4.3.0",
    "doxygen": "1.16.1",
    "node": "v22.23.4",
    "python": "3.14.11",
    "sysml_validator": "syster 0.5.1-alpha",
    "tlc": "2026.12.16.022133",
    "vanguard": "6e840f32b94616c6c344ba48cb434c0f3f8222c8377d24ad50bb9954a7d1b301",
    "z3": "4.13.4"
  }
}

````

## build/verification/ws000-decision.json

`54ae74738be1a01a7d4c248062e34eedd5e659ef725d21fe9a694db86177bf43`

````
{
  "text": "531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a",
  "evidence": "535450f54a83ab6f06a0b98efd692c5170886541c772f611e5e6bbeaa61c7e1d",
  "passed": true,
  "eligible": false,
  "review_record": {
    "reviews": [],
    "duties": {},
    "defects": []
  }
}

````

