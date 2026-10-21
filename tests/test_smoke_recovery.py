import ast
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.build_pilot import EVIDENCE, build, measured_config
from scripts.recover_smoke_configs import literal, recover


ROOT = Path(__file__).resolve().parents[1]
MODEL = 'gemma-4-12b-it-qat-w4a16-ct'


class SmokeRecoveryTests(unittest.TestCase):
    def test_archive_recovers_all_measured_hashes(self):
        _, _, configs = recover(ROOT / 'notebooks' / 'official-smoke-2026-10-21.ipynb')
        self.assertEqual(len(configs), 3)
        self.assertEqual(configs['checkpoint_recovery_with_hygiene_gate']['config'], measured_config(MODEL))

    def test_notebook_expressions_cannot_invoke_code(self):
        expression = ast.parse("__import__('os').system('never execute')", mode='eval').body
        with self.assertRaises(ValueError):
            literal(expression, {})

    def test_screening_builder_keeps_exact_baseline_and_changes_only_instruction(self):
        import json
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'pilot'
            build(destination, MODEL, measured_baseline=True)
            data = (destination / 'baseline' / 'agent.yaml').read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),
                             '1d8aee5b7d656dd8fefe5355d04bb7a284769a457c94bbcbc2001af99e0bcb91')
            baseline = json.loads(data)
            evidence = json.loads((destination / 'qualified_evidence' / 'agent.yaml').read_bytes())
            self.assertEqual(evidence.pop('instruction'), baseline.pop('instruction') + EVIDENCE)
            self.assertEqual(evidence, baseline)

    def test_cannot_relabel_new_model_as_measured_baseline(self):
        with self.assertRaises(ValueError):
            measured_config('gemma-4-e4b-it-qat-w4a16-ct')


if __name__ == '__main__':
    unittest.main()
