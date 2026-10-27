"""Body embedded under the generated qualification script's dependency setup.

Only the generated script executes this body. No reference repair data is read.
"""
import io
import inspect
import re
import tarfile
import time

from adk_submission import ModelRegistry
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import PrivateAttr
from swegemma.config import EvalConfig
from swegemma.harness.agent_runner import run_agent_sandbox
from swegemma.harness.verification import verify_task
from swegemma.models import Task
from swegemma.sandbox import SubprocessManager

FIXTURE_STATE={}

def objects(value):
    if isinstance(value,str):
        try:value=json.loads(value)
        except ValueError:return
    if isinstance(value,dict):
        yield value
        for item in value.values():yield from objects(item)
    elif isinstance(value,list):
        for item in value:yield from objects(item)


class FixtureModel(BaseLlm):
    arm: str
    _turn: int=PrivateAttr(default=0)
    _root: str=PrivateAttr(default='')
    _source_hash: str=PrivateAttr(default='')
    _skill_ok: bool=PrivateAttr(default=False)
    _edit_ok: bool=PrivateAttr(default=False)

    async def generate_content_async(self,llm_request,stream=False):
        # The compiler may copy model instances. Qualification state belongs to
        # this authored fixture run, not a particular registry object identity.
        state=FIXTURE_STATE[self.arm]
        replies=[]
        for content in llm_request.contents:
            for part in content.parts or []:
                response=getattr(part,'function_response',None)
                if response is None:continue
                state['last_fixture_reply']={'tool':response.name,'response':response.response}
                payloads=list(objects(response.response))
                if response.name=='run_command' and not state['root']:
                    match=re.search(r'FIXTURE_ROOT=(/[^\\\r\n"\']+)',json.dumps(response.response))
                    if match:state['root']=match.group(1)
                if response.name=='run_skill_script':
                    for item in payloads:
                        if any(row.get('path')=='repair_fixture.py' for row in item.get('results',[]) if isinstance(row,dict)):
                            state['skill_ok']=True
                        if isinstance(item.get('sha256'),str):
                            state['source_hash']=item['sha256'];state['skill_ok']=True
                        if item.get('applied') is True:state['edit_ok']=True
                replies.append(response.name)
        self._root=state['root'];self._skill_ok=state['skill_ok']
        self._source_hash=state['source_hash'];self._edit_ok=state['edit_ok']
        turn=state['turn'];state['turn']+=1
        skill='bounded-repo-context' if self.arm=='retrieval' else 'verified-source-edit'
        if turn==0:name,args='run_command',{'command':'python3 -c "import os; print(\'FIXTURE_ROOT=\'+os.getcwd())"'}
        elif turn==1:
            if not self._root:raise AssertionError('Official run_command did not return the observed root')
            name,args='load_skill',{'skill_name':skill}
        elif turn==2:
            args={'skill_name':skill,'file_path':'scripts/retrieve_context.py' if self.arm=='retrieval' else 'scripts/verified_line_edit.py',
                  'args':['--root',self._root]}
            args['args']+=['--query','double','--top-k','6'] if self.arm=='retrieval' else [
                '--path','repair_fixture.py','--view','--start-line','1','--end-line','2']
            name='run_skill_script'
        elif turn==3:
            if not self._skill_ok:raise AssertionError('Packaged skill did not produce its expected source result')
            if self.arm=='retrieval':name,args='edit_file',{'filepath':'repair_fixture.py','old_string':'    return value','new_string':'    return 2 * value'}
            else:
                if not re.fullmatch('[a-f0-9]{64}',self._source_hash):raise AssertionError('Skill view did not yield a source hash')
                name,args='run_skill_script',{'skill_name':skill,'file_path':'scripts/verified_line_edit.py',
                    'args':['--root',self._root,'--path','repair_fixture.py','--expected-sha256',self._source_hash,
                            '--start-line','2','--end-line','2','--new-text','    return 2 * value\n']}
        elif turn==4:
            if self.arm=='verified_edit' and not self._edit_ok:raise AssertionError('Verified edit was not applied')
            name,args='run_command',{'command':'python3 -c "from repair_fixture import double; assert double(3)==6; assert double(0)==0"'}
        elif turn==5:name,args='submit_patch',{}
        else:
            yield LlmResponse(content=types.Content(role='model',parts=[types.Part(text='Fixture patch complete; inline checks passed.')]))
            return
        if turn>8:raise AssertionError('Scripted qualification exceeded turn bound')
        yield LlmResponse(content=types.Content(role='model',parts=[types.Part(function_call=types.FunctionCall(name=name,args=args))]))


