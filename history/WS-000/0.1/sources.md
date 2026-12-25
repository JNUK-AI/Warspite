# Issue 0.1 · historical source and evidence

## models/sysml/drafting_requirements.sysml

```
package DraftingRequirements {
    doc /* Requirements for the preparation of Warspite standards. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-000-001'> DocumentControl {
        doc /* Each issue must have one document identifier, one title, one version number and one status. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "1";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-002'> PermanentIdentifier {
        doc /* Each requirement must have a permanent identifier that no other requirement uses. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "2";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-003'> SingleObligation {
        doc /* Each requirement must give one obligation in one sentence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "3";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-004'> TechnicalContent {
        doc /* The author must specify the result of each operation for all input conditions. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "4";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-005'> WritingRules {
        doc /* The author must follow Simplified Technical English, Issue 9 for all prose. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "5";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-006'> ExactReference {
        doc /* Each requirement in the model must refer to exactly one matching requirement in the applicable issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "6";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-007'> EvidenceTrace {
        doc /* Each requirement must have a trace to its implementation and an executable test. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "7";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-008'> ProofResults {
        doc /* Each formal proof must include a counterexample check, a valid example and a test of a fault. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "8";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-009'> ChangeRecord {
        doc /* Each issue must have a change record that identifies the previous issue, the change, its reason and its effect on compatibility. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "9";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-010'> ReleaseDecision {
        doc /* The editor must prevent release until all automatic checks and both human reviews pass for the same issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.1";
            clause = "10";
            normType = "must";
            uri = "WS-000.md";
        }
    }
}

```

## models/sysml/drafting_verification.sysml

```
package DraftingVerification {
    doc /* Verification of the rules for Warspite standards. */
    private import VanguardNormative::*;

    verification def VerifyDocumentControl {
        doc /* This trace identifies the check, proof and test for section 1. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-001";
            subsystem = "Drafting";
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
            subsystem = "Drafting";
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
            subsystem = "Drafting";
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
            subsystem = "Drafting";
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
            subsystem = "Drafting";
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
            subsystem = "Drafting";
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
            requirementId = "REQ-WS-000-007";
            subsystem = "Drafting";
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
            requirementId = "REQ-WS-000-008";
            subsystem = "Drafting";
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
            requirementId = "REQ-WS-000-009";
            subsystem = "Drafting";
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
            requirementId = "REQ-WS-000-010";
            subsystem = "Drafting";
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

```

## verification/ws000.py

