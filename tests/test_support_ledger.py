from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

from agent_tools.evidence import observe
from agent_tools.support_ledger import assess


class SupportLedgerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'source.py').write_text('x=1')
        (self.root / 'other.py').write_text('y=1')
        self.source = observe(self.root, ['source.py'], [sys.executable, '-c', 'pass'], repeats=1)
        self.other = observe(self.root, ['other.py'], [sys.executable, '-c', 'pass'], repeats=1)
        self.ledger = {'schema_version': 1, 'observations': [
            {'id': 'source', 'record': self.source}, {'id': 'other', 'record': self.other}],
            'claims': [
                {'id': 'a', 'text': 'Depends on source', 'support_sets': [['source']]},
                {'id': 'b', 'text': 'Depends on a and other', 'support_sets': [['a', 'other']]},
                {'id': 'c', 'text': 'Has independent alternative', 'support_sets': [['a'], ['other']]},
            ]}

    def test_staleness_propagates_but_preserves_independent_support(self):
        (self.root / 'source.py').write_text('x=2')
        result = assess(self.root, self.ledger)
        self.assertEqual(result['claims_requiring_review'], ['a', 'b'])
        self.assertEqual(result['nodes']['c']['status'], 'matches_declared_inputs')
        self.assertEqual(result['nodes']['c']['semantic_verdict'], 'unresolved')

    def test_revocation_survives_file_restoration(self):
        (self.root / 'source.py').write_text('x=2')
        (self.root / 'source.py').write_text('x=1')
        self.assertEqual(assess(self.root, self.ledger)['claims_requiring_review'], [])
        self.ledger['revoked_observation_ids'] = ['source']
        self.assertEqual(assess(self.root, self.ledger)['claims_requiring_review'], ['a', 'b'])

    def test_empty_support_does_not_self_certify(self):
        self.ledger['claims'] = [{'id': 'a', 'text': 'No support', 'support_sets': []}]
        self.assertEqual(assess(self.root, self.ledger)['nodes']['a']['status'], 'unsupported')
        self.ledger['claims'][0]['support_sets'] = [[]]
        with self.assertRaises(ValueError):
            assess(self.root, self.ledger)

    def test_cycles_forward_references_and_duplicate_ids_are_rejected(self):
        for reference in ('a', 'b', 'missing'):
            ledger = deepcopy(self.ledger)
            ledger['claims'][0]['support_sets'] = [[reference]]
            with self.assertRaises(ValueError):
                assess(self.root, ledger)
        self.ledger['claims'][0]['id'] = 'source'
        with self.assertRaises(ValueError):
            assess(self.root, self.ledger)

    def test_unknown_scope_is_not_validity_and_conjunction_cannot_hide_stale(self):
        # A directory in place of the declared file is not hashable evidence.
        (self.root / 'source.py').unlink()
        (self.root / 'source.py').mkdir()
        result = assess(self.root, self.ledger)
        self.assertEqual(result['nodes']['a']['status'], 'unknown')
        self.assertEqual(result['nodes']['b']['status'], 'unknown')
        self.assertEqual(result['nodes']['c']['status'], 'matches_declared_inputs')
        (self.root / 'other.py').write_text('y=2')
        self.assertEqual(assess(self.root, self.ledger)['nodes']['b']['status'], 'unsupported')

    def test_assessment_never_executes_recorded_commands(self):
        target = self.root / 'must-not-exist'
        self.source['command'] = [sys.executable, '-c', f'open({str(target)!r}, "w").close()']
        assess(self.root, self.ledger)
        self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
