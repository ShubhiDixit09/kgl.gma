"""Build a CPU-only real-SDK compile and fixture-execution check, with bounded dependencies."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    actor=ROOT/'experiments/retrieval-skill-v1/actor'
    payloads={str(p.relative_to(actor)):p.read_text() for p in sorted(actor.rglob('*')) if p.is_file()}
    source='''"""Private CPU real-SDK configuration check; no model requests or issue evaluation."""
import asyncio
import contextlib
import hashlib
import importlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlparse
'''
    source+='PAYLOADS = '+repr(payloads)+'\n'
    source+='''
output=Path('/kaggle/working/retrieval-sdk-compile.json')
report={'scope':'Real pinned SDK compile with stub repository tools and an uncalled model; real ADK script executor with a subprocess fixture. Not production harness binding or issue accuracy.',
        'status':'started','model_requests':0}
def save(): output.write_text(json.dumps(report,indent=2)+'\\n')
save()
try:
    wheels=sorted(Path('/kaggle/input').rglob('adk_submission-0.2.13-py3-none-any.whl'))
    if not wheels: raise FileNotFoundError('Official SDK wheel missing')
    wheelhouse=wheels[0].parent
    plan=Path(tempfile.mkdtemp())/'plan.json'
    command=[sys.executable,'-m','pip','install','--no-index','--only-binary=:all:',
             '--find-links',str(wheelhouse),'google-adk==1.36.1','adk-submission==0.2.13']
    preview=subprocess.run(command+['--dry-run','--report',str(plan)],capture_output=True,text=True,timeout=120)
    if preview.returncode:
        report['dependency_error_tail']=preview.stderr[-1500:]
        raise RuntimeError('Offline SDK dependency resolution failed')
    installs=json.loads(plan.read_text())['install']
    planned_bytes=0
    for item in installs:
        url=item['download_info']['url']; parsed=urlparse(url)
        if parsed.scheme!='file': raise ValueError('Non-local dependency source')
        artifact=Path(unquote(parsed.path)).resolve()
        if not artifact.is_relative_to(wheelhouse.resolve()): raise ValueError('Dependency outside official wheelhouse')
        planned_bytes+=artifact.stat().st_size
    report['dependency_plan']={'packages':len(installs),'wheel_bytes':planned_bytes,'offline_only':True}
    save()
    if planned_bytes>512*1024**2: raise RuntimeError('CPU dependency plan exceeds 512 MiB bound')
    installed=subprocess.run(command+['-q'],capture_output=True,text=True,timeout=240)
    if installed.returncode:
        report['dependency_error_tail']=installed.stderr[-1500:]
        raise RuntimeError('Offline SDK install failed')
    importlib.invalidate_caches()
    from adk_submission import compile_submission, ModelRegistry, ToolRegistry
    from google.adk.tools import FunctionTool
    from google.adk.skills import load_skill_from_dir
    from google.adk.models.lite_llm import LiteLlm
    from google.adk.code_executors.base_code_executor import BaseCodeExecutor
    from google.adk.code_executors.code_execution_utils import CodeExecutionResult
    from google.adk.tools.skill_toolset import _SkillScriptCodeExecutor
    class FixtureExecutor(BaseCodeExecutor):
        def execute_code(self, invocation_context, code_execution_input):
            done=subprocess.run([sys.executable,'-c',code_execution_input.code],
                                capture_output=True,text=True,timeout=30)
            return CodeExecutionResult(stdout=done.stdout,stderr=done.stderr)
    with tempfile.TemporaryDirectory(prefix='gemma-sdk-compile-') as folder:
        root=Path(folder); staged=root/'actor'; staged.mkdir()
        for relative,text in PAYLOADS.items():
            target=staged/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
        config=json.loads(PAYLOADS['agent.yaml'])
        tools=ToolRegistry()
        for name in config['tools']:
            def stub(command: str = '') -> dict:
                raise RuntimeError('Compile-only stub must not be called')
            stub.__name__=name
            tools.register(name,FunctionTool(stub))
        models=ModelRegistry()
        models.register(config['model'],LiteLlm(model='openai/'+config['model'],
                        api_base='http://127.0.0.1:1',api_key='EMPTY'))
        executor=FixtureExecutor()
        compiled=compile_submission(submission_dir=staged,tool_registry=tools,
                                   model_registry=models,code_executor=executor)
        report['compiled_agent_class']=type(compiled).__name__
        report['compiled_agent_name']=compiled.name
        skill=load_skill_from_dir(staged/'skills/bounded-repo-context')
        repo=root/'fixture';repo.mkdir()
        fixture=repo/'source.py';fixture.write_text('def needle_symbol(): return 1\\n')
        original=fixture.read_bytes()
        subprocess.run(['git','init','-q',str(repo)],check=True)
        subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        result=asyncio.run(_SkillScriptCodeExecutor(executor,30).execute_script_async(
            None,skill,'scripts/retrieve_context.py',
            ['--root',str(repo),'--query','needle_symbol','--top-k','6']))
        report['execution_status']=result.get('status')
        if result.get('status')!='success':
            report['execution_error_type']=result.get('error_code','executor_error')
            raise RuntimeError('Real SDK script execution failed')
        found=json.loads(result['stdout'])['results']
        assert [r['path'] for r in found]==['source.py']
        assert fixture.read_bytes()==original
        report.update(status='passed',fixture_found=True,repository_source_unchanged=True,
                      compiled_skill_present=True,actor_file_count=len(PAYLOADS))
except Exception as exc:
    report.update(status='failed',error_type=type(exc).__name__,error_message=str(exc)[:250])
finally:
    save()
    print('RETRIEVAL_REAL_SDK_COMPLETE',json.dumps(report),flush=True)
'''
    compile(source,'<retrieval-sdk-compile>','exec')
    target=ROOT/'notebooks/retrieval-sdk-compile-2026-10-26.py'
    target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'source_bytes':len(source.encode()),
             'kernel_type':'script','accelerator':'None','model_requests':0}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
