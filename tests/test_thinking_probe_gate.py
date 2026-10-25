import importlib.util
from pathlib import Path
import unittest


class ThinkingProbeGateTests(unittest.IsolatedAsyncioTestCase):
    async def test_unverified_mapping_stops_before_harness_import_or_gpu_work(self):
        path = Path(__file__).resolve().parents[1] / 'scripts' / 'run_thinking_budget_probe.py'
        spec = importlib.util.spec_from_file_location('thinking_probe_gate_subject', path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with self.assertRaisesRegex(RuntimeError, 'real HTTP thinking-budget contrast'):
            await module.run_probe(None, None, {}, {'wire_mapping_verified': False}, [])
