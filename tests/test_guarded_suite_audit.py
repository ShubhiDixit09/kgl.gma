import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.audit_guarded_suite import ARMS, EXPECTED_PACK, ROOT, audit, paired_summary
from scripts.experiment_backup import snapshot_run


class GuardedSuiteAuditTests(unittest.TestCase):
    def test_missing_outcomes_keep_planned_denominator(self):
        rows = {ARMS[0]: [{'task_id':'one','resolved':False}],
                ARMS[1]: [{'task_id':'one','resolved':True}]}
        report = paired_summary(['one','two'], rows)
        self.assertEqual(report['guarded_minus_baseline_resolution_bounds'], [0,1])
        self.assertEqual(report['fully_observed_pair_count'], 1)
        self.assertEqual(report['diagnostic_exact_paired_two_sided_p'], 1)

    def test_six_discordant_pairs_exact_test(self):
        tasks = [str(i) for i in range(6)]
        rows = {ARMS[0]:[{'task_id':t,'resolved':False} for t in tasks],
                ARMS[1]:[{'task_id':t,'resolved':True} for t in tasks]}
        self.assertEqual(paired_summary(tasks, rows)['diagnostic_exact_paired_two_sided_p'], 0.03125)

    def make_archive(self, directory, *, bad_policy=False, duplicate=False, changed_source=False):
        root = directory / 'run'
        root.mkdir()
        protocol = json.loads((ROOT/'experiments/frozen-guarded-tools-suite-v3.json').read_bytes())
        run_protocol = {'name':protocol['name'], 'task_ids':protocol['task_ids'],
                        'arm_order':list(ARMS), 'per_task_limits':protocol['per_task_limits'],
                        'arms':protocol['candidate_arms']}
        (root/'run-manifest.json').write_text(json.dumps({'status':'running','protocol':run_protocol}))
        nb=json.loads((ROOT/'notebooks/frozen-guarded-tools-v3-2026-10-24.ipynb').read_bytes())
        tree=ast.parse(''.join(nb['cells'][1]['source']))
        call=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='packed' for t in n.targets))
        embedded=json.loads(gzip.decompress(base64.b64decode(''.join(ast.literal_eval(call.args[0].args[0])))))
        hashes={}
        for name,value in embedded.items():
            content=base64.b64decode(value)
            p=root/'project'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
            hashes[name]=hashlib.sha256(content).hexdigest()
        (root/'embedded-sources.json').write_text(json.dumps({'pack_sha256':EXPECTED_PACK,'files':hashes}))
        if changed_source:
            (root/'project/scripts/kaggle_smoke.py').write_text('# changed but snapshot is internally valid\n')
        for arm in ARMS:
            folder=root/'artifacts'/arm;folder.mkdir(parents=True)
            config=(ROOT/('experiments/measured-smoke-2026-10-21/checkpoint_recovery_with_hygiene_gate.json' if arm==ARMS[0] else 'data/pilots/tool-interface-v1/tools_only/agent.yaml')).read_bytes()
            (folder/'agent.yaml').write_bytes(config + (b' ' if bad_policy else b''))
            (folder/'eval_config.yaml').write_bytes((ROOT/'data/pilots/tool-interface-v1/tools_only/eval_config.yaml').read_bytes())
            header={'event':'run_started','task_ids':protocol['task_ids'], 'agent_config_sha256':protocol['candidate_arms'][arm]['agent_sha256']}
            task=protocol['task_ids'][0]
            patch_dir=root/'artifacts/results'/arm/'patches';patch_dir.mkdir(parents=True)
            (patch_dir/f'{task}.patch').write_bytes(b'')
            row={'event':'task_finished','task_id':task,'resolved':False,'execution_status':'completed','patch_chars':0,'patch_sha256':hashlib.sha256(b'').hexdigest()}
            journal=[header,row]+([row] if duplicate else [])
            (root/f'artifacts/suite-{arm}.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in journal))
        destination=directory/'result.zip'
        snapshot_run(root,destination)
        return destination

    def test_partial_archive_is_verified_and_stays_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            report=audit(self.make_archive(Path(d)))
        self.assertFalse(report['complete_task_accounting'])
        self.assertEqual(report['comparison']['counts'][ARMS[0]]['unknown_or_missing'],5)

    def test_self_consistent_snapshot_cannot_change_pinned_policy_or_sources(self):
        for mutation, error in (({'bad_policy':True},'Agent identity'),({'changed_source':True},'Extracted embedded source')):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as d:
                with self.assertRaisesRegex(ValueError,error):
                    audit(self.make_archive(Path(d),**mutation))

    def test_duplicate_task_rows_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'Journal order'):
                audit(self.make_archive(Path(d),duplicate=True))


if __name__=='__main__':
    unittest.main()
