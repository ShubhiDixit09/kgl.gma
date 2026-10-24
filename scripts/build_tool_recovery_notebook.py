"""Build the fixed-environment concise/recovery experiment on one 31B server."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Comparison scaffold changed: {old[:70]}')
    return text.replace(old,new,1)


def build(output):
    parent_path = ROOT / 'notebooks/model-comparison-v2-environment-v3-2026-10-24.ipynb'
    parent = json.loads(parent_path.read_text())
    codes = [''.join(c['source']) for c in parent['cells'] if c['cell_type']=='code']
    suite = ROOT / 'experiments/tool-recovery-pair-v1'
    protocol = json.loads((suite / 'manifest.json').read_text())
    protocol.update(arm_order=['concise','concise_recovery'],
                    parent_notebook_sha256=hashlib.sha256(parent_path.read_bytes()).hexdigest())
    payloads = {label:{name:(suite/label/name).read_text() for name in ('agent.yaml','eval_config.yaml')}
                for label in protocol['arm_order']}
    for label, files in payloads.items():
        assert hashlib.sha256(files['agent.yaml'].encode()).hexdigest() == protocol['arms'][label]['agent_sha256']
        protocol['arms'][label]['model'] = json.loads(files['agent.yaml'])['model']
    prefix = codes[2].split('PAYLOADS = ',1)[0]
    suffix = '\nsmoke.WORK =' + codes[2].split('\nsmoke.WORK =',1)[1]
    setup = prefix + 'PAYLOADS = ' + repr(payloads) + '\nBASELINES = ' + repr(protocol) + '\n' + suffix
    setup = replace_once(setup, "'arm_order':['12b','31b']", "'arm_order':['concise','concise_recovery']")
    setup = replace_once(setup, "Model-only development comparison, fixed order and seed, inspected training tasks; not held-out accuracy. CPU reference failures remain in the denominator.",
        "Prompt-only recovery comparison, same 31B server, fixed order and seed on inspected development tasks; no held-out claim. Two reference-failing tasks remain in the denominator.")
    setup = replace_once(setup, "gemma-model-comparison-v1-latest.zip", "gemma-tool-recovery-v1-latest.zip")
    setup = replace_once(setup, "expected[size]", "expected['31b']")
    setup = replace_once(setup, '(["Gemma4UnifiedForConditionalGeneration"] if size==\'12b\' else ["Gemma4ForConditionalGeneration"])', '["Gemma4ForConditionalGeneration"]')
    setup = replace_once(setup, "extra = ('--hf-overrides', '{\"architectures\":[\"Gemma4ForCausalLM\"],\"model_type\":\"gemma4\"}') if size=='12b' else ()", 'extra = ()')
    loader = replace_once(codes[0], "('gemma-tool-interface-v1-' +", "('gemma-tool-recovery-v1-' +")
    run = '''
summaries = {}
server = None
try:
    run_manifest.update(status='starting_model',current_arm=None)
    checkpoint()
    server, models, adapters, startup_seconds = start_model('concise')
    print('VLLM_READY', '31b', startup_seconds, flush=True)
    run_manifest['startup_seconds'] = startup_seconds
    for arm in run_manifest['arm_order']:
        run_manifest.update(status='running',current_arm=arm)
        checkpoint()
        summaries[arm] = await smoke.evaluate_suite(agents[arm],models,adapters,TASK_IDS,on_task=checkpoint)
    comparison = {arm:{'resolved':sum(r.get('resolved') is True for r in summary['results']),
                       'total':len(TASK_IDS),'results':summary['results']} for arm,summary in summaries.items()}
    (RUN_ROOT/'comparison.json').write_text(json.dumps(comparison,indent=2))
    run_manifest['status']='completed'
    print('TOOL_RECOVERY_COMPARISON',json.dumps(comparison),flush=True)
except BaseException as exc:
    run_manifest.update(status='interrupted_or_failed',error_type=type(exc).__name__)
    raise
finally:
    if server is not None: server.stop()
    gc.collect()
    checkpoint()
print('DOWNLOAD_FROM_KAGGLE_OUTPUT',BACKUP.name,flush=True)
'''
    cells = [loader,codes[1],setup,run]
    for i,code in enumerate(cells):
        compile(code,f'tool-recovery-cell-{i}','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    notebook={'nbformat':4,'nbformat_minor':5,'metadata':parent['metadata'],'cells':[
        {'cell_type':'markdown','metadata':{},'source':['# Bounded tool-call recovery: matched 31B experiment\n\nOne 31B server, same five tools, generation and per-task limits. Only the added edit-call recovery instructions change. Fixed arm order; six inspected development tasks, two reference-failing tasks retained. This tests a hypothesis, not an established gain. Environment V3 is runner-only; no harness/parser changes enter a submission. Four L4 GPUs, original Python 3.12 environment, internet off. The inherited bootstrap is attributed to Ryan Holbrook.']},
        *({'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':c.splitlines(True)} for c in cells)]}
    Path(output).write_text(json.dumps(notebook,indent=2)+'\n')
    validation_parent = json.loads((ROOT/'notebooks/submission-candidates-2026-10-24.ipynb').read_text())
    validation_codes = [''.join(c['source']) for c in validation_parent['cells'] if c['cell_type']=='code'][:2]
    validation = 'PAYLOADS = ' + repr(payloads) + '\nPROTOCOL = ' + repr(protocol) + '\n'
    validation += '''
import hashlib, importlib.metadata, json
from pathlib import Path
from adk_submission import validate_directory
from adk_submission.discovery import discover_declared_models
OUTPUT=Path('/kaggle/working/tool-recovery-validation')
OUTPUT.mkdir(exist_ok=False)
records={}
for arm, files in PAYLOADS.items():
    folder=OUTPUT/arm
    folder.mkdir()
    for name,content in files.items():
        (folder/name).write_text(content)
    digest=hashlib.sha256((folder/'agent.yaml').read_bytes()).hexdigest()
    assert digest == PROTOCOL['arms'][arm]['agent_sha256']
    assert hashlib.sha256((folder/'eval_config.yaml').read_bytes()).hexdigest() == PROTOCOL['arms'][arm]['eval_sha256']
    validate_directory(folder)
    assert discover_declared_models(folder)=={'gemma-4-31b-it-qat-w4a16-ct'}
    records[arm]={'agent_sha256':digest,'official_validation':True,'declared_model':'gemma-4-31b-it-qat-w4a16-ct'}
    print('RECOVERY_POLICY_VALIDATED',arm,json.dumps(records[arm]),flush=True)
report={'status':'schema_and_declared_model_validated_only','arms':records,
        'packages':{p:importlib.metadata.version(p) for p in ('swegemma','adk-submission','adk-eval-core')},
        'scope':'No weights loaded, inference, repair result, or submission.'}
(OUTPUT/'validation.json').write_text(json.dumps(report,indent=2))
'''
    validation_codes += [validation,"print(json.dumps(report,indent=2),flush=True)\n"]
    for i,code in enumerate(validation_codes):
        compile(code,f'validation-cell-{i}','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    validation_nb={'nbformat':4,'nbformat_minor':5,'metadata':parent['metadata'],'cells':[
        {'cell_type':'markdown','metadata':{},'source':['# CPU validation of bounded edit-call recovery policies\n\nOfficial schema and single-model declaration checks only. No model inference, task scoring or competition submission.']},
        *({'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':c.splitlines(True)} for c in validation_codes)]}
    (ROOT/'notebooks/tool-recovery-validation-2026-10-24.ipynb').write_text(json.dumps(validation_nb,indent=2)+'\n')
    return {'status':'prepared_not_executed','code_cells_compiled':len(cells),'protocol':protocol}


if __name__ == '__main__':
    print(json.dumps(build(ROOT/'notebooks/tool-recovery-pair-v1-2026-10-24.ipynb'),indent=2))
