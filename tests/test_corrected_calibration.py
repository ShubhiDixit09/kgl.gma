import importlib.util
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class CorrectedCalibrationTests(unittest.TestCase):
    def test_fixture_version_and_legacy_cap_come_from_snapshot_declaration(self):
        adapter = module('calibration_environment_v4')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / 'snapshots').mkdir()
            for task, declaration, expected in (
                ('requests_old', 'pytest>=2.8.0,<=6.2.5\npytest-httpbin==2.0.0\n', 'requests-legacy'),
                ('requests_new', 'pytest>=8\npytest-httpbin==2.1.0\n', 'requests-modern')):
                with tarfile.open(root / 'snapshots' / (task + '.tgz'), 'w:gz') as archive:
                    raw = declaration.encode(); info = tarfile.TarInfo('./requirements-dev.txt'); info.size = len(raw)
                    archive.addfile(info, io.BytesIO(raw))
                profile = adapter.dependency_profile(task, root)
                self.assertEqual(profile['profile'], expected)
                self.assertFalse(profile['system_site_packages'])
                self.assertNotIn('text', profile['declarations'][0])

    def test_recovery_rejects_changed_patch_and_ignores_private_verification(self):
        runner = module('run_corrected_calibration')
        patch = 'diff --git a/a.py b/a.py\n+fixed\n'
        digest = hashlib.sha256(patch.encode()).hexdigest()
        expected = {'verbose': [{'patch_chars': len(patch), 'patch_sha256': digest}]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'changed.patch').write_text(patch + 'modified')
            private = root / 'private-verification'; private.mkdir()
            (private / 'reference.patch').write_text(patch)
            self.assertEqual(runner.recover_actor_patches(root, expected), {})
            (root / 'actor.patch').write_text(patch)
            self.assertEqual(runner.recover_actor_patches(root, expected), {digest: patch})


if __name__ == '__main__':
    unittest.main()
