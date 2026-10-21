import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.experiment_backup import snapshot_run


class ExperimentBackupTests(unittest.TestCase):
    def test_archive_payload_matches_manifest_and_latest_can_be_replaced(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'run'
            root.mkdir()
            artifact = root / 'result.json'
            artifact.write_bytes(b'{"resolved":false}\n')
            target = Path(temporary) / 'latest.zip'
            first = snapshot_run(root, target)
            artifact.write_bytes(b'{"resolved":true}\n')
            second = snapshot_run(root, target)
            self.assertNotEqual(first['sha256'], second['sha256'])
            with zipfile.ZipFile(target) as archive:
                manifest = json.loads(archive.read('SNAPSHOT.json'))
                for name, item in manifest['files'].items():
                    payload = archive.read(name)
                    self.assertEqual(hashlib.sha256(payload).hexdigest(), item['sha256'])
                    self.assertEqual(len(payload), item['bytes'])

    def test_recursive_archive_and_oversized_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'run'
            root.mkdir()
            (root / 'large').write_bytes(b'12345')
            with self.assertRaises(ValueError):
                snapshot_run(root, root / 'recursive.zip')
            target = Path(temporary) / 'latest.zip'
            with self.assertRaises(ValueError):
                snapshot_run(root, target, byte_limit=3)
            self.assertFalse(target.exists())
            self.assertFalse(target.with_name('latest.zip.part').exists())

    def test_existing_partial_archive_is_not_deleted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'run'
            root.mkdir()
            target = Path(temporary) / 'latest.zip'
            partial = target.with_name('latest.zip.part')
            partial.write_bytes(b'another writer')
            with self.assertRaises(FileExistsError):
                snapshot_run(root, target)
            self.assertEqual(partial.read_bytes(), b'another writer')


if __name__ == '__main__':
    unittest.main()
