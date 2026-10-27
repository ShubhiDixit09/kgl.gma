import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_evidence_led_notebook import assignment
from scripts.build_retrieval_pair_notebook import CANDIDATE, SOURCE, build
from scripts.build_verified_kaggle_script import convert


class RetrievalPairNotebookTest(unittest.TestCase):
    def receipt(self):
        return {'status':'passed','model_requests':0,'actor_sha256':{
            str(p.relative_to(CANDIDATE)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in CANDIDATE.rglob('*') if p.is_file()}}

    def test_build_isolated_exact_candidate_and_frozen_exclusions(self):
        before=SOURCE.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'pair.ipynb'
            # Synthetic receipt tests the gate/builder only; it is never saved
            # in the actual experiment directory or reported as runtime proof.
            runtime={'status':'passed','actor_sha256':self.receipt()['actor_sha256'],
                     'sandbox_backend':'subprocess', **{k:True for k in (
                         'official_tool_registry','official_sandbox_executor',
                         'skill_script_success','nonempty_patch','grader_passed')}}
            protocol=build(target=target,protocol_path=Path(folder)/'protocol.json',
                           sdk_receipt=self.receipt(),runtime_receipt=runtime)
            nb=json.loads(target.read_text());source=''.join(nb['cells'][3]['source'])
            payloads=assignment(source,'PAYLOADS')
            self.assertEqual(len(payloads['baseline']),2)
            self.assertEqual(len(payloads['candidate']),4)
            self.assertEqual(len(assignment(source,'EXPOSED')),61)
            self.assertIn('diagnostic_ids.update(ranked[:8])',source)
            self.assertIn('destination.parent.mkdir(parents=True,exist_ok=True)',source)
            self.assertEqual(protocol['status'],'staged_not_run')
            compile(convert(nb),'<retrieval-pair>','exec')
        self.assertEqual(SOURCE.read_bytes(),before)

    def test_requires_successful_validation_of_exact_actor(self):
        for receipt in [{'status':'failed','model_requests':0},
                        {'status':'passed','model_requests':0,'actor_sha256':{}}]:
            with self.assertRaises(ValueError):build(sdk_receipt=receipt)

    def test_sdk_fixture_alone_does_not_unlock_gpu_experiment(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'pair.ipynb'
            with self.assertRaisesRegex(ValueError,'runtime qualification'):
                build(target=target,protocol_path=Path(folder)/'protocol.json',
                      sdk_receipt=self.receipt(),runtime_receipt={})
            self.assertFalse(target.exists())

    def test_full_runner_compilation_preserves_scripted_request_count(self):
        receipt=self.receipt()
        receipt.pop('model_requests')
        receipt.update(official_compiler_via_runner=True,gemma_inference_requests=0,
                       scripted_model_turns=7,sandbox_backend='subprocess')
        receipt.update({k:True for k in ('official_tool_registry','official_sandbox_executor',
                                       'skill_script_success','nonempty_patch','grader_passed')})
        with tempfile.TemporaryDirectory() as folder:
            protocol=build(target=Path(folder)/'pair.ipynb',
                           protocol_path=Path(folder)/'protocol.json',
                           sdk_receipt=receipt,runtime_receipt=receipt)
            self.assertEqual(protocol['sdk_validation']['scripted_model_turns'],7)
            self.assertNotIn('model_requests',protocol['sdk_validation'])
