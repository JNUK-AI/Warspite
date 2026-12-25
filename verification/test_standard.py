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
                                                     '.aws', 'tools', '__pycache__'))
        audit(self.root)

    def test_untraced_header(self):
        (self.root / '.gitmodules').write_text('[submodule "tools/vanguard"]\n')
        (self.root / 'tools/vanguard').mkdir(parents=True)
        (self.root / 'tools/vanguard/vanguard.py').write_text('# external\n')
        audit(self.root)
        orphan = self.root / 'tools/orphan.py'
        orphan.write_text('x = 1\n')
        with self.assertRaisesRegex(ValueError, 'untraced file'):
            audit(self.root)
        orphan.unlink()
        (self.root / 'docs/assets').mkdir(parents=True, exist_ok=True)
        (self.root / 'docs/assets/warspite-emblem.webp').write_bytes(b'RIFF')
        audit(self.root)
        asset_orphan = self.root / 'docs/assets/orphan.py'
        asset_orphan.write_text('x = 1\n')
        with self.assertRaisesRegex(ValueError, 'untraced file'):
            audit(self.root)
        asset_orphan.unlink()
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
        for verb in ['must', 'should', 'can', 'shall also shall']:
            with self.subTest(verb=verb), self.assertRaisesRegex(ValueError, 'mandatory verb'):
                model.write_text(original.replace('compiler shall', 'compiler ' + verb, 1))
                audit(self.root)

    def test_uncovered_clause(self):
        with (self.root / 'SPEC.md').open('a') as spec:
            spec.write('\n## 99. Uncovered rule\n')
        with self.assertRaisesRegex(ValueError, 'without requirements'):
            audit(self.root)

    def test_draft_cannot_claim_release(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('0.16 · Draft', '0.16 · Released'))
        with self.assertRaisesRegex(ValueError, 'release requires'):
            audit(self.root)

    def test_missing_decision_proof(self):
        traces = self.root / 'models/sysml/drafting_verification.sysml'
        traces.write_text(traces.read_text().replace('verification/smt/ws000.py', '', 1))
        with self.assertRaisesRegex(ValueError, 'missing decision proof'):
            audit(self.root)

    def test_duplicate_drafting_id(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('REQ-WS-000-160', 'REQ-WS-000-193'))
        with self.assertRaisesRegex(ValueError, 'duplicate identifier'):
            audit(self.root)
