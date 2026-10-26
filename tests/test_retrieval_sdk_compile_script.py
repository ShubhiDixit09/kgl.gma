import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.build_retrieval_sdk_compile import build


class RetrievalSdkCompileScriptTest(unittest.TestCase):
    def test_generated_script_starts_and_reports_missing_assets_without_false_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'compile.py'
            build(target=target)
            source=target.read_text()
            result=Path(folder)/'result.json'
            # Redirect only environment paths, retaining actual startup, signal
            # handling, checkpoint reporting and the missing-assets error path.
            source=source.replace("Path('/kaggle/working/retrieval-sdk-compile.json')",f'Path({str(result)!r})')
            source=source.replace("Path('/kaggle/input')",f'Path({str(Path(folder)/"missing-input")!r})')
            completed=subprocess.run([sys.executable,'-c',source],capture_output=True,text=True,timeout=10)
            self.assertEqual(completed.returncode,0,completed.stderr)
            report=json.loads(result.read_text())
            self.assertEqual(report['status'],'failed')
            self.assertEqual(report['error_type'],'FileNotFoundError')
            self.assertEqual(report['stage'],'find_official_wheelhouse')
            self.assertEqual(report['model_requests'],0)
            self.assertIn('RETRIEVAL_REAL_SDK_COMPLETE',completed.stdout)
