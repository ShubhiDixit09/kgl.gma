import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.audit_screening_backup import audit, ROOT
from scripts.experiment_backup import snapshot_run


class ScreeningAuditTests(unittest.TestCase):
    def prepare(self, temporary):
        root = Path(temporary) / 'run'
        root.mkdir()
        for name, value in (('run-manifest.json', {'status':'running'}),
                            ('embedded-sources.json', {'pack_sha256':'test-fixture'})):
            (root / name).write_text(json.dumps(value))
        config = ROOT / 'experiments/measured-smoke-2026-10-21/checkpoint_recovery_with_hygiene_gate.json'
        bindings = json.loads((ROOT / 'experiments/frozen-suite-v2-bindings.json').read_bytes())
        # The evidence config is obtained from the same versioned builder.
        from scripts.build_pilot import EVIDENCE
        baseline = json.loads(config.read_bytes())
        for arm in ('baseline', 'qualified_evidence'):
            agent = root / 'artifacts' / arm
            agent.mkdir(parents=True)
            value = dict(baseline, instruction=baseline['instruction'] + (EVIDENCE if arm == 'qualified_evidence' else ''))
            data = json.dumps(value, indent=2).encode()
            self.assertEqual(hashlib.sha256(data).hexdigest(), bindings[arm + '_agent_sha256'])
            (agent / 'agent.yaml').write_bytes(data)
        return root

    def test_partial_snapshot_is_integral_but_not_complete_evaluation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.prepare(temporary)
            target = Path(temporary) / 'checkpoint.zip'
            snapshot_run(root, target)
            report = audit(target)
            self.assertFalse(report['complete_task_accounting'])
            self.assertEqual(report['run_status'], 'running')
            self.assertEqual(report['arms']['baseline']['recorded_tasks'], 0)

    def test_modified_payload_cannot_pass_self_reported_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.prepare(temporary)
            target = Path(temporary) / 'checkpoint.zip'
            snapshot_run(root, target)
            corrupt = Path(temporary) / 'corrupt.zip'
            with zipfile.ZipFile(target) as source, zipfile.ZipFile(corrupt, 'w') as output:
                for name in source.namelist():
                    output.writestr(name, b'{}' if name == 'run-manifest.json' else source.read(name))
            with self.assertRaisesRegex(ValueError, 'Snapshot payload mismatch'):
                audit(corrupt)


if __name__ == '__main__':
    unittest.main()
