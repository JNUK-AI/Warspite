"""Negative checks for WS-000 and WS-001, using isolated project copies."""
import hashlib
import json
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
        scene = self.root / 'verification/scene-profile.md'
        scene_orig = scene.read_text()
        scene.write_text(scene_orig.replace('explicit selection grant', 'implicit selection grant'))
        with self.subTest(profile='scene'), self.assertRaisesRegex(ValueError, 'profile mismatch'):
            audit(self.root)
        scene.write_text(scene_orig)

    def test_uncovered_clause(self):
        spec = self.root / 'WS-001.md'
        spec.write_text(spec.read_text() + '\n## 99. Uncovered rule\n')
        with self.assertRaisesRegex(ValueError, 'unregistered WS-001 source change'):
            audit(self.root)

    def test_draft_cannot_claim_release(self):
        for name, label in (('WS-000.md', '0.16'), ('WS-001.md', '0.6'), ('WS-002.md', '0.1')):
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
                               ('WS-001.md', '\n`REQ-WS-001-019`\n', '\n`REQ-WS-001-004`\n')):
            spec = self.root / name
            original = spec.read_text()
            with self.subTest(name=name), self.assertRaisesRegex(
                    ValueError, 'duplicate identifier|unregistered WS-001 source change'):
                spec.write_text(original.replace(old, new, 1))
                audit(self.root)
            spec.write_text(original)

    def test_retired_id_reuse(self):
        reg_path = self.root / 'verification/ws001-register.json'
        reg = json.loads(reg_path.read_text())
        reg['additional'].append('REQ-WS-001-052')
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'retired ID reuse'):
            audit(self.root)
        self.assertTrue(hashlib.sha256(reg_path.read_bytes()).hexdigest())

    def test_six_issue_retired_chain(self):
        reg_path = self.root / 'verification/ws001-register.json'
        original = reg_path.read_text()
        for old_retired in ('REQ-WS-001-002', 'REQ-WS-001-021', 'REQ-WS-001-052', 'REQ-WS-001-072', 'REQ-WS-001-093'):
            reg = json.loads(original)
            reg['additional'].append(old_retired)
            reg_path.write_text(json.dumps(reg))
            with self.assertRaisesRegex(ValueError, 'retired ID reuse'):
                audit(self.root)
            reg_path.write_text(original)
        hist_path = self.root / 'history/WS-001/0.5/ws001-register.json'
        hist_orig = hist_path.read_text()
        hist = json.loads(hist_orig)
        hist['entries']['REQ-WS-001-093']['owner'] = 'tampered_owner'
        hist_path.write_text(json.dumps(hist))
        with self.assertRaisesRegex(ValueError, 'owner changed'):
            audit(self.root)
        hist_path.write_text(hist_orig)

    def test_retained_digest_tamper(self):
        reg_path = self.root / 'verification/ws001-register.json'
        spec_path = self.root / 'WS-001.md'
        original = spec_path.read_text()
        old_reg = json.loads((self.root / 'history/WS-001/0.5/ws001-register.json').read_text())
        old_reg['entries']['REQ-WS-001-004']['criterion_digests']['REQ-WS-001-004/1'] = '0' * 64
        (self.root / 'history/WS-001/0.5/ws001-register.json').write_text(json.dumps(old_reg))
        with self.assertRaisesRegex(ValueError, 'retained mismatch'):
            audit(self.root)
        self.assertEqual(spec_path.read_text(), original)
        self.assertTrue(reg_path.is_file())

    def test_ws002_governance_guards(self):
        spec_path = self.root / 'WS-002.md'
        reg_path = self.root / 'verification/ws002-register.json'
        orig_spec = spec_path.read_text()
        orig_reg = reg_path.read_text()
        spec_path.write_text(orig_spec + '\n')
        with self.assertRaisesRegex(ValueError, 'unregistered WS-002'):
            audit(self.root)
        spec_path.write_text(orig_spec)
        reg = json.loads(orig_reg)
        reg['previous'] = {'issue': '0.0'}
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'invalid WS-002 register header'):
            audit(self.root)
        reg = json.loads(orig_reg)
        reg['entries']['REQ-WS-002-001']['criterion_digests']['REQ-WS-002-001/1'] = '0' * 64
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'unregistered WS-002 criterion'):
            audit(self.root)
        reg_path.write_text(orig_reg)

    def test_ws001_governance_guards(self):
        reg_path = self.root / 'verification/ws001-register.json'
        original = reg_path.read_text()
        reg = json.loads(original)
        reg['entries']['REQ-WS-001-105']['owner'] = 'renamed_owner'
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'owner changed'):
            audit(self.root)
        reg = json.loads(original)
        reg['entries']['REQ-WS-001-105']['difference']['old'] = 'accept'
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'invalid difference polarity'):
            audit(self.root)
        reg_path.write_text(original)
        spec_path = self.root / 'WS-001.md'
        model_path = self.root / 'models/sysml/warspite_requirements.sysml'
        old_sent = 'The floating-point guard shall accept only finite `IEEE-754` `Number` inputs.'
        new_sent = 'The floating-point guard shall accept finite inputs and convert negative zero.'
        spec_path.write_text(spec_path.read_text().replace(old_sent, new_sent))
        model_path.write_text(model_path.read_text().replace(old_sent, new_sent))
        reg = json.loads(original)
        reg['text'] = hashlib.sha256(spec_path.read_bytes()).hexdigest()
        reg['entries']['REQ-WS-001-044']['sentence'] = new_sent
        reg_path.write_text(json.dumps(reg))
        with self.assertRaisesRegex(ValueError, 'coordinated verb'):
            audit(self.root)
        smt_count = len(list((self.root / 'verification/smt').glob('*.py')))
        readme_text = (self.root / 'README.md').read_text()
        self.assertIn(f'The `{smt_count}` scripts in [verification/smt]', readme_text)
        ws001_rec = (self.root / 'verification/WS-001.md').read_text()
        for token in ('`132`', '`133`', 'cfc7e56b6f378ab51d4478bdc4996069cebc5b77'):
            self.assertIn(token, ws001_rec)
