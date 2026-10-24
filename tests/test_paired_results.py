import unittest
from scripts.compare_paired_results import compare


def rows(outcomes):
    return [{'task_id': t, 'resolved': v} for t, v in outcomes.items()]


class PairedResultsTests(unittest.TestCase):
    def test_partial_costs_and_zero_values_remain_explicit(self):
        report = compare(['a', 'b'], iter([{'task_id':'a', 'resolved':False,
                         'tool_calls':0, 'duration_seconds':0, 'patch_chars':0}]), [])
        costs = report['all_planned_tasks']['arms']['control']['observed_costs']
        self.assertEqual(costs['tool_calls_total'], 0)
        self.assertEqual(costs['empty_patches_observed'], 1)
        self.assertEqual(costs['duration_rows_missing'], 1)
        self.assertIsNone(report['all_planned_tasks']['arms']['candidate']['observed_costs']['tool_calls_total'])

    def test_invalid_costs_are_rejected(self):
        for field, value in [('tool_calls',True), ('tool_calls',1.5),
                             ('patch_chars',-1), ('duration_seconds',float('nan')),
                             ('duration_seconds',float('inf'))]:
            with self.assertRaises(ValueError):
                compare(['a'], [{'task_id':'a','resolved':False,field:value}], [])

    def test_one_discordant_task_does_not_establish_promotion(self):
        r = compare(['a', 'b', 'c'], rows({'a': True, 'b': False, 'c': False}),
                    rows({'a': True, 'b': True, 'c': False}), uncalibrated=['c'])
        p = r['all_planned_tasks']
        self.assertEqual(p['candidate_only_repairs'], ['b'])
        self.assertEqual(p['exact_paired_sign_test_two_sided_p'], 1.0)
        self.assertEqual(p['net_resolved_bounds'], [1, 1])
        self.assertEqual(p['arms']['candidate']['planned'], 3)
        self.assertEqual(r['calibration_passing_subset']['arms']['candidate']['planned'], 2)
        self.assertFalse(r['promotion_established'])

    def test_missing_and_error_are_unknown_not_failures(self):
        r = compare(['a', 'b', 'c'], rows({'a': True, 'b': False}),
                    [{'task_id': 'a', 'resolved': None, 'execution_status': 'evaluation_error'},
                     {'task_id': 'b', 'resolved': True}])['all_planned_tasks']
        self.assertEqual(r['unknown_pairs'], ['a', 'c'])
        self.assertEqual(r['net_resolved_bounds'], [-1, 3])
        self.assertEqual(r['arms']['candidate']['unknown_or_missing'], 2)
        self.assertEqual(r['arms']['candidate']['resolution_upper_bound'], 1)

    def test_invalid_or_unpaired_inputs_rejected(self):
        cases = [(['a', 'a'], [], [], []), ([], [], [], []),
                 (['a'], rows({'b': True}), [], []),
                 (['a'], rows({'a': True}) * 2, [], []),
                 (['a'], [{'task_id': 'a', 'resolved': 1}], [], []),
                 (['a'], [{'task_id': 'a', 'resolved': False, 'execution_status': 'evaluation_error'}], [], []),
                 (['a'], [], [], ['b'])]
        for tasks, a, b, uncalibrated in cases:
            with self.subTest(tasks=tasks, control=a, excluded=uncalibrated):
                with self.assertRaises(ValueError):
                    compare(tasks, a, b, uncalibrated=uncalibrated)

    def test_symmetry_and_empty_calibrated_subset(self):
        tasks = [str(i) for i in range(6)]
        a, b = rows(dict.fromkeys(tasks, False)), rows(dict.fromkeys(tasks, True))
        forward = compare(tasks, a, b, uncalibrated=tasks)
        reverse = compare(tasks, b, a)
        p = forward['all_planned_tasks']
        self.assertEqual(p['exact_paired_sign_test_two_sided_p'], 0.03125)
        self.assertEqual(p['exact_paired_sign_test_two_sided_p'], reverse['all_planned_tasks']['exact_paired_sign_test_two_sided_p'])
        self.assertEqual(forward['calibration_passing_subset']['arms']['control']['resolution_lower_bound'], None)


if __name__ == '__main__':
    unittest.main()
