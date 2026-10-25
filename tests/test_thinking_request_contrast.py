import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('request_probe', Path(__file__).parents[1] / 'scripts/probe_thinking_request_mapping.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class RequestContrastTests(unittest.TestCase):
    def rows(self, second):
        return [{'declared_thinking_budget': budget, 'status': 'completed',
                 'wire_requests': [body]} for budget, body in
                ((2048, {'max_tokens': 8192, 'thinking_budget': 2048}), (512, second))]

    def test_identical_requests_cannot_authorize_gpu_pair(self):
        rows = self.rows({'max_tokens': 8192, 'thinking_budget': 2048})
        self.assertFalse(probe.summarize_wire_contrast(rows)['wire_mapping_verified'])

    def test_failed_provider_cannot_look_like_contrast(self):
        rows = self.rows({})
        rows[1].update(status='error', wire_requests=[])
        self.assertFalse(probe.summarize_wire_contrast(rows)['wire_mapping_verified'])

    def test_retries_are_not_a_clean_single_request_pair(self):
        rows = self.rows({'max_tokens': 8192, 'thinking_budget': 512})
        rows[1]['wire_requests'] *= 2
        self.assertFalse(probe.summarize_wire_contrast(rows)['wire_mapping_verified'])

    def test_captured_contrast_names_changed_field(self):
        result = probe.summarize_wire_contrast(self.rows({'max_tokens': 8192, 'thinking_budget': 512}))
        self.assertTrue(result['wire_mapping_verified'])
        self.assertEqual(result['differing_top_level_fields'], ['thinking_budget'])
