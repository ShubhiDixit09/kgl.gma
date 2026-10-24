import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.environment_dependency_inventory import inspect_wheel, inventory


class DependencyInventoryTests(unittest.TestCase):
    def test_vendored_metadata_does_not_replace_wheel_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'provider.whl'
            with ZipFile(path, 'w') as archive:
                archive.writestr('provider-1.dist-info/METADATA', 'Name: pytest-httpbin\nVersion: 1\n')
                archive.writestr('pkg/vendor/other-1.dist-info/METADATA', 'Name: other\nVersion: 99\n')
                archive.writestr('provider-1.dist-info/entry_points.txt', '[pytest11]\nhttpbin = provider:fixture\n')
            result = inspect_wheel(path)
            self.assertEqual(result['name'], 'pytest-httpbin')
            self.assertEqual(result['entry_points'][0]['value'], 'provider:fixture')
            self.assertEqual(len(result['sha256']), 64)
            self.assertNotIn(tmp, str(result))

    def test_ambiguous_top_level_identity_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ambiguous.whl'
            with ZipFile(path, 'w') as archive:
                for name in ('first', 'second'):
                    archive.writestr(name + '-1.dist-info/METADATA', 'Name: pytest\nVersion: 1\n')
            with self.assertRaises(ValueError):
                inspect_wheel(path)

    def test_corrupt_wheel_does_not_hide_other_wheels_or_expose_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'broken.whl').write_bytes(b'broken')
            path = Path(tmp) / 'valid.whl'
            with ZipFile(path, 'w') as archive:
                archive.writestr('pytest-1.dist-info/METADATA', 'Name: pytest\nVersion: 1\n')
            result = inventory([Path(tmp), Path(tmp) / 'absent'])
            self.assertEqual(result['offline_wheels'][0]['name'], 'pytest')
            self.assertEqual(result['wheel_errors'][0]['error_type'], 'BadZipFile')
            self.assertFalse(result['roots'][1]['exists'])
            self.assertNotIn(tmp, str(result))


if __name__ == '__main__':
    unittest.main()
