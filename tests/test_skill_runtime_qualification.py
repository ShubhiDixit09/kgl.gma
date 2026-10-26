import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.build_skill_runtime_qualification import build


class SkillRuntimeQualificationTest(unittest.TestCase):
    def test_missing_official_assets_fails_closed_before_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'qualification.py';receipt=build(target=path)
            source=path.read_text()
            output=Path(directory)/'qualification.json'
            source=source.replace("Path('/kaggle/working/skill-runtime-qualification.json')",f'Path({str(output)!r})')
            source=source.replace("Path('/kaggle/input')",f'Path({str(Path(directory)/"missing")!r})')
            result=subprocess.run([sys.executable,'-c',source],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads(output.read_text())
            self.assertEqual(report['status'],'failed')
            self.assertEqual(report['error_type'],'FileNotFoundError')
            self.assertNotIn('actors',report)
            self.assertEqual(report['gemma_inference_requests'],0)
            self.assertEqual(len(receipt['actors_sha256']['retrieval']),4)
            self.assertEqual(len(receipt['actors_sha256']['verified_edit']),4)
