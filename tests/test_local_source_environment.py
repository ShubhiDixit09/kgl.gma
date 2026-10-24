import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.local_source_environment import wrap_backend


class SourceEnvironmentTests(unittest.TestCase):
    def test_actor_and_verifier_commands_load_snapshot_and_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'workspace'; root.mkdir()
            external = Path(directory) / 'external'; external.mkdir()
            for folder, value in [(external, 'global'), (root / 'src', 'snapshot')]:
                package = folder / 'toy_package'; package.mkdir(parents=True)
                (package / '__init__.py').write_text(f'value = {value!r}')
            class Backend:
                def exec(self, container_id, command, timeout=90):
                    return subprocess.run(command.replace('/workspace', str(root)), shell=True,
                        executable='/bin/bash', cwd=root, capture_output=True, text=True,
                        timeout=timeout, env={**os.environ, 'PYTHONPATH':str(external)})
            manager = Backend()
            command = f'{sys.executable} -s -c "import toy_package; print(toy_package.value)"'
            self.assertEqual(manager.exec('actor',command).stdout.strip(),'global')
            restore, identity = wrap_backend(Backend)
            try:
                for container in ('actor', 'verifier'):
                    result = manager.exec(container, command, timeout=300)
                    self.assertEqual(result.returncode,0)
                    self.assertEqual(result.stdout.strip(),'snapshot')
                self.assertEqual(identity['environment'],'subprocess_source_layout_v3_actor_and_scorer')
            finally:
                restore()
            self.assertEqual(manager.exec('actor',command).stdout.strip(),'global')

    def test_forwarding_keeps_timeout_arguments_and_result(self):
        calls = []
        token = object()
        class Backend:
            def exec(self, container_id, cmd, timeout=90, *, marker=None):
                calls.append((container_id,cmd,timeout,marker)); return token
        restore, _ = wrap_backend(Backend)
        try:
            self.assertIs(Backend().exec('verification',cmd='exit 7',timeout=300,marker='same'),token)
            self.assertEqual(calls[-1][0],'verification')
            self.assertTrue(calls[-1][1].endswith('exit 7'))
            self.assertEqual(calls[-1][2:],(300,'same'))
        finally:
            restore()

    def test_unknown_backend_fails_before_mutation(self):
        class Backend:
            def exec(self, container_id, payload): pass
        original = Backend.exec
        with self.assertRaisesRegex(RuntimeError,'Unsupported'):
            wrap_backend(Backend)
        self.assertIs(Backend.exec,original)

    def test_double_install_fails_and_does_not_override_restore(self):
        class Backend:
            def exec(self, container_id, command): return command
        restore, _ = wrap_backend(Backend)
        try:
            with self.assertRaisesRegex(RuntimeError,'already installed'):
                wrap_backend(Backend)
        finally:
            restore()
