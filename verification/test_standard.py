"""Negative checks for WS-000 and WS-001, using isolated project copies."""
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
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'wrong reference'):
                model.write_text(original.replace(field + ' = "', field + ' = "broken', 1))
                audit(self.root)

    def test_requirement_wording(self):
        model = self.root / 'models/sysml/warspite_requirements.sysml'
        original = model.read_text()
        for verb in ['must', 'should', 'can', 'shall also shall']:
            with self.subTest(verb=verb), self.assertRaisesRegex(ValueError, 'wrong reference verb'):
                model.write_text(original.replace('compiler shall', 'compiler ' + verb, 1))
                audit(self.root)

    def test_uncovered_clause(self):
        spec = self.root / 'WS-001.md'
        spec.write_text(spec.read_text() + '\n## 99. Uncovered rule\n')
        with self.assertRaisesRegex(ValueError, 'unregistered WS-001 source change'):
            audit(self.root)

    def test_draft_cannot_claim_release(self):
        for name, label in (('WS-000.md', '0.16'), ('WS-001.md', '0.1')):
            spec = self.root / name
            original = spec.read_text()
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'release requires'):
                spec.write_text(original.replace(f'{label} · Draft', f'{label} · Released'))
                audit(self.root)
            spec.write_text(original)

    def test_missing_decision_proof(self):
        traces = self.root / 'models/sysml/drafting_verification.sysml'
        traces.write_text(traces.read_text().replace('verification/smt/ws000.py', '', 1))
        with self.assertRaisesRegex(ValueError, 'missing decision proof'):
            audit(self.root)

    def test_duplicate_drafting_id(self):
        for name, old, new in (('WS-000.md', '\n`REQ-WS-000-160`\n', '\n`REQ-WS-000-193`\n'),
                               ('WS-001.md', '\n`REQ-WS-001-002`\n', '\n`REQ-WS-001-001`\n')):
            spec = self.root / name
            original = spec.read_text()
            with self.subTest(name=name), self.assertRaisesRegex(
                    ValueError, 'duplicate identifier|unregistered WS-001 source change'):
                spec.write_text(original.replace(old, new, 1))
                audit(self.root)
            spec.write_text(original)
