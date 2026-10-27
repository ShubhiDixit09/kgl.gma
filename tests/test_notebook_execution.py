import copy
import json
import unittest

from scripts.verify_notebook_execution import verify


class NotebookExecutionTests(unittest.TestCase):
    source = 'print("fixture")\n'
    marker = 'REPAIR_INPUT_PREFLIGHT_COMPLETE'

    def fixture(self, receipt):
        return {'cells': [{'cell_type': 'code', 'source': [self.source],
                          'outputs': [{'output_type': 'stream', 'name': 'stdout',
                                       'text': [self.marker + ' ', json.dumps(receipt) + '\n']}]}]}

    def test_empty_successful_notebook_is_rejected(self):
        n = self.fixture({'status': 'passed'})
        n['cells'][0]['source'] = []
        n['metadata'] = {'status': 'successful'}
        with self.assertRaises(ValueError):
            verify(n, self.source, {'status': 'passed'}, self.marker)

    def test_source_marker_without_application_stdout_is_rejected(self):
        n = self.fixture({'status': 'passed'})
        n['cells'][0]['outputs'] = []
        with self.assertRaises(ValueError):
            verify(n, self.source, {'status': 'passed'}, self.marker)

    def test_stale_artifact_duplicate_receipts_and_extra_code_rejected(self):
        receipt = {'status': 'passed'}
        good = self.fixture(receipt)
        with self.assertRaises(ValueError):
            verify(good, self.source, {'status': 'blocked'}, self.marker)
        for field in ('outputs', 'cells'):
            n = copy.deepcopy(good)
            target = n['cells'][0][field] if field == 'outputs' else n[field]
            target.extend(copy.deepcopy(target))
            with self.assertRaises(ValueError):
                verify(n, self.source, receipt, self.marker)

    def test_blocked_diagnostic_can_be_verified_without_passing_inputs(self):
        receipt = {'status': 'blocked', 'checks': []}
        n = self.fixture(receipt)
        n['cells'][0]['outputs'].append({'output_type': 'error', 'ename': 'RuntimeError'})
        result = verify(n, self.source, receipt, self.marker)
        self.assertTrue(result['saved_source_matches'])
        self.assertFalse(result['input_preflight_passed'])
        self.assertEqual(result['execution_errors'], ['RuntimeError'])

    def test_pass_requires_matching_source_stdout_and_artifact(self):
        receipt = {'status': 'passed', 'checks': [
            {'check': c, 'passed': True} for c in ('python', 'competition',
            'official_wheelhouse', '31b_model', 'frozen_compatibility_wheels',
            'acquired_test_wheels')], 'model_loaded': False, 'gemma_inference_requests': 0}
        result = verify(self.fixture(receipt), self.source, receipt, self.marker)
        self.assertTrue(result['input_preflight_passed'])
        self.assertFalse(result['authenticated_version'])

    def test_pass_label_without_six_checks_is_not_readiness(self):
        receipt = {'status': 'passed', 'checks': []}
        result = verify(self.fixture(receipt), self.source, receipt, self.marker)
        self.assertFalse(result['input_preflight_passed'])


if __name__ == '__main__':
    unittest.main()
