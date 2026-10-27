"""Freeze an eight-task retrieval-skill comparison after real-SDK validation.

No experiment is launched by this builder. Known actor exposures and the frozen
localization diagnostic panel are excluded by metadata before reading outcomes.
"""
import ast
import hashlib
import json
from pathlib import Path

from scripts.build_confirmation_notebook import replace_literal, text
from scripts.build_evidence_led_notebook import assignment, one

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'notebooks/evidence-led-policy-pair-v1-2026-10-25.ipynb'
TARGET=ROOT/'notebooks/retrieval-skill-pair-v1-2026-10-26.ipynb'
BASE=ROOT/'experiments/thinking-budget-pair-v1/thinking_512'
CANDIDATE=ROOT/'experiments/retrieval-skill-v1/actor'
PREFIX='gemma-retrieval-skill-v1'
SEED='gemma-retrieval-skill-v1-20261026'
EVIDENCE_IDS=('rich_3470','fastapi_5624','rich_3934','fastapi_14986',
              'rich_3942','fastapi_14463','rich_3006','fastapi_14349')


def build(*, target=TARGET, protocol_path=None, sdk_receipt=None, runtime_receipt=None):
    target=Path(target)
    protocol_path=Path(protocol_path) if protocol_path else ROOT/'experiments/retrieval-skill-v1/build-protocol.json'
    sdk_receipt=sdk_receipt if sdk_receipt is not None else json.loads(
        (ROOT/'results/retrieval-harness-runtime-completed.json').read_text())
    # The full released runner compiles the actor before executing tools. Its
    # scripted model makes requests, but consumes no Gemma inference. Preserve
    # that distinction rather than relabelling scripted calls as zero requests.
    runner_compile=(sdk_receipt.get('official_compiler_via_runner') is True and
                    sdk_receipt.get('gemma_inference_requests')==0 and
                    sdk_receipt.get('scripted_model_turns',0)>0)
    if sdk_receipt.get('status')!='passed' or not (runner_compile or sdk_receipt.get('model_requests')==0):
        raise ValueError('Real pinned SDK compile and fixture execution must pass first')
    notebook=json.loads(SOURCE.read_text())
    codes=[text(c) for c in notebook['cells'] if c['cell_type']=='code']
    if len(codes)!=4:raise ValueError('Pinned code-cell layout changed')
    exposed=sorted(set(assignment(codes[2],'EXPOSED')) | set(EVIDENCE_IDS))
    if len(exposed)!=61:raise ValueError('Expected 61 known actor exposures')
    payloads={}
    for arm,folder in [('baseline',BASE),('candidate',CANDIDATE)]:
        files=['agent.yaml','eval_config.yaml'] if arm=='baseline' else [
            'agent.yaml','eval_config.yaml','skills/bounded-repo-context/SKILL.md',
            'skills/bounded-repo-context/scripts/retrieve_context.py']
        payloads[arm]={name:(folder/name).read_text() for name in files}
    baseline,candidate=[json.loads(payloads[a]['agent.yaml']) for a in ('baseline','candidate')]
    if {k:v for k,v in candidate.items() if k not in ('instruction','skills')} != {
        k:v for k,v in baseline.items() if k!='instruction'}:
        raise ValueError('Unintended agent setting difference')
    if not candidate['instruction'].startswith(baseline['instruction']):raise ValueError('Base policy changed')
    if payloads['baseline']['eval_config.yaml']!=payloads['candidate']['eval_config.yaml']:
        raise ValueError('Evaluation caps differ')
    expected={p:hashlib.sha256(s.encode()).hexdigest() for p,s in payloads['candidate'].items()}
    if sdk_receipt.get('actor_sha256')!=expected:
        raise ValueError('SDK check does not cover the exact candidate files')
    # Stub compilation alone cannot establish real workspace paths, budget
    # gates or patch capture. Require independent full-runner proof as well.
    if runtime_receipt is None:
        runtime_path=ROOT/'results/retrieval-harness-runtime-completed.json'
        runtime_receipt=json.loads(runtime_path.read_text()) if runtime_path.exists() else {}
    checks=('official_tool_registry','official_sandbox_executor','skill_script_success',
            'nonempty_patch','grader_passed')
    if (runtime_receipt.get('status')!='passed' or
        runtime_receipt.get('actor_sha256')!=expected or
        runtime_receipt.get('sandbox_backend') not in ('subprocess','docker') or
        any(runtime_receipt.get(k) is not True for k in checks)):
        raise ValueError('Exact actor needs official tool/executor, skill, patch capture and grader runtime qualification first')
    protocol={'status':'staged_not_run','changed_factor':'Optional retrieval skill and a short usage appendix.',
              'model':baseline['model'],'wire_mapping_verified':True,'planned_tasks':8,
              'selection_seed':SEED,'known_actor_exposures_excluded':61,
              'localization_panel_excluded':'Metadata-derived: up to eight per repository, seed gemma-snapshot-localization-v1-20261026.',
              'arms':{a:{'agent_sha256':hashlib.sha256(v['agent.yaml'].encode()).hexdigest(),
                         'eval_sha256':hashlib.sha256(v['eval_config.yaml'].encode()).hexdigest(),
                         'files_sha256':{p:hashlib.sha256(s.encode()).hexdigest() for p,s in v.items()}}
                      for a,v in payloads.items()},
              'sdk_validation':sdk_receipt,'harness_runtime_validation':runtime_receipt,
              'calibration':'Reference and empty controls first. Keep errors and failed controls in the primary denominator.',
              'scope':'Eight new metadata-selected public FastAPI/Rich tasks, same pinned subprocess environment; not production sandbox parity or hidden-score estimate.',
              'promotion':'Screen only. No automatic promotion or competition submission; require separate confirmation of any gain.'}
    codes[0]=one(codes[0],'gemma-evidence-led-v1-',PREFIX+'-')
    c=codes[2]
    selection='''    # Exclude the CPU localization panel using IDs/repository metadata only.
    diagnostic_groups = {}
    for line in raw.decode().splitlines():
        item = json.loads(line)
        diagnostic_groups.setdefault(item['repo'], []).append(item['instance_id'])
    diagnostic_ids = set()
    for group_ids in diagnostic_groups.values():
        ranked = sorted(group_ids, key=lambda identifier: hashlib.sha256(
            ('gemma-snapshot-localization-v1-20261026|' + identifier).encode()).hexdigest())
        diagnostic_ids.update(ranked[:8])
    exposure_ids = set(exposure_ids) | diagnostic_ids
'''
    anchor="    panel = freeze(metadata, exposure_ids, count=8, seed='gemma-evidence-led-v1-20261025')"
    c=one(c,anchor,selection+f"    panel = freeze(metadata, exposure_ids, count=8, seed={SEED!r})")
    c=one(c,'    for name,content in files.items():(folder/name).write_text(content)',
          '    for name,content in files.items():\n        destination=folder/name\n        destination.parent.mkdir(parents=True,exist_ok=True)\n        destination.write_text(content)')
    c=one(c,'gemma-evidence-led-v1-latest.zip',PREFIX+'-latest.zip')
    for name,value in [('PAYLOADS',payloads),('PROTOCOL',protocol),('EXPOSED',exposed)]:
        c=replace_literal(c,name,value)
    codes[2]=c
    for i,code in enumerate(codes):compile(code,f'retrieval-pair-{i}','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    notebook['cells']=[{'cell_type':'markdown','metadata':{},'source':[
        '# Private retrieval skill pair (staged, unrun)\n\n'
        'Eight metadata-selected tasks; exclude 61 known actor exposures and the CPU localization panel. '
        'Only optional retrieval access and its short usage appendix differ. '
        'Same model, generation settings, full task envelope and control policy. No leaderboard inference.']},
        *[{'cell_type':'code','metadata':{},'source':code.splitlines(keepends=True),
           'execution_count':None,'outputs':[]} for code in codes]]
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(notebook,indent=2)+'\n')
    protocol['notebook_sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
    protocol_path.parent.mkdir(parents=True,exist_ok=True);protocol_path.write_text(json.dumps(protocol,indent=2)+'\n')
    return protocol


if __name__=='__main__':print(json.dumps(build(),indent=2))
