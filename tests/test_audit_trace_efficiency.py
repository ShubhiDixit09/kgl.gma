import json
from pathlib import Path
import tempfile
import unittest

from scripts.audit_trace_efficiency import audit, summarize_trace


class EfficiencyAuditTest(unittest.TestCase):
    def test_scalar_summary_discards_private_text(self):
        trace = {'steps': [
            {'source': 'user', 'message': 'PRIVATE ISSUE'},
            {'source': 'agent', 'message': 'PRIVATE REASONING ' * 100,
             'tool_calls': [{'function_name': 'run_command', 'arguments': {'command': 'PRIVATE COMMAND'}}],
             'metrics': {'prompt_tokens': 340, 'completion_tokens': 110}},
            {'source': 'agent', 'message': 'edit now',
             'tool_calls': [{'function_name': 'edit_file', 'arguments': {'old_string': 'PRIVATE SOURCE'}}],
             'metrics': {'prompt_tokens': 500, 'completion_tokens': 70}},
        ], 'final_metrics': {'total_prompt_tokens': 840, 'total_completion_tokens': 180}}
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname) / 'concise' / 'trace_task_1.json'
            path.parent.mkdir()
            path.write_text(json.dumps(trace))
            outcome = {'task_id': 'task_1', 'resolved': True, 'patch_chars': 25,
                       'duration_seconds': 95}
            report = audit(dirname, {'concise': [outcome]})
            encoded = json.dumps(report)
            for secret in ('PRIVATE ISSUE', 'PRIVATE REASONING', 'PRIVATE COMMAND', 'PRIVATE SOURCE'):
                self.assertNotIn(secret, encoded)
            row = report['rows'][0]
            self.assertEqual(row['tool_names'], {'edit_file': 1, 'run_command': 1})
            self.assertEqual(row['max_prompt_tokens_per_turn'], 500)
            self.assertEqual(row['long_agent_messages_over_1000_chars'], 1)
            self.assertEqual(report['by_arm']['concise']['total_completion_tokens'], 180)

    def test_submit_retries_classified_without_observation_text(self):
        steps = [{'source': 'agent', 'tool_calls': [{'function_name': 'submit_patch'}],
                  'observation': {'content': json.dumps({'status': 'error', 'detail': 'PRIVATE ERROR'})}}
                 for _ in range(3)]
        result = summarize_trace({'steps': steps})
        self.assertEqual(result['submit_statuses'], {'error': 3})
        self.assertEqual(result['max_consecutive_submit_turns'], 3)
        self.assertNotIn('PRIVATE ERROR', json.dumps(result))

    def test_successful_submit_and_later_edit_are_counted_separately(self):
        steps = [
            {'source': 'agent', 'tool_calls': [{'function_name': 'submit_patch'}],
             'observation': {'content': json.dumps({'status': 'ok', 'patch_size': 23})}},
            {'source': 'agent', 'tool_calls': [{'function_name': 'edit_file'}]},
            {'source': 'agent', 'tool_calls': [{'function_name': 'submit_patch'}],
             'observation': {'content': json.dumps({'status': 'ok', 'patch_size': 27})}},
        ]
        result = summarize_trace({'steps': steps})
        self.assertEqual(result['first_submit_call_index'], 1)
        self.assertEqual(result['edit_file_calls_after_first_submit'], 1)
        self.assertEqual(result['distinct_submit_patch_sizes'], 2)
        self.assertEqual(result['submit_statuses'], {'ok': 2})

    def test_missing_trace_rejected(self):
        with tempfile.TemporaryDirectory() as dirname:
            with self.assertRaises(ValueError):
                audit(dirname, {'concise': [{'task_id': 'missing'}]})


if __name__ == '__main__':
    unittest.main()
