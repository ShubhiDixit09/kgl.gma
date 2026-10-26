"""Build a CPU-only real-SDK compile and fixture-execution check, with bounded dependencies."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build(*, target=None):
    actor=ROOT/'experiments/retrieval-skill-v1/actor'
    payloads={str(p.relative_to(actor)):p.read_text() for p in sorted(actor.rglob('*')) if p.is_file()}
    source='''"""Private CPU real-SDK configuration check; no model requests or issue evaluation."""
import asyncio
import contextlib
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import signal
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
def stage(name):
    report['stage']=name;save()
    print('RETRIEVAL_REAL_SDK_STAGE',name,flush=True)
def deadline(signum,frame): raise TimeoutError('CPU validation exceeded six-minute wall budget')
signal.signal(signal.SIGALRM,deadline)
signal.alarm(360)
os.environ['LITELLM_LOCAL_MODEL_COST_MAP']='True'
os.environ['LITELLM_TELEMETRY']='False'
os.environ['OTEL_SDK_DISABLED']='true'
os.environ['OTEL_PYTHON_DISABLED']='true'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['HF_HUB_OFFLINE']='1'
save()
try:
    stage('find_official_wheelhouse')
    wheels=sorted(Path('/kaggle/input').rglob('adk_submission-0.2.13-py3-none-any.whl'))
    if not wheels: raise FileNotFoundError('Official SDK wheel missing')
    wheelhouse=wheels[0].parent
    official_roots=[wheelhouse,Path('/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse')]
    plan=Path(tempfile.mkdtemp())/'plan.json'
    # The organizer bootstrap installs its curated wheelhouse with --no-deps.
    # Standard resolution asks for optional Cloud integrations that are absent
    # from that wheelhouse. Exercise this API surface with the actual curated
    # SDK/model-client wheels; do not fetch unrelated cloud packages online.
    chosen=[]
    for pattern in ('google_adk-1.36.1-*.whl','adk_submission-0.2.13-*.whl',
                    'google_genai-*.whl'):
        matches=sorted({p for wh in official_roots for p in wh.glob(pattern)})
        if not matches: raise ValueError('No curated wheel matches '+pattern)
        from packaging.utils import parse_wheel_filename
        # The competition's harness directory and its curated dependency dataset
        # are separate inputs. Prefer the highest available curated version,
        # deduplicating identical filenames across those two official roots.
        chosen.append(max(matches,key=lambda p:(parse_wheel_filename(p.name)[1],p.name,str(p))))
    report['curated_wheels']=[{'filename':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in chosen]
    command=[sys.executable,'-m','pip','install','--no-index','--no-deps',
             '--only-binary=:all:',*[str(p) for p in chosen]]
    stage('offline_dependency_resolution')
    preview=subprocess.run(command+['--dry-run','--report',str(plan)],capture_output=True,text=True,timeout=90)
    if preview.returncode:
        report['dependency_error_tail']=preview.stderr[-1500:]
        raise RuntimeError('Offline SDK dependency resolution failed')
    installs=json.loads(plan.read_text())['install']
    planned_bytes=0
    for item in installs:
        url=item['download_info']['url']; parsed=urlparse(url)
        if parsed.scheme!='file': raise ValueError('Non-local dependency source')
        artifact=Path(unquote(parsed.path)).resolve()
        if not any(artifact.is_relative_to(wh.resolve()) for wh in official_roots): raise ValueError('Dependency outside official inputs')
        planned_bytes+=artifact.stat().st_size
    report['dependency_plan']={'packages':len(installs),'wheel_bytes':planned_bytes,'offline_only':True}
    save()
    if planned_bytes>512*1024**2: raise RuntimeError('CPU dependency plan exceeds 512 MiB bound')
    stage('offline_dependency_install')
    installed=subprocess.run(command+['-q'],capture_output=True,text=True,timeout=180)
    if installed.returncode:
        report['dependency_error_tail']=installed.stderr[-1500:]
        raise RuntimeError('Offline SDK install failed')
    importlib.invalidate_caches()
    stage('import_pinned_sdk')
    from adk_submission import compile_submission, ModelRegistry, ToolRegistry
    from google.adk.tools import FunctionTool
    from google.adk.skills import load_skill_from_dir
    from google.adk.models.base_llm import BaseLlm
    from google.adk.code_executors.base_code_executor import BaseCodeExecutor
    from google.adk.code_executors.code_execution_utils import CodeExecutionResult
    from google.adk.tools.skill_toolset import _SkillScriptCodeExecutor
    class UnusedModel(BaseLlm):
        async def generate_content_async(self,llm_request,stream=False):
            raise RuntimeError('Compile-only model must never receive a request')
            yield  # Preserve the BaseLlm async-generator contract.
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
        models.register(config['model'],UnusedModel(model=config['model']))
        executor=FixtureExecutor()
        stage('compile_exact_actor')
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
        stage('execute_fixture_with_real_sdk')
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
    signal.alarm(0)
    save()
    print('RETRIEVAL_REAL_SDK_COMPLETE',json.dumps(report),flush=True)
'''
    compile(source,'<retrieval-sdk-compile>','exec')
    target=Path(target) if target else ROOT/'notebooks/retrieval-sdk-compile-2026-10-26.py'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(source)
    receipt={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'source_bytes':len(source.encode()),
             'kernel_type':'script','accelerator':'None','model_requests':0}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__=='__main__':print(json.dumps(build(),indent=2))
