import copy
import unittest

from scripts.audit_training_manifest import audit


class TrainingManifestTest(unittest.TestCase):
    def row(self, repo='example/repair', instance='one', content='a'):
        return {'repo':repo,'instance_id':instance,'content_sha256':content*64,
                'dataset_id':'example/trajectories','revision':'a'*40,
                'dataset_license':'MIT','repository_license':'MIT','resolved':True}

    def test_overlap_unknown_licenses_and_missing_pins_stay_out(self):
        overlap=self.row(repo='FastAPI/FastAPI')
        unknown=dict(self.row(),repository_license=None)
        unpinned=dict(self.row(),revision='main')
        result=audit([overlap,unknown,unpinned],['fastapi/fastapi'])
        self.assertEqual(result['eligible_metadata_rows'],0)
        self.assertEqual(result['input_rows'],3)
        self.assertEqual(result['rejected_rows'],3)
        self.assertFalse(result['training_ready'])

    def test_same_issue_in_different_formats_is_not_independent_data(self):
        a=self.row(); b=dict(a,content_sha256='b'*64,dataset_id='example/xml')
        result=audit([b,a],['evaluation/held-out'])
        self.assertEqual(result['eligible_metadata_rows'],1)
        self.assertEqual(result['rejections']['repeated_issue_or_format'],1)

    def test_cross_repo_content_duplicates_are_dropped_symmetrically(self):
        rows=[self.row(repo='alpha/repo'),self.row(repo='beta/repo')]
        result=audit(rows,['evaluation/held-out'])
        self.assertEqual(result['rejections']['cross_repository_content_duplicate'],2)
        self.assertEqual(result['eligible_metadata_rows'],0)

    def test_duplicate_of_blocked_eval_content_is_also_excluded(self):
        rows=[self.row(repo='evaluation/held-out'),self.row(repo='renamed/copy')]
        result=audit(rows,['evaluation/held-out'])
        self.assertEqual(result['eligible_metadata_rows'],0)
        self.assertEqual(result['rejections']['evaluation_content_overlap'],1)
        self.assertEqual(result['input_rows'],2)

    def test_split_is_order_invariant_and_never_splits_repository(self):
        rows=[self.row(repo=f'example/r{i}',instance=str(j),content=hex(i+1)[2:])
              for i in range(8) for j in range(2)]
        before=copy.deepcopy(rows)
        result=audit(rows,['evaluation/held-out'])
        self.assertEqual(result,audit(list(reversed(rows)),['evaluation/held-out']))
        repos=[set(p['repositories']) for p in result['partitions'].values()]
        self.assertFalse(repos[0]&repos[1])
        self.assertEqual(result['input_rows'],16)
        self.assertEqual(rows,before)
