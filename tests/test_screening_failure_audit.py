import unittest

from scripts.screening_failure_audit import patch_shape, summarize


class FailureAuditTests(unittest.TestCase):
    def test_patch_shape_keeps_unknown_cause_separate(self):
        self.assertEqual(patch_shape({'execution_status': 'evaluation_error', 'resolved': None}), 'evaluation_error')
        self.assertEqual(patch_shape({'execution_status': 'completed', 'resolved': False,
                                      'patch_chars': 0, 'changed_paths': []}), 'no_patch')
        self.assertEqual(patch_shape({'execution_status': 'completed', 'resolved': False,
                                      'patch_chars': 20, 'changed_paths': ['repro.py']}),
                         'scratch_named_paths_only')
        self.assertEqual(patch_shape({'execution_status': 'completed', 'resolved': False,
                                      'patch_chars': 20, 'changed_paths': ['src/code.py']}),
                         'patch_unresolved')

    def test_only_scored_pairs_count_as_wins(self):
        def row(task, resolved):
            return {'task_id': task, 'execution_status': 'completed' if resolved is not None
                    else 'evaluation_error', 'resolved': resolved, 'patch_chars': 0,
                    'changed_paths': []}
        verified = {'archive_sha256': 'archive', 'source_pack_sha256': 'source',
                    'run_status': 'running', 'complete_task_accounting': False,
                    'arms': {'baseline': {'rows': [row('fastapi_13713', False),
                                                    row('fastapi_15785', None)]},
                             'qualified_evidence': {'rows': [row('fastapi_13713', True),
                                                             row('fastapi_15785', True)]}}}
        report = summarize(verified)
        self.assertEqual(report['paired'], {'comparable': 1, 'evidence_only_wins': 1,
                                             'baseline_only_wins': 0})
        self.assertEqual(report['arms']['baseline']['evaluation_error'], 1)
        self.assertFalse(report['complete_task_accounting'])


if __name__ == '__main__':
    unittest.main()
