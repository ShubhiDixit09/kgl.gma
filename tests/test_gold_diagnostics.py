import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from scripts.gold_preflight import capture_diagnostics


class GoldDiagnosticsTests(unittest.TestCase):
    def test_only_verification_text_is_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'private' / 'one.json'
            result = SimpleNamespace(test_output='collection failed', agent_patch='PRIVATE_PATCH',
                                     task={'patch': 'PRIVATE_REFERENCE'}, arbitrary='PRIVATE_OTHER')
            metadata = capture_diagnostics(result, path)
            self.assertEqual(json.loads(path.read_text()), {'test_output': 'collection failed'})
            self.assertNotIn('PRIVATE', json.dumps(metadata) + path.read_text())
            self.assertEqual(metadata['status'], 'captured_private_text')

    def test_absent_logs_are_not_misreported_as_captured(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'absent.json'
            metadata = capture_diagnostics(SimpleNamespace(test_exit_code=2), path)
            self.assertEqual(metadata['status'], 'no_supported_text_exposed')
            self.assertFalse(path.exists())

    def test_truncation_preserves_first_error_last_summary_and_full_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'one.json'
            text = 'FIRST_ERROR' + ('x' * 10000) + 'LAST_SUMMARY'
            metadata = capture_diagnostics(SimpleNamespace(test_stderr=text), path, max_bytes=64)
            saved = json.loads(path.read_text())['test_stderr']
            self.assertTrue(saved.startswith('FIRST_ERROR'))
            self.assertTrue(saved.endswith('LAST_SUMMARY'))
            self.assertLess(len(saved), 100)
            self.assertTrue(metadata['captured']['test_stderr']['truncated'])
            self.assertEqual(metadata['captured']['test_stderr']['original_sha256'],
                             hashlib.sha256(text.encode()).hexdigest())

    def test_nested_objects_are_not_serialized(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'one.json'
            metadata = capture_diagnostics(SimpleNamespace(test_output={'patch': 'PRIVATE'}), path)
            self.assertEqual(metadata['captured'], {})
            self.assertFalse(path.exists())
