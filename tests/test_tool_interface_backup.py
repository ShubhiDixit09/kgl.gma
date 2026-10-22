import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.audit_tool_interface_backup import audit, ROOT


class ToolInterfaceBackupTests(unittest.TestCase):
    def make_archive(self, path, corrupt=False):
        protocol = json.loads((ROOT / 'experiments/tool-interface-pilot-v1.json').read_bytes())
        record = json.loads((ROOT / 'results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json').read_bytes())
        files = {
            'embedded-sources.json': json.dumps({'pack_sha256':record['embedded_source_pack_sha256']}).encode(),
            'run-manifest.json': json.dumps({'protocol':protocol, 'status':'prepared'}).encode(),
        }
        for arm in protocol['arm_order']:
            files[f'artifacts/{arm}/agent.yaml'] = (ROOT / f'data/pilots/tool-interface-v1/{arm}/agent.yaml').read_bytes()
        manifest = {'files':{name:{'sha256':hashlib.sha256(content).hexdigest(), 'bytes':len(content)}
                             for name, content in files.items()}}
        if corrupt:
            files['run-manifest.json'] = b'{}'
        with zipfile.ZipFile(path, 'w') as archive:
            for name, content in files.items():
                archive.writestr(name, content)
            archive.writestr('SNAPSHOT.json', json.dumps(manifest))

    def test_prepared_checkpoint_is_verified_but_incomplete(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as folder:
            path = Path(folder) / 'checkpoint.zip'
            self.make_archive(path)
            result = audit(path)
            self.assertEqual(result['files_verified'], 4)
            self.assertFalse(result['complete_task_accounting'])
            self.assertEqual(result['rows'], [])

    def test_hash_mismatch_rejected_before_interpretation(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as folder:
            path = Path(folder) / 'checkpoint.zip'
            self.make_archive(path, corrupt=True)
            with self.assertRaisesRegex(ValueError, 'Snapshot payload mismatch'):
                audit(path)


if __name__ == '__main__':
    unittest.main()
