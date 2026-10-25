import unittest
from unittest.mock import patch
from scripts.evaluate_retrieval import evaluate


class RetrievalEvaluationTest(unittest.TestCase):
    def test_labels_not_sent_and_partial_recall_reported(self):
        report={'results':[{'path':'src/a.py'}], 'scan':{'incomplete':False},'elapsed_seconds':0.01}
        with patch('scripts.evaluate_retrieval.retrieve', return_value=report) as tool:
            out=evaluate([{'repo_root':'/repo','query':'repair_symbol','expected_paths':['src/a.py','src/b.py']}])
            tool.assert_called_once_with('/repo','repair_symbol',top_k=6,ranking='lexical')
        self.assertEqual(out['macro_file_recall'],0.5)
        self.assertEqual(out['all_files_hit_rate'],0)
        self.assertEqual(out['any_file_hit_rate'],1)
        self.assertNotIn('repair_symbol',str(out))

    def test_unknown_fields_and_invalid_labels_rejected(self):
        for case in [{'repo_root':'/r','query':'x','expected_paths':[]},
                     {'repo_root':'/r','query':'x','expected_paths':['../a']},
                     {'repo_root':'/r','query':'x','expected_paths':['a'],'gold_patch':'secret'}]:
            with self.assertRaises(ValueError):evaluate([case])
