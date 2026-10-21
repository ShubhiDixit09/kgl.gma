import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from scripts import kaggle_smoke


class SuitePersistenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_error_retained_and_next_task_runs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            agent = root / 'agent'
            agent.mkdir()
            (agent / 'agent.yaml').write_text('{}')
            evaluator = AsyncMock(side_effect=[RuntimeError('failure'),
                {'task_id': 'second', 'resolved': False}])
            with patch.object(kaggle_smoke, 'WORK', root), patch.object(kaggle_smoke, 'evaluate', evaluator):
                result = await kaggle_smoke.evaluate_suite(agent, None, None, ['first', 'second'])
                self.assertEqual(evaluator.await_count, 2)
                self.assertIsNone(result['results'][0]['resolved'])
                self.assertFalse(result['results'][1]['resolved'])
                journal = [json.loads(line) for line in (root/'suite-agent.jsonl').read_text().splitlines()]
                self.assertEqual(len(journal), 3)
                with self.assertRaises(FileExistsError):
                    await kaggle_smoke.evaluate_suite(agent, None, None, ['first', 'second'])

    async def test_interruption_preserves_finished_task(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            agent = root / 'agent'
            agent.mkdir()
            (agent / 'agent.yaml').write_text('{}')
            import asyncio
            evaluator = AsyncMock(side_effect=[{'task_id': 'first', 'resolved': True}, asyncio.CancelledError()])
            with patch.object(kaggle_smoke, 'WORK', root), patch.object(kaggle_smoke, 'evaluate', evaluator):
                with self.assertRaises(asyncio.CancelledError):
                    await kaggle_smoke.evaluate_suite(agent, None, None, ['first', 'second'])
            journal = [json.loads(line) for line in (root/'suite-agent.jsonl').read_text().splitlines()]
            self.assertEqual(len(journal), 2)
            self.assertTrue(journal[1]['resolved'])
            self.assertFalse((root/'suite-agent.json').exists())

    async def test_checkpoint_sees_durable_completed_row(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            agent = root / 'agent'
            agent.mkdir()
            (agent / 'agent.yaml').write_text('{}')
            saved = []
            def checkpoint(row):
                lines = (root / 'suite-agent.jsonl').read_text().splitlines()
                self.assertEqual(json.loads(lines[-1])['task_id'], row['task_id'])
                saved.append(row['task_id'])
            evaluator = AsyncMock(return_value={'task_id':'one', 'resolved':False})
            with patch.object(kaggle_smoke, 'WORK', root), patch.object(kaggle_smoke, 'evaluate', evaluator):
                await kaggle_smoke.evaluate_suite(agent, None, None, ['one'], on_task=checkpoint)
            self.assertEqual(saved, ['one'])