async def qualify():
    for key in ('error_type','error_message','authored_fixture_last_reply','private_fixture_error_tail','actors'):
        report.pop(key,None)
    stage('construct_authored_fixture')
    parameters=inspect.signature(Task).parameters
    report['task_constructor_fields']=list(parameters)
    report['task_required_fields']=[name for name,p in parameters.items() if p.default is inspect.Parameter.empty]
    task_values=dict(instance_id='fixture_skill_runtime',repo='fixture/skill_runtime',base_commit='0'*40,
        problem_statement='The double function must return twice its argument, including zero.',
        hints_text='',patch='',test_patch='',version='fixture',created_at='2026-10-27',
        test_files=['tests/test_core.py'],FAIL_TO_PASS=['tests/test_core.py::test_double'],PASS_TO_PASS=['tests/test_core.py::test_zero'])
    # Released Task is a dataclass, not a Pydantic schema. Preserve its actual
    # constructor contract, requiring the test-bearing task fields explicitly.
    task=Task(**{k:v for k,v in task_values.items() if k in parameters})
    if not (getattr(task,'test_files',None) or getattr(task,'FAIL_TO_PASS',None)):
        raise AssertionError('Task constructor did not retain fixture test specifications')
    with tempfile.TemporaryDirectory(prefix='gemma-runtime-') as temp:
        root=Path(temp);snapshot=root/'fixture.tgz'
        files={'repair_fixture.py':'def double(value):\n    return value\n',
            'setup.py':'from setuptools import setup\nsetup(name="gemma-runtime-fixture",version="0.0.0",py_modules=["repair_fixture"])\n',
            'tests/test_core.py':'from repair_fixture import double\ndef test_double(): assert double(3)==6\ndef test_zero(): assert double(0)==0\n'}
        fixture=root/'fixture_source';fixture.mkdir()
        for name,text in files.items():
            p=fixture/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
        # Released snapshots already contain a Git checkout. The harness's
        # baseline step commits/tags it; it does not initialize a repository.
        for args in (['init','-q'],['config','user.name','Runtime Fixture'],
                     ['config','user.email','fixture@example.invalid'],['add','.'],
                     ['commit','-qm','Authored fixture baseline']):
            subprocess.run(['git','-C',str(fixture),*args],check=True,capture_output=True)
        task_values['base_commit']=subprocess.check_output(['git','-C',str(fixture),'rev-parse','HEAD'],text=True).strip()
        task=Task(**{k:v for k,v in task_values.items() if k in parameters})
        with tarfile.open(snapshot,'w:gz') as tar:tar.add(fixture,arcname='.')
        report['fixture_snapshot_has_git']=True
        manager=SubprocessManager(timeout_seconds=30)
        report['sandbox_backend']='subprocess'
        rows={}
        for arm,payload in ACTORS.items():
            stage('qualify_'+arm)
            actor=root/arm;actor.mkdir()
            for name,text in payload.items():
                p=actor/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            alias=json.loads(payload['agent.yaml'])['model']
            state={'turn':0,'root':'','source_hash':'','skill_ok':False,'edit_ok':False}
            FIXTURE_STATE[arm]=state
            model=FixtureModel(model=alias,arm=arm);models=ModelRegistry();models.register(alias,model)
            config=EvalConfig(tasks_path=root/'unused.jsonl',snapshots_dir=root,results_dir=root/'results'/arm,
                submission_dir=actor,models=models,sandbox='subprocess',wheels_dir=None,
                timeout_seconds=30,verification_timeout_seconds=60,max_time_minutes=2,max_tool_calls=20,max_turns=12,
                display_mode='quiet',verbose=False)
            if not rows:
                empty=await verify_task(manager,config,task,snapshot,agent_patch='',start_time=time.perf_counter())
                report['empty_control']={'resolved':empty.resolved,'exit_code':empty.test_exit_code,'error':empty.error}
                if empty.resolved or empty.test_exit_code!=1:
                    report['private_fixture_error_tail']=getattr(empty,'test_output','')[-1600:]
                    raise AssertionError('Synthetic empty control did not fail by a test assertion')
            patch,error,trace=await run_agent_sandbox(manager,config,task,snapshot)
            row={'actor_sha256':{n:hashlib.sha256(s.encode()).hexdigest() for n,s in payload.items()},
                'scripted_model_turns':state['turn'],'skill_script_success':state['skill_ok'],
                'observed_absolute_root':bool(state['root']),'verified_edit_applied':state['edit_ok'] if arm=='verified_edit' else None,
                'official_tool_registry':True,'official_sandbox_executor':True,
                'nonempty_patch':bool(patch.strip()),'patch_sha256':hashlib.sha256(patch.encode()).hexdigest(),
                'agent_error':error,'sandbox_backend':'subprocess','status':'started'}
            rows[arm]=row;report['actors']=rows;save()
            if error or not patch.strip() or not state['skill_ok']:
                report['authored_fixture_last_reply']=state.get('last_fixture_reply')
                raise AssertionError('Real harness did not complete skill and capture an authored fixture patch')
            result=await verify_task(manager,config,task,snapshot,agent_patch=patch,trace=trace,start_time=time.perf_counter())
            row.update(grader_passed=result.resolved,grader_exit_code=result.test_exit_code,
                       status='passed' if result.resolved else 'failed')
            if not result.resolved:
                report['private_fixture_error_tail']=getattr(result,'test_output','')[-1600:]
                raise AssertionError('Independent official fixture grader did not pass')
        report.update(status='passed',actors=rows,fixture_only=True,docker_parity=False)


asyncio.run(qualify())
