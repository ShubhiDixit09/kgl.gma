"""Build a matched 12B/31B development comparison from the proven source pack."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(output):
    original = json.loads((ROOT / 'notebooks/frozen-guarded-tools-v3-2026-10-24.ipynb').read_text())
    old = [c for c in original['cells'] if c['cell_type'] == 'code']
    payloads = {size: {name: (ROOT / 'experiments/model-size-baselines-v1' / size / name).read_text()
                       for name in ('agent.yaml', 'eval_config.yaml')} for size in ('12b', '31b')}
    manifest = json.loads((ROOT / 'experiments/model-size-baselines-v1/manifest.json').read_text())
    loader = ''.join(old[0]['source']).replace('gemma-guarded-suite-v3-', 'gemma-model-comparison-v1-')
    setup = "import time, importlib.metadata, gc\nfrom adk_submission import validate_directory, VllmConfig, VllmServer, discover_adapters\nfrom adk_submission.discovery import discover_declared_models\nfrom swegemma.config import ALLOWED_ADAPTER_EXTENSIONS\nfrom swegemma.evaluate import Evaluator\nfrom scripts import kaggle_smoke as smoke\nfrom scripts.experiment_backup import snapshot_run\n"
    environment_source = (ROOT / 'scripts/local_source_environment.py').read_text()
    setup += '\n' + environment_source + '\nrestore_environment, environment_identity = install()\n'
    setup += "print('LOCAL_ENVIRONMENT', json.dumps(environment_identity), flush=True)\n"
    setup += "(RUN_ROOT / 'local-environment-source.py').write_text(" + repr(environment_source) + ")\n"
    setup += 'PAYLOADS = ' + repr(payloads) + '\nBASELINES = ' + repr(manifest) + '\n'
    setup += '''
smoke.WORK = RUN_ROOT / 'artifacts'
TASK_IDS = ['fastapi_14266','fastapi_11194','rich_3063','rich_3905','requests_7205','requests_6757']
assert hashlib.sha256((smoke.DATA / 'tasks.jsonl').read_bytes()).hexdigest() == 'e4b3fd60f69dbc2b9213e54eeb9636db78aefe92c1d06269d73d9f5f8f3c8ad6'
agents = {}
for size, files in PAYLOADS.items():
    folder = smoke.WORK / size
    folder.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (folder / name).write_text(content)
    digest = hashlib.sha256((folder / 'agent.yaml').read_bytes()).hexdigest()
    assert digest == BASELINES['arms'][size]['agent_sha256']
    validate_directory(folder)
    assert discover_declared_models(folder) == {BASELINES['arms'][size]['model']}
    agents[size] = folder
    print('OFFICIAL_AGENT_VALIDATED', size, digest, flush=True)
run_manifest = {'status':'prepared', 'protocol':BASELINES, 'tasks':TASK_IDS,
    'environment':environment_identity, 'arm_order':['12b','31b'], 'packages':{p:importlib.metadata.version(p) for p in
    ('swegemma','adk-submission','adk-eval-core','vllm','transformers')},
    'scope':'Model-only development comparison, fixed order and seed, inspected training tasks; not held-out accuracy. CPU reference failures remain in the denominator.'}
BACKUP = Path('/kaggle/working/gemma-model-comparison-v1-latest.zip')
def checkpoint(row=None):
    (RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest,indent=2))
    print('CHECKPOINT_BACKUP', json.dumps(snapshot_run(RUN_ROOT,BACKUP)), flush=True)
# Preserve verification diagnostics; do not alter evaluation behavior or labels.
real_evaluate_task = Evaluator.evaluate_task
async def recorded_evaluate_task(self, *args, **kwargs):
    result = await real_evaluate_task(self, *args, **kwargs)
    task = kwargs.get('task') or args[0]
    folder = RUN_ROOT / 'private-verification' / self.config.submission_dir.name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (task.instance_id+'.txt')).write_text(getattr(result,'test_output','') or '')
    return result
Evaluator.evaluate_task = recorded_evaluate_task

def start_model(size):
    import litellm, torch
    assert torch.cuda.device_count() == 4
    litellm.drop_params = True
    smoke.MODEL = BASELINES['arms'][size]['model']
    smoke.MODEL_PATH = Path('/kaggle/input/models/google/gemma-4/other') / smoke.MODEL / '2'
    config_path = smoke.MODEL_PATH / 'config.json'
    model_config = json.loads(config_path.read_text())
    expected = {'12b':'ba14713d084391532b285f7c252b954b7c6c0db97f427a9d8fb788edc2949168',
                '31b':'b100d85e571c25b688e82919d819253063a1defb0e6cee3b9b1c1fbad99bd0c2'}
    assert hashlib.sha256(config_path.read_bytes()).hexdigest() == expected[size]
    assert model_config['architectures'] == (["Gemma4UnifiedForConditionalGeneration"] if size=='12b' else ["Gemma4ForConditionalGeneration"])
    extra = ('--hf-overrides', '{"architectures":["Gemma4ForCausalLM"],"model_type":"gemma4"}') if size=='12b' else ()
    adapters = discover_adapters(str(agents[size]), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
    config = VllmConfig(model=str(smoke.MODEL_PATH),host='127.0.0.1',port=8000,
        tool_call_parser='gemma4',reasoning_parser='gemma4',max_model_len=32768,
        dtype='bfloat16',gpu_memory_utilization=0.90,tensor_parallel_size=4,
        enable_auto_tool_choice=True,enable_lora=False,max_loras=1,max_lora_rank=128,
        scheduler_reserve_full_isl=False,startup_timeout=1200,extra_args=extra)
    server = VllmServer(config,adapter_manifest=adapters)
    started = time.monotonic()
    try:
        server.start()
        models = server.create_model_registry(aliases=[smoke.MODEL],model_prefix='openai/',api_key='EMPTY')
    except BaseException:
        server.stop()
        raise
    return server, models, adapters, time.monotonic()-started
checkpoint()
'''
    run = '''
summaries = {}
try:
    for size in run_manifest['arm_order']:
        server = None
        try:
            run_manifest.update(status='starting_model',current_arm=size)
            checkpoint()
            server, models, adapters, startup_seconds = start_model(size)
            run_manifest.update(status='running',startup_seconds=startup_seconds)
            print('VLLM_READY', size, startup_seconds, flush=True)
            checkpoint()
            summaries[size] = await smoke.evaluate_suite(agents[size],models,adapters,TASK_IDS,on_task=checkpoint)
        finally:
            if server is not None: server.stop()
            gc.collect()
    comparison = {size:{'resolved':sum(r.get('resolved') is True for r in summary['results']),
                         'total':len(TASK_IDS), 'results':summary['results']} for size,summary in summaries.items()}
    (RUN_ROOT/'comparison.json').write_text(json.dumps(comparison,indent=2))
    run_manifest['status']='completed'
    print('MODEL_COMPARISON', json.dumps(comparison), flush=True)
except BaseException as exc:
    run_manifest.update(status='interrupted_or_failed',error_type=type(exc).__name__)
    raise
finally:
    checkpoint()
print('DOWNLOAD_FROM_KAGGLE_OUTPUT',BACKUP.name,flush=True)
'''
    codes = [loader, ''.join(old[1]['source']), setup, run]
    for code in codes:
        compile(code, '<model-comparison>', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    nb = {'nbformat':4,'nbformat_minor':5,'metadata':original['metadata'],'cells':[
        {'cell_type':'markdown','metadata':{},'source':['# Matched 12B / 31B model comparison\n\nSame verbose five-tool policy, generation, six development tasks and per-task budget. Explicit environment V3 aligns actor/scorer source imports. Fixed model order; no held-out or leaderboard claim. Preserve failed controls and private test output. Four L4 GPUs, pinned original Python 3.12, internet off. The inherited starter/bootstrap is attributed to Ryan Holbrook; the 12B serving override follows the official harness model mapping.']},
        *({'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':c.splitlines(True)} for c in codes)]}
    Path(output).write_text(json.dumps(nb,indent=2)+'\n')
    return {'code_cells_compiled':len(codes),'arms':list(payloads),'tasks':6,'status':'prepared_not_executed'}

if __name__ == '__main__':
    print(json.dumps(build(ROOT/'notebooks/model-comparison-v2-environment-v3-2026-10-24.ipynb'),indent=2))