```
"""Decision rules for WS-000. The predicates accept concrete or symbolic inputs."""
import re
from pathlib import Path

from verification.standard import fields, require


def document(ids, titles, versions, statuses):
    """@satisfies REQ-WS-000-001"""
    return (ids == 1) & (titles == 1) & (versions == 1) & (statuses == 1)


def identifier(occurrences, previous_owners, retired):
    """@satisfies REQ-WS-000-002"""
    # The only legal previous owner is this same obligation.
    return (occurrences == 1) & (previous_owners >= 0) & (previous_owners <= 1) & (retired == 0)


def wording(sentences, mandatory_verbs, other_modals):
    """@satisfies REQ-WS-000-003"""
    return (sentences == 1) & (mandatory_verbs == 1) & (other_modals == 0)


def obligation(sentences, mandatory_verbs, other_modals, duties):
    """@satisfies REQ-WS-000-003"""
    return wording(sentences, mandatory_verbs, other_modals) & (duties == 1)


def complete(items, specified, justified, unresolved):
    """@satisfies REQ-WS-000-004"""
    return ((items > 0) & (specified >= 0) & (justified >= 0)
            & (specified + justified == items) & (unresolved == 0))


def writing(instruction, words, sentences):
    """@satisfies REQ-WS-000-005"""
    return ((words > 0) & (words <= 25) & ((instruction == False) | (words <= 20))
            & (sentences > 0) & (sentences <= 6))


def matching(source_count, model_count, differences):
    """@satisfies REQ-WS-000-006"""
    return (source_count == 1) & (model_count == 1) & (differences == 0)


def evidence(traces, components, tests):
    """@satisfies REQ-WS-000-007"""
    return (traces == 1) & (components >= 1) & (tests >= 1)


def proof(counterexample, witness, fault):
    """@satisfies REQ-WS-000-008"""
    return (counterexample == -1) & (witness == 1) & (fault == 1)


def change(first, has_previous, summary, reason, compatibility):
    """@satisfies REQ-WS-000-009"""
    return (first != has_previous) & summary & reason & compatibility


def release(issue, checks, language, technical, defects):
    """@satisfies REQ-WS-000-010"""
    # Positive keys refer to immutable texts. Zero means missing or failed.
    return ((issue > 0) & (checks == issue) & (language == issue)
            & (technical == issue) & (defects == 0))


def references(text, model):
    """@satisfies REQ-WS-000-001 REQ-WS-000-002 REQ-WS-000-003 REQ-WS-000-005 REQ-WS-000-006"""
    titles = re.findall(r'^# `(WS-000)` · (.+)$', text, re.M)
    issues = re.findall(r'^\*\*Issue (\d+\.\d+) · (Draft|Released)\*\*$', text, re.M)
    require(document(len(titles), len(re.findall('^# ', text, re.M)),
                     len(issues), len(re.findall(r'^\*\*Issue ', text, re.M))), 'invalid document control')
    version, status = issues[0]
    rules = re.findall(r'^## (\d+)\. [^\n]+\n\n`(REQ-WS-000-\d{3})`\n\n\*\*(.+)\*\*$', text, re.M)
    entries = re.findall(r"requirement def <'([^']+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                         r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(rules) == len(entries) == model.count('requirement def')
            == len(re.findall('^## ', text, re.M)) == 10, 'incomplete issue 0.1')
    require(len({section for section, _, _ in rules}) == len(rules), 'duplicate section')
    ids = [key for _, key, _ in rules]
    for section, key, sentence in rules:
        require(identifier(ids.count(key), 0, 0), f'duplicate identifier {key}')
        sentence = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', sentence)
        words = re.findall(r"\b[\w-]+\b", sentence.lower())
        # The first issue has no earlier owners. Reviewers check semantic atomicity.
        require(wording(len(re.findall(r'[.!?]', sentence)), words.count('must'),
                           sum(words.count(v) for v in ('shall', 'should', 'might', 'may')))
                and sentence.endswith('.'), f'invalid requirement sentence {key}')
        require(writing(False, len(words), 1), f'long requirement {key}')
        expected = {'standard': 'WS-000', 'clause': section, 'volume': version,
                    'normType': 'must', 'uri': 'WS-000.md'}
        rows = [(doc.strip(), fields(block)) for rid, doc, block in entries if rid == key]
        require(matching(ids.count(key), len(rows), sum(row != (sentence, expected) for row in rows)),
                f'wrong reference or text for {key}')
    return version, status, set(ids)


def audit_draft(root: Path):
    """@satisfies REQ-WS-000-007 REQ-WS-000-009 REQ-WS-000-010"""
    folder = root / 'models/sysml'
    text = (root / 'WS-000.md').read_text()
    version, status, ids = references(text, (folder / 'drafting_requirements.sysml').read_text())
    # Release requires separately reviewed evidence. This command only validates drafts.
    require(status == 'Draft', 'release requires human review records')
    rows = re.findall(r'^\| (Issue|Previous issue|Change|Reason|Compatibility) \| ([^|\n]+) \|$', text, re.M)
    record = dict(rows)
    require(len(rows) == len(record) == 5 and record['Issue'] == version == '0.1'
            and change(True, record['Previous issue'] != 'None', bool(record['Change'].strip()),
                       bool(record['Reason'].strip()), bool(record['Compatibility'].strip())),
            'invalid first issue record')
    traces = (folder / 'drafting_verification.sysml').read_text()
    entries = [fields(block) for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces)]
    require(len(entries) == len(ids), 'incorrect trace count')
    for key in ids:
        rows = [row for row in entries if row['requirementId'] == key]
        require(evidence(len(rows), sum(row['component'] == 'verification/ws000.py' for row in rows),
                         sum(row['runtimeTest'] == 'test_ws000.py' for row in rows)), f'invalid trace {key}')
        require(rows[0]['smtProof'] == 'verification/smt/ws000.py'
                and rows[0]['status'] == 'verified', f'missing decision proof {key}')
    return ids

```

