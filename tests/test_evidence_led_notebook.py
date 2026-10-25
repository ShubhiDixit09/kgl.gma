import hashlib
import json
from pathlib import Path
import unittest
import tempfile

from scripts.build_evidence_led_notebook import (
    BASE, CANDIDATE, CONFIRMATION_IDS, SOURCE, TARGET, assignment, build, text,
)


class EvidenceLedNotebookTests(unittest.TestCase):
    def test_one_factor_frozen_and_no_task_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            target_path = Path(tmp) / 'candidate.ipynb'
            report = build(target=target_path, protocol_path=Path(tmp) / 'protocol.json')
            target_bytes = target_path.read_bytes()
        source = json.loads(SOURCE.read_text())
        target = json.loads(target_bytes)
        original = [text(c) for c in source['cells'] if c['cell_type'] == 'code']
        generated = [text(c) for c in target['cells'] if c['cell_type'] == 'code']
        self.assertEqual(len(generated), 4)
        self.assertEqual(generated[1], original[1])  # Pinned offline runtime setup.
        self.assertEqual(generated[0].replace('gemma-evidence-led-v1-',
                                               'gemma-thinking-confirmation-v1-'), original[0])
        exposures = assignment(generated[2], 'EXPOSED')
        self.assertEqual(len(exposures), 53)
        self.assertEqual(len(exposures), len(set(exposures)))
        self.assertTrue(set(CONFIRMATION_IDS).issubset(exposures))
        payloads = assignment(generated[2], 'PAYLOADS')
        protocol = assignment(generated[2], 'PROTOCOL')
        self.assertEqual(protocol['planned_tasks'], 8)
        self.assertEqual(protocol['prior_exposures_excluded'], 53)
        for arm, path in [('baseline', BASE), ('candidate', CANDIDATE)]:
            for filename in ('agent.yaml', 'eval_config.yaml'):
                self.assertEqual(payloads[arm][filename], (path / filename).read_text())
            sha = hashlib.sha256(payloads[arm]['agent.yaml'].encode()).hexdigest()
            self.assertEqual(sha, protocol['arms'][arm]['agent_sha256'])
        self.assertEqual(payloads['baseline']['eval_config.yaml'],
                         payloads['candidate']['eval_config.yaml'])
        self.assertIn("('baseline', 'candidate') if index % 2 == 0 else ('candidate', 'baseline')",
                      generated[2])
        self.assertNotIn("start_model('thinking_2048')", generated[2])
        self.assertEqual(report['notebook_sha256'], hashlib.sha256(target_bytes).hexdigest())


if __name__ == '__main__':
    unittest.main()
