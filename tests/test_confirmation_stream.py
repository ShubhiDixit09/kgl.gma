import unittest
from scripts.summarize_confirmation_stream import summarize


class ConfirmationStreamTests(unittest.TestCase):
    binding = {'primary_model_task_ids': ['a', 'b'], 'reference_failed_task_ids': ['b']}

    def rows(self, ids):
        return {'task_results': [{'task_id': t, 'resolved': True, 'execution_status': 'completed'} for t in ids]}

    def test_partial_preserves_missing_denominator(self):
        data, report = summarize(self.rows(['a', 'b', 'a']), self.binding)
        self.assertEqual(len(data['candidate_rows']), 1)
        self.assertEqual(report['all_planned_tasks']['arms']['candidate']['unknown_or_missing'], 1)
        self.assertFalse(report['promotion_established'])

    def test_gap_duplicate_or_overfull_stream_rejected(self):
        for ids in (['b'], ['a', 'a'], ['a', 'b', 'b'], ['a', 'b', 'a', 'b', 'a']):
            with self.assertRaises(ValueError):
                summarize(self.rows(ids), self.binding)

    def test_complete_scalars_do_not_authenticate_archive_or_notebook(self):
        _, report = summarize(self.rows(['a', 'b', 'a', 'b']), self.binding)
        self.assertEqual(report['status'], 'all_scalar_rows_observed')
        self.assertFalse(report['raw_archive_authenticated'])
        self.assertFalse(report['notebook_completion_verified'])

    def test_error_remains_unknown_and_nonboolean_rejected(self):
        evidence = self.rows(['a'])
        evidence['task_results'][0].update(execution_status='evaluation_error', resolved=None)
        _, report = summarize(evidence, self.binding)
        self.assertEqual(report['all_planned_tasks']['arms']['control']['unknown_or_missing'], 2)
        for value in (1, 'true', None):
            evidence['task_results'][0].update(execution_status='completed', resolved=value)
            with self.assertRaises(ValueError):
                summarize(evidence, self.binding)


if __name__ == '__main__':
    unittest.main()
