"""Body embedded under the generated qualification script's dependency setup.

Only the generated script executes this body. No reference repair data is read.
"""
import io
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
        replies=[]
        for content in llm_request.contents:
            for part in content.parts or []:
                response=getattr(part,'function_response',None)
                if response is None:continue
                payloads=list(objects(response.response))
                if response.name=='run_command' and not self._root:
                    for item in payloads:
                        for key in ('stdout','output','result'):
                            raw=item.get(key)
                            if isinstance(raw,str):
                                candidate=raw.strip()
                                if candidate.startswith('/') and candidate.endswith('/workspace') and '\n' not in candidate:
                                    self._root=candidate
                if response.name=='run_skill_script':
                    for item in payloads:
                        if any(row.get('path')=='repair_fixture.py' for row in item.get('results',[]) if isinstance(row,dict)):
                            self._skill_ok=True
                        if isinstance(item.get('sha256'),str):
                            self._source_hash=item['sha256'];self._skill_ok=True
                        if item.get('applied') is True:self._edit_ok=True
                replies.append(response.name)
        turn=self._turn;self._turn+=1
        skill='bounded-repo-context' if self.arm=='retrieval' else 'verified-source-edit'
        if turn==0:name,args='run_command',{'command':'git rev-parse --show-toplevel'}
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
    stage('construct_authored_fixture')
    report['task_required_fields']=[name for name,field in Task.model_fields.items() if field.is_required()]
    task=Task(instance_id='fixture_skill_runtime',repo='fixture/skill_runtime',base_commit='0'*40,
        problem_statement='The double function must return twice its argument, including zero.',
        hints_text='',patch='',test_patch='',version='fixture',created_at='2026-10-27',
        test_files=['tests/test_core.py'],FAIL_TO_PASS=['tests/test_core.py::test_double'],PASS_TO_PASS=['tests/test_core.py::test_zero'])
    with tempfile.TemporaryDirectory(prefix='gemma-runtime-') as temp:
        root=Path(temp);snapshot=root/'fixture.tgz'
        files={'repair_fixture.py':'def double(value):\n    return value\n',
            'setup.py':'from setuptools import setup\nsetup(name="gemma-runtime-fixture",version="0.0.0",py_modules=["repair_fixture"])\n',
            'tests/test_core.py':'from repair_fixture import double\ndef test_double(): assert double(3)==6\ndef test_zero(): assert double(0)==0\n'}
        with tarfile.open(snapshot,'w:gz') as tar:
            for name,text in files.items():
                raw=text.encode();info=tarfile.TarInfo(name);info.size=len(raw);tar.addfile(info,io.BytesIO(raw))
        manager=SubprocessManager(timeout_seconds=30)
        report['sandbox_backend']='subprocess'
        rows={}
        for arm,payload in ACTORS.items():
            stage('qualify_'+arm)
            actor=root/arm;actor.mkdir()
            for name,text in payload.items():
                p=actor/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            alias=json.loads(payload['agent.yaml'])['model']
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
                'scripted_model_turns':model._turn,'skill_script_success':model._skill_ok,
                'observed_absolute_root':bool(model._root),'verified_edit_applied':model._edit_ok if arm=='verified_edit' else None,
                'official_tool_registry':True,'official_sandbox_executor':True,
                'nonempty_patch':bool(patch.strip()),'patch_sha256':hashlib.sha256(patch.encode()).hexdigest(),
                'agent_error':error,'sandbox_backend':'subprocess','status':'started'}
            rows[arm]=row;report['actors']=rows;save()
            if error or not patch.strip() or not model._skill_ok:
                raise AssertionError('Real harness did not complete skill and capture an authored fixture patch')
            result=await verify_task(manager,config,task,snapshot,agent_patch=patch,trace=trace,start_time=time.perf_counter())
            row.update(grader_passed=result.resolved,grader_exit_code=result.test_exit_code,
                       status='passed' if result.resolved else 'failed')
            if not result.resolved:
                report['private_fixture_error_tail']=getattr(result,'test_output','')[-1600:]
                raise AssertionError('Independent official fixture grader did not pass')
        report.update(status='passed',actors=rows,fixture_only=True,docker_parity=False)


asyncio.run(qualify())