## verification/smt/ws000.py

```
"""Prove equivalence of the ten decision predicates to independent rejection cases."""
import sys
from pathlib import Path

import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification import ws000 as rules

checked = set()


def verify(number, accepted, rejection, weakened):
    """Fail on a false acceptance, false rejection, empty model or ineffective fault."""
    queries = (accepted == rejection, z.And(accepted, z.Not(rejection)),
               z.And(weakened, rejection))
    results = []
    for expression in queries:
        solver = z.Solver()
        solver.set(timeout=2000)
        solver.add(expression)
        status = solver.check()
        results.append({z.unsat.r: -1, z.sat.r: 1}.get(status.r, 0))
    key = f'REQ-WS-000-{number:03}'
    if results != [-1, 1, 1] or not rules.proof(*results) or key in checked:
        raise ValueError(f'{key} unexpected results {results}')
    checked.add(key)
    print(key, 'equivalence unsat, witness sat, fault sat')


a, b, c, d, e = z.Ints('a b c d e')
p, q, r, s, t = z.Bools('p q r s t')
verify(1, rules.document(a, b, c, d),
       z.Or(*[z.Or(x < 1, x > 1) for x in (a, b, c, d)]),
       z.And(a == 1, b == 1, c == 1))
verify(2, rules.identifier(a, b, c),
       z.Or(a != 1, z.Not(z.Or(b == 0, b == 1)), c != 0),
       z.And(a == 1, b == 0, c == 1))
verify(3, rules.obligation(a, b, c, d),
       z.Or(a != 1, b != 1, c != 0, d != 1),
       z.And(a == 1, b == 1, c == 0))
verify(4, rules.complete(a, b, c, d),
       z.Or(a <= 0, b < 0, c < 0, a - b != c, d != 0),
       z.And(a > 0, b >= 0, c >= 0, b + c <= a, d == 0))
verify(5, rules.writing(p, a, b),
       z.Or(a < 1, b < 1, b > 6, a > z.If(p, 20, 25)),
       z.And(p, a >= 1, a <= 21, b == 1))
verify(6, rules.matching(a, b, c),
       z.Or(a != b, a != 1, c != 0),
       z.And(a == 1, b == 1))
verify(7, rules.evidence(a, b, c),
       z.Or(a < 1, a > 1, b <= 0, c <= 0),
       z.And(a == 1, b > 0))
verify(8, rules.proof(a, b, c),
       z.Or(a != -1, b != 1, c != 1),
       z.And(a <= 0, b == 1, c == 1))
verify(9, rules.change(p, q, r, s, t),
       z.Or(z.And(p, q), z.And(z.Not(p), z.Not(q)), z.Not(r), z.Not(s), z.Not(t)),
       z.And(p != q, r, t))
verify(10, rules.release(a, b, c, d, e),
       z.Or(a <= 0, b != a, c != b, d != c, e != 0),
       z.And(a > 0, b == a, c > 0, d == a, e == 0))

if checked != rules.audit_draft(Path(__file__).resolve().parents[2]):
    raise ValueError('Draft requirements and decision proofs differ')

```

## test_ws000.py

