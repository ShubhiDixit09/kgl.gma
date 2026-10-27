"""Build CPU qualification through the released runner/tools/executor/verifier.

A scripted model repairs an authored synthetic fixture. This checks integration,
not Gemma intelligence, development repair accuracy or Docker parity.
"""
import hashlib
import json
from pathlib import Path
import tempfile

from scripts.build_retrieval_sdk_compile import build as sdk_source

ROOT=Path(__file__).resolve().parents[1]


def build(*, target=None):
    actors={}
    for name,relative in [('retrieval','experiments/retrieval-skill-v1/actor'),
                          ('verified_edit','experiments/verified-edit-v1/actor')]:
        folder=ROOT/relative
        actors[name]={str(p.relative_to(folder)):p.read_text() for p in sorted(folder.rglob('*')) if p.is_file()}
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'sdk.py';sdk_source(target=p);original=p.read_text()
    start=original.index('output=Path(')
    cut=original.index('    from adk_submission import compile_submission')
    source=original[:original.index('PAYLOADS = ')]+ 'ACTORS = '+repr(actors)+'\n'+original[start:cut]
    source=source.replace("Path('/kaggle/working/retrieval-sdk-compile.json')","Path('/kaggle/working/skill-runtime-qualification.json')")
    source=source.replace("'model_requests':0", "'gemma_inference_requests':0")
    source=source.replace('Real pinned SDK compile with stub repository tools and an uncalled model; real ADK script executor with a subprocess fixture. Not production harness binding or issue accuracy.',
        'Released harness runner, real tools/executor and verifier on an authored synthetic fixture with a scripted model. Not Gemma repair accuracy or Docker parity.')
    source=source.replace("signal.alarm(360)","signal.alarm(600)")
    source=source.replace('Private CPU real-SDK configuration check; no model requests or issue evaluation.',
                          'Private CPU harness qualification with a scripted model; no Gemma inference or issue-accuracy measurement.')
    source=source.replace('CPU validation exceeded six-minute wall budget','CPU validation exceeded ten-minute wall budget')
    source=source.replace('RETRIEVAL_REAL_SDK_STAGE','HARNESS_RUNTIME_STAGE')
    source=source.replace("'google_genai-*.whl')", "'google_genai-2.11.0-*.whl','adk_eval_core-0.1.0-*.whl','swegemma-0.2.11-*.whl')")
    body=(ROOT/'scripts/skill_runtime_fixture.py').read_text()
    source+='\n'.join('    '+line if line else '' for line in body.splitlines())+'\n'
    source+='''except Exception as exc:
    report.update(status='failed',error_type=type(exc).__name__,error_message=str(exc)[:800])
finally:
    signal.alarm(0)
    save()
    print('HARNESS_RUNTIME_COMPLETE',json.dumps(report),flush=True)
'''
    compile(source,'<skill-runtime-qualification>','exec')
    target=Path(target) if target else ROOT/'notebooks/skill-runtime-qualification-2026-10-27.py'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'source_bytes':len(source.encode()),'accelerator':'None','gemma_inference_requests':0,
        'status':'built_not_run','actors_sha256':{a:{n:hashlib.sha256(s.encode()).hexdigest() for n,s in files.items()} for a,files in actors.items()}}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
