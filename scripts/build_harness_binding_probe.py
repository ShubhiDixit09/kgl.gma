"""Inspect the attached official wheel APIs before exercising real sandbox paths.

No task records, reference patches, tests, credentials or model data are read.
The compressed source bundle is a private inspection artifact, never an actor.
"""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build(*, target=None):
    source='''"""Private CPU official-package API inspection; no task or model execution."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

data=Path('/kaggle/input')
report={'scope':'Official released harness API inspection only. No issue evaluation.',
        'status':'started','model_requests':0,'wheels':[],'modules':{}}
try:
    paths=sorted(p for p in data.rglob('*.whl') if p.name.startswith(('swegemma-','adk_eval_core-','adk_submission-')))
    if not paths:raise FileNotFoundError('Official harness wheels not attached')
    total=0
    for wheel in paths:
        report['wheels'].append({'file':wheel.name,'sha256':hashlib.sha256(wheel.read_bytes()).hexdigest()})
        with zipfile.ZipFile(wheel) as z:
            for info in z.infolist():
                name=info.filename
                if not name.endswith('.py') or info.file_size>180000:continue
                # Inspect only released implementation modules, never task data.
                if not name.startswith(('swegemma/','adk_eval_core/','adk_submission/')):continue
                raw=z.read(info)
                text=raw.decode('utf-8')
                if (any(key in text for key in ('class SwegemmaContext',
                    'class SubprocessManager','def run_agent_sandbox(',
                    'def verify_task(','class SandboxCodeExecutor','class ContainerCodeExecutor'))
                    or ('CodeExecutor' in text and 'def execute_code(' in text)
                    or name in ('swegemma/models.py','swegemma/sandbox/__init__.py')):
                    total+=len(raw)
                    if total>400000:raise RuntimeError('API source inspection bound exceeded')
                    report['modules'][name]=text
    if not report['modules']:raise RuntimeError('No binding implementations found')
    report['status']='completed'
except Exception as exc:
    report.update(status='failed',error_type=type(exc).__name__,error_message=str(exc)[:200])
raw=json.dumps(report,sort_keys=True).encode()
Path('/kaggle/working/private-harness-binding-api.json').write_bytes(raw)
packed=gzip.compress(raw,mtime=0)
print('HARNESS_BINDING_BUNDLE',base64.b64encode(packed).decode(),flush=True)
print('HARNESS_BINDING_COMPLETE',json.dumps({'status':report['status'],
    'modules':list(report['modules']),'bundle_sha256':hashlib.sha256(packed).hexdigest(),
    'bytes':len(packed),'model_requests':0}),flush=True)
'''
    compile(source,'<harness-binding-probe>','exec')
    target=Path(target) if target else ROOT/'notebooks/harness-binding-probe-2026-10-27.py'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'source_bytes':len(source.encode()),'accelerator':'None','model_requests':0}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
