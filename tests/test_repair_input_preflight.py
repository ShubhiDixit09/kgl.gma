import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import check_repair_inputs as preflight
from scripts.build_repair_input_preflight import build


class RepairInputPreflightTest(unittest.TestCase):
    def fixture(self, root):
        def write(name, data):
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            return p
        data = 'competitions/gemma-4-developer-agent/'
        write(data+'tasks.jsonl', b'fixture metadata only\n')
        (root/data/'snapshots').mkdir()
        (root/data/'wheels').mkdir()
        wheelhouse = 'datasets/metric/gemma-4-developer-agent-wheelhouse/'
        for name in ('adk_submission-', 'swegemma-', 'adk_eval_core-', 'vllm-', 'torch-'):
            write(wheelhouse+name+'fixture.whl', b'presence fixture')
        model = 'models/google/gemma-4/other/'+preflight.MODEL+'/2/'
        write(model+'config.json', b'{}')
        write(model+'model.safetensors.index.json', b'{"weight_map":{"layer":"part.safetensors"}}')
        write(model+'part.safetensors', b'fixture, not model weights')
        supplemental = 'notebooks/shubhidixit06/gemma-isolated-environment-calibration/'
        wheel = {'filename': 'fixture.whl', 'bytes': 4,
                 'sha256': hashlib.sha256(b'good').hexdigest()}
        write(supplemental+'hash-locked-compatibility-repair/bundles/fixture/fixture.whl', b'good')
        write(supplemental+'calibration-additional-wheels/rich-test/fixture.whl', b'good')
        write(supplemental+'calibration-additional-wheels/manifest.json',
              json.dumps({'profiles': [{'profile':'rich-test', 'wheels':[wheel]}]}).encode())
        return {'groups':[{'group':'fixture','wheels':[wheel]}]}

    def run_fixture(self, root, manifest):
        with patch.object(preflight, 'TASKS_SHA256', hashlib.sha256(b'fixture metadata only\n').hexdigest()), \
             patch.object(preflight, 'MODEL_CONFIG_SHA256', hashlib.sha256(b'{}').hexdigest()):
            return preflight.check_inputs(root, manifest, python_version=(3,12))

    def test_valid_mounts_and_corruption_are_distinguished(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); manifest=self.fixture(root)
            before={str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            result=self.run_fixture(root,manifest)
            self.assertEqual(result['status'],'passed')
            self.assertFalse(result['model_loaded'])
            self.assertEqual(before,{str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()})
            p=root/'notebooks/shubhidixit06/gemma-isolated-environment-calibration/hash-locked-compatibility-repair/bundles/fixture/fixture.whl'
            p.write_bytes(b'evil')  # Equal length; only a digest check catches it.
            result=self.run_fixture(root,manifest)
            self.assertEqual(result['status'],'blocked')
            self.assertEqual([c['check'] for c in result['checks'] if not c['passed']],['frozen_compatibility_wheels'])

    def test_missing_inputs_report_all_six_checks_without_running_code(self):
        with tempfile.TemporaryDirectory() as folder:
            result=preflight.check_inputs(folder,{'groups':[]},python_version=(3,11))
            self.assertEqual(len(result['checks']),6)
            self.assertTrue(all(not c['passed'] for c in result['checks']))
            self.assertEqual(result['gemma_inference_requests'],0)

    def test_manifest_paths_cannot_escape_attachment(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('../escape','/escape','a\\escape'):
                with self.assertRaises(ValueError):preflight.child(Path(folder),name)

    def test_generated_script_is_python_and_has_no_sdk_install(self):
        receipt=build()
        source=(Path(__file__).parents[1]/'notebooks/repair-input-preflight-2026-10-27.py').read_text()
        compile(source,'<generated-preflight>','exec')
        self.assertNotIn('subprocess',source)
        self.assertNotIn('exec(compile',source)
        self.assertEqual(receipt['accelerator'],'None')
        notebook=json.loads((Path(__file__).parents[1]/'notebooks/repair-input-preflight-2026-10-27.ipynb').read_text())
        self.assertEqual(''.join(notebook['cells'][0]['source']),source)
        self.assertEqual(notebook['metadata']['preflight_source_sha256'],receipt['source_sha256'])
        self.assertEqual(notebook['cells'][0]['outputs'],[])
        self.assertIsNone(notebook['cells'][0]['execution_count'])
