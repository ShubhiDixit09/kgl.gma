"""Package exact runtime-tested concise 512-token policy for a user-reviewed submission."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'experiments/thinking-budget-pair-v1/thinking_512'
TARGET=ROOT/'dist/concise-512-2026-10-26/submission.zip'


def build():
    payloads={name:(BASE/name).read_text() for name in ('agent.yaml','eval_config.yaml')}
    expected={'agent.yaml':'8570833ba645b7a4c3415e92ec263ef7668aae005b89a16d8012bced07f5c17d',
              'eval_config.yaml':'0ec2fff2b1375749006abeca9c0dbf886e34e519b4108d89d7bfe863d1465f00'}
    for name,source in payloads.items():
        assert hashlib.sha256(source.encode()).hexdigest()==expected[name]
    config=json.loads(payloads['agent.yaml']);caps=json.loads(payloads['eval_config.yaml'])['evaluation']
    assert config['model']=='gemma-4-31b-it-qat-w4a16-ct'
    assert config['generate_content_config']['thinking_config']['thinking_budget']==512
    assert config['tools']==['run_command','read_file','edit_file','get_status','submit_patch']
    assert caps=={'timeout_seconds':90,'max_tool_calls':40,'max_time_minutes':5,'max_turns':60}
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(TARGET,'w',compression=zipfile.ZIP_STORED) as archive:
        for name,source in payloads.items():
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_STORED;info.external_attr=0o100644<<16
            archive.writestr(info,source.encode())
    with zipfile.ZipFile(TARGET) as archive:
        assert archive.namelist()==['agent.yaml','eval_config.yaml'] and archive.testzip() is None
        for name in expected:assert hashlib.sha256(archive.read(name)).hexdigest()==expected[name]
    receipt={'status':'packaged_for_user_review_not_submitted','archive':str(TARGET.relative_to(ROOT)),
             'sha256':hashlib.sha256(TARGET.read_bytes()).hexdigest(),'bytes':TARGET.stat().st_size,
             'members':expected,'model':config['model'],'thinking_budget':512,
             'latest_private_comparison':{'baseline_resolved':4,'planned':8,'reference_passes':8,'empty_passes':0},
             'current_prior_public_score':0.15,'new_public_score':None,
             'scope':'Exploratory submission of the measured concise 512 policy; not a claim of improved leaderboard score.'}
    (TARGET.parent/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    source='''"""Create the exact runtime-tested concise 512-token competition archive. No model or task data is read."""
import hashlib
import json
from pathlib import Path
import zipfile
'''
    source+='PAYLOADS = '+repr(payloads)+'\nEXPECTED = '+repr(expected)+'\n'
    source+='EXPECTED_ZIP_SHA = '+repr(receipt['sha256'])+'\n'
    source+='''
target=Path('/kaggle/working/submission.zip')
for name,text in PAYLOADS.items():assert hashlib.sha256(text.encode()).hexdigest()==EXPECTED[name]
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_STORED) as archive:
    for name,text in PAYLOADS.items():
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type=zipfile.ZIP_STORED;info.external_attr=0o100644<<16
        archive.writestr(info,text.encode())
with zipfile.ZipFile(target) as archive:
    assert archive.namelist()==['agent.yaml','eval_config.yaml'] and archive.testzip() is None
    for name in EXPECTED:assert hashlib.sha256(archive.read(name)).hexdigest()==EXPECTED[name]
digest=hashlib.sha256(target.read_bytes()).hexdigest()
assert digest==EXPECTED_ZIP_SHA
print('SUBMISSION_PACKAGE_VERIFIED',json.dumps({'file':target.name,'sha256':digest,
      'bytes':target.stat().st_size,'members':EXPECTED,'model':'gemma-4-31b-it-qat-w4a16-ct','thinking_budget':512}),flush=True)
'''
    compile(source,'<submission-packager>','exec')
    script=ROOT/'notebooks/concise-512-submission-2026-10-26.py';script.write_text(source)
    (script.with_suffix('.source.json')).write_text(json.dumps({'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'source_bytes':len(source.encode()),'accelerator':'None','model_requests':0},indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
