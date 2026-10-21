from pathlib import Path
import sys
import tempfile
import unittest

from agent_tools.evidence import fingerprint, freshness, observe


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / 'source.py').write_text('x=1')

    def test_content_change_invalidates_even_same_length(self):
        record = observe(self.root, ['source.py'], [sys.executable, '-c', 'print(1)'])
        self.assertEqual(record['repeat_stability'], 'stable')
        self.assertTrue(freshness(self.root, record)['record_matches_declared_inputs'])
        (self.root / 'source.py').write_text('x=2')
        self.assertEqual(freshness(self.root, record)['changed_files'], ['source.py'])

    def test_pass_exit_is_not_semantic_correctness(self):
        record = observe(self.root, ['source.py'], [sys.executable, '-c', 'pass'])
        self.assertEqual(record['runs'][0]['exit_code'], 0)
        self.assertEqual(record['semantic_verdict'], 'unresolved')

    def test_probe_that_changes_source_cannot_claim_freshness(self):
        command = [sys.executable, '-c', "from pathlib import Path; Path('source.py').write_text('x=2')"]
        record = observe(self.root, ['source.py'], command, repeats=1)
        self.assertFalse(record['source_endpoints_equal'])
        self.assertFalse(freshness(self.root, record)['record_matches_declared_inputs'])

    def test_changed_reproducer_invalidates_unchanged_source(self):
        probe = self.root / 'probe.py'
        probe.write_text('assert 1 == 1')
        record = observe(self.root, ['source.py'], [sys.executable, str(probe)], artifacts=[probe])
        probe.write_text('assert 1 == 2')
        result = freshness(self.root, record)
        self.assertTrue(result['declared_files_unchanged'])
        self.assertFalse(result['record_matches_declared_inputs'])

    def test_transient_restored_mutation_has_no_guarantee(self):
        command = [sys.executable, '-c', "from pathlib import Path; p=Path('source.py'); old=p.read_bytes(); p.write_text('x=2'); p.write_bytes(old)"]
        record = observe(self.root, ['source.py'], command, repeats=1)
        self.assertTrue(record['source_endpoints_equal'])
        self.assertIn('cannot detect temporary mutations', record['limits'])

    def test_timeout_has_no_stability_claim(self):
        record = observe(self.root, ['source.py'], [sys.executable, '-c', 'import time; time.sleep(5)'], timeout=0.1)
        self.assertEqual(record['repeat_stability'], 'unmeasured')
        self.assertTrue(all(run['status'] == 'timeout' for run in record['runs']))

    def test_truncated_output_cannot_claim_stability(self):
        command = [sys.executable, '-c', "print('x' * (1024**2 + 1)); print('FINAL_MARKER')"]
        record = observe(self.root, ['source.py'], command)
        self.assertEqual(record['repeat_stability'], 'unmeasured')
        self.assertTrue(all(run['status'] == 'output_limit' for run in record['runs']))
        self.assertIsNone(record['runs'][0]['stdout_sha256'])
        self.assertIn('FINAL_MARKER', record['runs'][0]['stdout_tail'])

    def test_deleted_and_added_scope_files_invalidate(self):
        record = observe(self.root, ['source.py', 'new.py'], [sys.executable, '-c', 'pass'])
        (self.root / 'source.py').unlink()
        (self.root / 'new.py').write_text('new')
        self.assertEqual(freshness(self.root, record)['changed_files'], ['new.py', 'source.py'])

    def test_unsafe_or_unbounded_scopes_rejected(self):
        for files in ([], ['../outside.py'], [str(self.root / 'source.py')]):
            with self.assertRaises(ValueError):
                fingerprint(self.root, files)
        with self.assertRaises(ValueError):
            fingerprint(self.root, ['source.py'], byte_limit=1)


if __name__ == '__main__':
    unittest.main()
