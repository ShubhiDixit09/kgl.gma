import unittest
from scripts.freeze_confirmation_panel import freeze


class ConfirmationPanelTests(unittest.TestCase):
    def setUp(self):
        self.metadata = [{'instance_id': f'{repo}_{i}', 'repo': repo}
                         for repo in ['a', 'b', 'c'] for i in range(10)]

    def test_deterministic_balanced_and_excludes_exposure(self):
        a = freeze(self.metadata, ['a_0', 'b_0'], count=12)
        b = freeze(list(reversed(self.metadata)), ['b_0', 'a_0'], count=12)
        self.assertEqual(a, b)
        self.assertEqual(a['selected_by_repo'], {'a': 4, 'b': 4, 'c': 4})
        self.assertFalse(set(a['selected_task_ids']) & {'a_0', 'b_0'})
        self.assertEqual(a['repository_transfer_eligible_task_count'], 10)
        self.assertFalse(a['repository_transfer_claim'])

    def test_private_content_rejected_by_selector(self):
        for key in ['problem_statement', 'patch', 'test_patch', 'resolved']:
            with self.subTest(key=key), self.assertRaises(ValueError):
                freeze([dict(self.metadata[0], **{key: 'private'})], [], count=1)

    def test_no_silent_shrink_or_duplicate_tasks(self):
        with self.assertRaises(ValueError):
            freeze(self.metadata, [], count=31)
        with self.assertRaises(ValueError):
            freeze(self.metadata + [self.metadata[0]], [], count=1)
        with self.assertRaises(ValueError):
            freeze(self.metadata, [r['instance_id'] for r in self.metadata], count=1)

    def test_exhausted_small_repository_does_not_duplicate_tasks(self):
        metadata = [{'instance_id': 'small_1', 'repo': 'small'}] + self.metadata[:10]
        r = freeze(metadata, [], count=11)
        self.assertEqual(len(set(r['selected_task_ids'])), 11)
        self.assertEqual(r['selected_by_repo'], {'a': 10, 'small': 1})

    def test_invalid_metadata_and_counts_fail_closed(self):
        for row in [{'instance_id': '', 'repo': 'a'}, {'instance_id': ' a', 'repo': 'a'},
                    {'instance_id': 'a'}, {'instance_id': 3, 'repo': 'a'}]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                freeze([row], [], count=1)
        for count in [0, -1, True, 1.5]:
            with self.subTest(count=count), self.assertRaises(ValueError):
                freeze(self.metadata, [], count=count)


if __name__ == '__main__':
    unittest.main()
