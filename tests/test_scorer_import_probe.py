import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.scorer_import_probe import install_probe


class ScorerImportProbeTests(unittest.IsolatedAsyncioTestCase):
    async def test_probe_keeps_original_verification_command_timeout_and_result(self):
        calls = []
        expected = SimpleNamespace(exit_code=7, stdout='original stdout', stderr='original stderr')
        async def execute(*args, **kwargs):
            calls.append((args, kwargs))
            return expected
        verification = ModuleType('swegemma.harness.verification')
        verification.sandbox_exec = execute
        harness = ModuleType('swegemma.harness')
        harness.verification = verification
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, {
                'swegemma': ModuleType('swegemma'), 'swegemma.harness': harness,
                'swegemma.harness.verification': verification}):
            install_probe(directory + '/probe')
            command = 'cd /workspace && python3 -s -m pytest tests/test_sample.py'
            result = await verification.sandbox_exec('sandbox', 'container', command, timeout=300)
        self.assertIs(result, expected)
        self.assertEqual(calls[-1], (('sandbox', 'container', command), {'timeout':300}))
        self.assertEqual(len(calls), 2)

    async def test_diagnostic_failure_does_not_skip_or_change_verification(self):
        calls = []
        async def execute(*args, **kwargs):
            calls.append((args, kwargs))
            if len(calls) == 1:
                raise RuntimeError('probe failed')
            return 'original result'
        verification = ModuleType('swegemma.harness.verification')
        verification.sandbox_exec = execute
        harness = ModuleType('swegemma.harness')
        harness.verification = verification
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, {
                'swegemma': ModuleType('swegemma'), 'swegemma.harness': harness,
                'swegemma.harness.verification': verification}):
            install_probe(directory + '/probe')
            result = await verification.sandbox_exec('sandbox', 'container', 'python3 -s -m pytest test.py', timeout=300)
        self.assertEqual(result, 'original result')
        self.assertEqual(len(calls), 2)

    async def test_source_layout_variant_is_explicit_and_leaves_other_commands_alone(self):
        calls = []
        async def execute(*args, **kwargs):
            calls.append((args, kwargs))
            return SimpleNamespace(exit_code=0, stdout='', stderr='')
        verification = ModuleType('swegemma.harness.verification')
        verification.sandbox_exec = execute
        harness = ModuleType('swegemma.harness')
        harness.verification = verification
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, {
                'swegemma': ModuleType('swegemma'), 'swegemma.harness': harness,
                'swegemma.harness.verification': verification}):
            install_probe(directory + '/probe', source_layout=True)
            await verification.sandbox_exec('sandbox', 'container', 'git status', timeout=90)
            self.assertEqual(calls[-1], (('sandbox', 'container', 'git status'), {'timeout':90}))
            await verification.sandbox_exec('sandbox', 'container', 'python3 -s -m pytest test.py', timeout=300)
            command, options = calls[-1][0][-1], calls[-1][1]
            self.assertIn('if [ -d src ]', command)
            self.assertIn('PYTHONPATH=', command)
            self.assertTrue(command.endswith('python3 -s -m pytest test.py'))
            self.assertEqual(options, {'timeout':300})
