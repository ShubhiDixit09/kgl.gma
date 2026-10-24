import unittest
from scripts.summarize_calibration import summarize

PANEL = {'selected_task_ids':['a','b'],
         'selection':[{'instance_id':'a','repo':'one'}, {'instance_id':'b','repo':'two'}]}


def row(mode, task, value):
    return {'control':mode, 'task_id':task, 'resolved':value}


class CalibrationSummaryTests(unittest.TestCase):
    def test_failed_reference_keeps_primary_denominator(self):
        r = summarize(PANEL, [row('empty','a',False), row('empty','b',False),
                              row('reference','a',True), row('reference','b',False)])
        self.assertEqual(r['primary_model_denominator'],2)
        self.assertEqual(r['counts']['calibrated'],1)
        self.assertEqual(r['counts']['reference_failed'],1)
        self.assertEqual(r['by_repo']['two']['reference_failed'],1)
        self.assertTrue(r['all_control_outcomes_known'])

    def test_missing_and_evaluation_error_stay_unknown(self):
        r = summarize(PANEL, [dict(row('empty','a',None), execution_status='evaluation_error')])
        self.assertEqual(r['counts']['unknown_or_incomplete'],2)
        self.assertEqual(r['missing_control_rows'],3)
        self.assertEqual(r['known_control_outcomes'],0)
        self.assertIsNone(r['task_matrix'][1]['reference_resolved'])

    def test_passing_empty_control_is_anomaly_even_if_reference_passes(self):
        r = summarize(PANEL, [row('empty','a',True),row('empty','b',False),
                              row('reference','a',True),row('reference','b',True)])
        self.assertTrue(r['has_negative_control_anomaly'])
        self.assertEqual(r['counts']['calibrated'],1)
        self.assertEqual(r['counts']['negative_control_anomaly'],1)

    def test_duplicate_out_of_order_and_extra_rows_rejected(self):
        cases = [[row('reference','a',True)],
                 [row('empty','a',False)]*2,
                 [row('empty','b',False)],
                 [row('empty','a',False), row('empty','b',False),row('reference','a',True),row('reference','b',True),row('reference','b',True)]]
        for rows in cases:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(PANEL, rows)

    def test_fake_boolean_and_error_with_known_grade_rejected(self):
        for invalid in [row('empty','a',1),dict(row('empty','a',False),execution_status='evaluation_error')]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                summarize(PANEL,[invalid])


if __name__ == '__main__':
    unittest.main()
