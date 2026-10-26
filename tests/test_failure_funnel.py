import json
from pathlib import Path
import tempfile
import unittest

from scripts.audit_failure_funnel import audit, summarize


class FailureFunnelTest(unittest.TestCase):
    def test_repetition_private_text_and_explicit_failure(self):
        calls = [{'function_name': 'edit_file', 'arguments': {'old_string': 'PRIVATE CODE'}}]
        trace = {'steps': [{'source': 'agent', 'message': 'PRIVATE REASONING',
            'tool_calls': calls, 'observation': {'content': json.dumps(
                {'status': 'error', 'changed': False, 'detail': 'PRIVATE ERROR'})}}] * 2}
        report = summarize(trace)
        self.assertEqual(report['counts']['explicit_edit_errors'], 2)
        self.assertEqual(report['counts']['repeated_identical_nonstatus_calls'], 1)
        self.assertNotIn('PRIVATE', json.dumps(report))

    def test_parallel_reply_not_assigned_to_edit(self):
        report = summarize({'steps': [{'tool_calls': [
            {'function_name': 'edit_file', 'arguments': {}},
            {'function_name': 'run_command', 'arguments': {'command': 'pytest'}}],
            'observation': {'content': '{"status":"error","changed":false}'}}]})
        self.assertNotIn('explicit_edit_errors', report['counts'])
        self.assertEqual(report['counts']['ambiguous_multi_call_observations'], 1)

    def test_success_does_not_imply_changed_file_and_strings_parse(self):
        report = summarize({'steps': [{'tool_calls': [{'function_name': 'edit_file',
            'arguments': '{"path":"private.py"}'}],
            'observation': {'content': '{"status":"ok"}'}}]})
        self.assertFalse(report['indicators']['explicit_edit_failure_observed'])
        self.assertEqual(report['first_edit_intent_call'], 1)
        self.assertNotIn('explicit_edit_not_applied', report['counts'])

    def test_missing_trace_keeps_planned_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'baseline'/'trace_one.json'; p.parent.mkdir()
            p.write_text('{"steps":[]}')
            report = audit(directory, {'baseline': [
                {'task_id': 'one', 'resolved': True, 'patch_chars': 12},
                {'task_id': 'two', 'resolved': None, 'patch_chars': 0}]})
            self.assertEqual(report['by_arm']['baseline']['planned'], 2)
            self.assertEqual(report['by_arm']['baseline']['traces_observed'], 1)
            self.assertEqual(report['by_arm']['baseline']['resolved'], 1)

    def test_unknown_function_names_do_not_export_text(self):
        r = summarize({'steps':[{'tool_calls':[{'function_name':'PRIVATE SECRET', 'arguments':'bad json'}]}]})
        self.assertNotIn('PRIVATE', json.dumps(r))
        self.assertEqual(r['counts']['calls_other'], 1)
