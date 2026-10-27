import unittest

from scripts.freeze_external_panel import freeze_external


class ExternalPanelTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{'instance_id': f'r{r}_{i}', 'repo': f'owner/repo{r}'}
                     for r in range(7) for i in range(8)]

    def test_order_invariant_balanced_bounded_and_unexposed(self):
        a = freeze_external(self.rows, ['owner/repo6'], ['r0_0'])
        b = freeze_external(list(reversed(self.rows)), ['OWNER/REPO6'], ['r0_0'])
        self.assertEqual(a, b)
        self.assertEqual(a['planned'], 24)
        self.assertEqual(set(a['selected_by_repo'].values()), {4})
        self.assertNotIn('owner/repo6', a['selected_by_repo'])
        self.assertNotIn('r0_0', a['selected_task_ids'])
        self.assertFalse(a['reference_controls_run'])
        self.assertFalse(a['environment_qualified'])
        self.assertFalse(a['repository_transfer_claim'])
        self.assertEqual(a['model_runs'], 0)

    def test_public_repository_alias_case_cannot_enter_panel(self):
        public = [{'instance_id': 'public'+str(i), 'repo': r} for i, r in enumerate(
                  ['FASTAPI/FastAPI', 'Textualize/Rich', 'PSF/Requests', 'Encode/HTTPX',
                   'Tiangolo/FastAPI', 'willmcgugan/rich', 'requests/requests',
                   'kennethreitz/requests'])]
        result = freeze_external(self.rows + public, [], [])
        self.assertFalse(set(result['selected_task_ids']) & {r['instance_id'] for r in public})

    def test_no_shrink_or_reuse_when_cap_or_repository_minimum_fails(self):
        with self.assertRaises(ValueError):
            freeze_external(self.rows, ['owner/repo5', 'owner/repo6'], [])
        with self.assertRaises(ValueError):
            freeze_external(self.rows, [], [], count=29)
        with self.assertRaises(ValueError):
            freeze_external(self.rows, [], [r['instance_id'] for r in self.rows])

    def test_outcomes_and_private_content_never_influence_selection(self):
        for field in ('resolved', 'patch', 'test_patch', 'problem_statement', 'duration_seconds'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                freeze_external([dict(self.rows[0], **{field: 'not metadata'})] + self.rows[1:], [], [])

    def test_duplicate_ids_and_invalid_limits_fail_before_filtering(self):
        with self.assertRaises(ValueError):
            freeze_external(self.rows + [dict(self.rows[0], repo='fastapi/fastapi')], [], [])
        for kwargs in ({'count':True}, {'min_repositories':0}, {'max_per_repository':1.5},
                       {'count':2}, {'seed':''}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                freeze_external(self.rows, [], [], **kwargs)


if __name__ == '__main__':
    unittest.main()
