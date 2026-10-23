import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.preflight_frozen_notebook import check

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / 'notebooks/frozen-guarded-tools-v3-2026-10-24.ipynb'


class FrozenNotebookPreflightTests(unittest.TestCase):
    def mutate(self, transform):
        notebook = json.loads(NOTEBOOK.read_bytes())
        transform(notebook)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'notebook.ipynb'
            path.write_text(json.dumps(notebook))
            return check(path)

    def test_corrected_notebook_imports_without_checkout_or_gpu(self):
        report = check(NOTEBOOK)
        self.assertEqual(report['code_cells_compiled'], 4)
        self.assertEqual(len(report['agent_sha256']), 2)

    def test_version_five_missing_dependency_fails_before_gpu(self):
        def restore_bad_import(notebook):
            setup = notebook['cells'][3]
            setup['source'] = ['from scripts.build_pilot import measured_config\n', *setup['source']]
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            self.mutate(restore_bad_import)
        self.assertIn("No module named 'scripts.preflight_archive'", caught.exception.stderr)

    def test_source_pack_digest_cannot_be_bypassed(self):
        def damage_digest(notebook):
            cell = notebook['cells'][1]
            cell['source'] = [''.join(cell['source']).replace(
                '74107389402d7aaacb683233e57e77de1944bcfc11e541ccfd7ca19c68ab7af3', '0' * 64)]
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            self.mutate(damage_digest)


if __name__ == '__main__':
    unittest.main()
