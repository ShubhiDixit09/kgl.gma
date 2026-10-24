import json
from pathlib import Path
import tempfile
import unittest

from scripts.audit_policy_experiment import audit, notebook_bindings, sha
from scripts.experiment_backup import snapshot_run

ROOT=Path(__file__).resolve().parents[1]
NOTEBOOKS=('model-comparison-v2-environment-v3-2026-10-24.ipynb',
           'tool-recovery-pair-v1-2026-10-24.ipynb')


class PolicyExperimentAuditTests(unittest.TestCase):
    def fixture(self, folder, notebook, mutation=None):
        b=notebook_bindings(notebook)
        root=folder/'run';root.mkdir()
        def write(name,data):
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data if isinstance(data,bytes) else json.dumps(data).encode())
        for name, content in b['source'].items(): write('project/'+name,content)
        write('embedded-sources.json',{'pack_sha256':b['pack_sha256'],'files':{n:sha(c) for n,c in b['source'].items()}})
        write('local-environment-source.py',b['environment_source']+(b'\n# forged' if mutation=='environment' else b''))
        write('run-manifest.json',{'status':'completed' if mutation=='complete' else 'running',
            'protocol':b['BASELINES'],'tasks':b['TASK_IDS'],'arm_order':list(b['PAYLOADS']),
            'environment':{'environment':b['ENVIRONMENT_ID'],'prefix_sha256':sha(b['PREFIX'].encode())}})
        for arm, files in b['PAYLOADS'].items():
            for name, content in files.items():
                write(f'artifacts/{arm}/{name}',content.encode()+(b' ' if mutation=='policy' else b''))
            task=b['TASK_IDS'][0]
            write(f'artifacts/results/{arm}/patches/{task}.patch',b'changed' if mutation=='patch' else b'')
            row={'event':'task_finished','task_id':task,'resolved':False,'execution_status':'completed',
                 'patch_chars':0,'patch_sha256':sha(b''),'test_output':'PRIVATE_TEST_TEXT_NOT_FOR_EXPORT'}
            journal=[{'event':'run_started','task_ids':b['TASK_IDS'],'agent_config_sha256':sha(files['agent.yaml'].encode())},row]
            if mutation=='duplicate': journal.append(row)
            write(f'artifacts/suite-{arm}.jsonl',''.join(json.dumps(r)+'\n' for r in journal).encode())
        destination=folder/'snapshot.zip';snapshot_run(root,destination)
        return destination

    def test_both_protocols_keep_missing_tasks_unknown_and_do_not_export_test_text(self):
        for name in NOTEBOOKS:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                nb=ROOT/'notebooks'/name
                result=audit(self.fixture(Path(d),nb),nb)
                self.assertFalse(result['complete_task_accounting'])
                self.assertNotIn('PRIVATE_TEST_TEXT',json.dumps(result))
                for arm in result['arms'].values():
                    self.assertEqual(arm['planned'],6)
                    self.assertEqual(arm['unknown_or_missing'],5)
                    self.assertEqual(arm['resolution_upper_bound'],5/6)

    def test_self_consistent_archive_cannot_change_pinned_inputs_or_journal(self):
        cases={'environment':'environment source','policy':'policy bytes','patch':'journal disagree',
               'duplicate':'task order','complete':'missing task outcomes'}
        for mutation, message in cases.items():
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as d:
                nb=ROOT/'notebooks'/NOTEBOOKS[1]
                with self.assertRaisesRegex(ValueError,message):
                    audit(self.fixture(Path(d),nb,mutation),nb)


if __name__=='__main__': unittest.main()