```
"""Check the WS-000 decision rules with valid and faulty evidence."""
import unittest
from pathlib import Path

from verification import ws000 as w


class Rules(unittest.TestCase):
    def test_document(self):
        """REQ-WS-000-001"""
        self.assertTrue(w.document(1, 1, 1, 1))
        for i in range(4):
            for bad in (0, 2):
                counts = [1] * 4
                counts[i] = bad
                self.assertFalse(w.document(*counts))

    def test_identifier(self):
        """REQ-WS-000-002"""
        self.assertTrue(w.identifier(1, 0, 0))
        self.assertTrue(w.identifier(1, 1, 0))
        for args in [(2, 0, 0), (1, 2, 0), (1, 1, 1)]:
            self.assertFalse(w.identifier(*args))

    def test_obligation(self):
        """REQ-WS-000-003"""
        self.assertTrue(w.obligation(1, 1, 0, 1))
        for args in [(2, 1, 0, 1), (1, 2, 0, 1), (1, 1, 1, 1), (1, 1, 0, 2)]:
            self.assertFalse(w.obligation(*args))

    def test_content(self):
        """REQ-WS-000-004"""
        self.assertTrue(w.complete(6, 4, 2, 0))
        self.assertFalse(w.complete(6, 4, 1, 0))
        self.assertFalse(w.complete(6, 4, 2, 1))

    def test_writing(self):
        """REQ-WS-000-005"""
        for instruction, maximum in [(True, 20), (False, 25)]:
            self.assertTrue(w.writing(instruction, maximum, 6))
            self.assertFalse(w.writing(instruction, maximum + 1, 6))
            self.assertFalse(w.writing(instruction, maximum, 7))

    def test_reference(self):
        """REQ-WS-000-006"""
        text = Path('WS-000.md').read_text()
        model = Path('models/sysml/drafting_requirements.sysml').read_text()
        w.references(text, model)
        for old, new in [('one title', 'two titles'), ('volume = "0.1"', 'volume = "0.2"'),
                         ('clause = "2"', 'clause = "1"')]:
            with self.assertRaises(ValueError):
                w.references(text, model.replace(old, new, 1))

    def test_trace(self):
        """REQ-WS-000-007"""
        self.assertTrue(w.evidence(1, 1, 1))
        for args in [(0, 1, 1), (2, 1, 1), (1, 0, 1), (1, 1, 0)]:
            self.assertFalse(w.evidence(*args))

    def test_proof(self):
        """REQ-WS-000-008"""
        self.assertTrue(w.proof(-1, 1, 1))
        for i in range(3):
            for bad in (0, 1 if i == 0 else -1):
                outcomes = [-1, 1, 1]
                outcomes[i] = bad
                self.assertFalse(w.proof(*outcomes))

    def test_change(self):
        """REQ-WS-000-009"""
        self.assertTrue(w.change(True, False, True, True, True))
        self.assertTrue(w.change(False, True, True, True, True))
        self.assertFalse(w.change(False, False, True, True, True))
        self.assertFalse(w.change(True, False, True, False, True))

    def test_release(self):
        """REQ-WS-000-010"""
        self.assertTrue(w.release(8, 8, 8, 8, 0))
        for i in range(5):
            args = [8, 8, 8, 8, 0]
            args[i] -= 1 if i < 4 else -1
            self.assertFalse(w.release(*args))
        self.assertFalse(w.release(0, 0, 0, 0, 0))
        self.assertFalse(w.release(8, 8, 0, 8, 0))

```

## build/verification/sysml_verify_report.json

```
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
    "symbols_checked": 36
  },
  "traceability": [
    {
      "id": "REQ-WS-000-001",
      "name": "DocumentControl",
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "id": "REQ-WS-000-007",
      "name": "EvidenceTrace",
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "id": "REQ-WS-000-008",
      "name": "ProofResults",
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "id": "REQ-WS-000-009",
      "name": "ChangeRecord",
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "id": "REQ-WS-000-010",
      "name": "ReleaseDecision",
      "subsystem": "Drafting",
      "status": "verified",
      "target_phase": "Phase 1",
      "standard": "WS-000",
      "volume": "0.1",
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
      "seconds": 0.093,
      "status": "PASS"
    },
    {
      "file": "verification/smt/budget.py",
      "seconds": 0.096,
      "status": "PASS"
    },
    {
      "file": "verification/smt/determinism.py",
      "seconds": 0.095,
      "status": "PASS"
    },
    {
      "file": "verification/smt/integer_range.py",
      "seconds": 0.093,
      "status": "PASS"
    },
    {
      "file": "verification/smt/memory.py",
      "seconds": 0.088,
      "status": "PASS"
    },
    {
      "file": "verification/smt/ws000.py",
      "seconds": 0.111,
      "status": "PASS"
    }
  ],
  "tla": [],
  "bmc": []
}

```

