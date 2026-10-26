"""Build private CPU trace audit joined to corrected, unchanged-patch outcomes."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build(*, target=None):
    old=json.loads((ROOT/'notebooks/trace-efficiency-audit-2026-10-25.ipynb').read_text())
    code='\n'.join(''.join(c['source']) for c in old['cells'] if c['cell_type']=='code')
    expected=next(ast.literal_eval(n.value) for n in ast.parse(code).body
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED' for t in n.targets))
    corrected=json.loads((ROOT/'results/corrected-policy-comparison-v4-2026-10-25.json').read_text())
    for arm,records in expected.items():
        successes=set(corrected['shared_successes'])|set(corrected[arm+'_only'])
        for row in records:
            row['resolved']=row['task_id'] in successes
        assert sum(r['resolved'] for r in records)==corrected['arms'][arm]['resolved']==10
    helper=(ROOT/'scripts/audit_failure_funnel.py').read_text()
    helper=helper.replace('from scripts.audit_confirmation_trajectories import EDIT, TEST',
        "EDIT = re.compile(r'\\b(?:sed\\s+-i|perl\\s+-[pi]|apply_patch)\\b|write_text\\(|write_bytes\\(')\n"
        "TEST = re.compile(r'\\b(?:pytest|unittest|tox|nox)\\b')")
    source='"""Private CPU audit. No model execution, task text or patches exported."""\n'+helper
    source+='\nEXPECTED = '+repr(expected)+'\n'
    source+='''
report=audit('/kaggle/input/notebooks/shubhidixit06/gemma-research-pinned-official-smoke',EXPECTED)
report['outcome_environment']='subprocess_dependency_repair_v4'
report['outcome_scope']='Unchanged original V3 actor patches rescored under corrected V4 environment; no new repairs generated.'
Path('/kaggle/working/failure-funnel.json').write_text(json.dumps(report,indent=2)+'\\n')
for row in report['rows']:print('FAILURE_FUNNEL_ROW',json.dumps(row),flush=True)
print('FAILURE_FUNNEL_COMPLETE',json.dumps(report['by_arm']),flush=True)
'''
    compile(source,'<failure-funnel>','exec')
    target=Path(target) if target else ROOT/'notebooks/failure-funnel-2026-10-27.py'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'source_bytes':len(source.encode()),'planned_actors':48,'model_requests':0,
        'accelerator':'None','status':'built_not_run','corrected_resolved':{'verbose':10,'concise':10}}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
