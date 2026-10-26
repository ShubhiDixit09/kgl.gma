"""Build a CPU-only fixture test of the pinned SDK's actual wrapper generator.

Only signature annotations are removed to isolate the pure generator from its
large runtime dependencies. This is not a full SDK compile or sandbox parity test.
"""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    helper=(ROOT/'agent_tools/retrieve_context.py').read_text()
    source='''"""Private CPU fixture smoke. No model, scorer, or competition task content."""
import ast
import hashlib
import json
import logging
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import zipfile
'''
    source+='HELPER = '+repr(helper)+'\n'
    source+='''
expected_sdk_sha='fa3267855239bf6951ddbd40671b5385c6f60962ee4fbd5b9ac04b51c53a9fc6'
wheels=sorted(Path('/kaggle/input').rglob('google_adk-1.36.1-py3-none-any.whl'))
if not wheels: raise FileNotFoundError('Pinned Google ADK wheel is not attached')
with zipfile.ZipFile(wheels[0]) as archive:
    sdk_source=archive.read('google/adk/tools/skill_toolset.py').decode('utf-8')
if hashlib.sha256(sdk_source.encode()).hexdigest()!=expected_sdk_sha:
    raise ValueError('Pinned SDK source changed')
tree=ast.parse(sdk_source)
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_SkillScriptCodeExecutor')
method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_build_wrapper_code')
body_before=ast.dump(ast.Module(body=method.body,type_ignores=[]))
for arg in [*method.args.posonlyargs,*method.args.args,*method.args.kwonlyargs]: arg.annotation=None
method.returns=None
method.decorator_list=[]
isolated=ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[]))
scope={'_MAX_SKILL_PAYLOAD_BYTES':50*1024**2,'logger':logging.getLogger('wrapper-smoke')}
exec(compile(isolated,'<pinned-sdk-wrapper-generator>','exec'),scope)
assert body_before==ast.dump(ast.Module(body=method.body,type_ignores=[]))
class Resources:
    def list_references(self): return []
    def list_assets(self): return []
    def list_scripts(self): return ['retrieve_context.py']
    def get_script(self,name):
        assert name=='retrieve_context.py'
        return SimpleNamespace(src=HELPER)
skill=SimpleNamespace(name='bounded-repo-context',resources=Resources())
with tempfile.TemporaryDirectory(prefix='gemma-sdk-wrapper-fixture-') as folder:
    root=Path(folder); repo=root/'target'; repo.mkdir()
    fixture=repo/'source.py'; fixture.write_text('def needle_symbol(): return 1\\n')
    before=hashlib.sha256(fixture.read_bytes()).hexdigest()
    subprocess.run(['git','init','-q',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'add','.'],check=True)
    cases=[]
    for declared_root in (str(repo),'.'):
        wrapper=scope['_build_wrapper_code'](None,skill,'scripts/retrieve_context.py',
                    ['--root',declared_root,'--query','needle_symbol','--top-k','6'],None,None)
        result=subprocess.run([sys.executable,'-c',wrapper],cwd=root,capture_output=True,text=True,timeout=30)
        found=[]
        if result.returncode==0:
            found=[r['path'] for r in json.loads(result.stdout)['results']]
        cases.append({'absolute_root':declared_root!='.','exit_code':result.returncode,
                      'fixture_found':found==['source.py']})
    assert cases[0]['fixture_found'] and cases[0]['exit_code']==0
    assert cases[1]['exit_code']!=0
    assert hashlib.sha256(fixture.read_bytes()).hexdigest()==before
    report={'status':'passed','scope':'Isolated official wrapper-generator fixture test, not full SDK compilation or production sandbox execution.',
            'sdk_source_sha256':expected_sdk_sha,'helper_sha256':hashlib.sha256(HELPER.encode()).hexdigest(),
            'generator_body_unchanged':True,'signature_annotations_removed_only':True,
            'repository_source_unchanged':True,'cases':cases,'model_runs':0}
    Path('/kaggle/working/retrieval-skill-wrapper-smoke.json').write_text(json.dumps(report,indent=2)+'\\n')
    print('RETRIEVAL_SKILL_WRAPPER_COMPLETE',json.dumps(report),flush=True)
'''
    compile(source,'<skill-wrapper-smoke>','exec')
    target=ROOT/'notebooks/retrieval-skill-wrapper-smoke-2026-10-26.py'
    target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'source_bytes':len(source.encode()),
             'kernel_type':'script','accelerator':'None','model_runs':0}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
