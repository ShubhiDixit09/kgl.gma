"""Official-stack smoke experiment in a Kaggle L4 notebook.

Attach metric/gemma-4-developer-agent-wheelhouse, the competition data, and
google/gemma-4/other/gemma-4-12b-it-qat-w4a16-ct/2. Execute this script's functions
in one persistent kernel. This is an operational smoke, not a held-out score.
Reference: https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent
"""
import importlib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

DATA = Path('/kaggle/input/competitions/gemma-4-developer-agent')
WHEELS = Path('/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse')
MODEL = 'gemma-4-12b-it-qat-w4a16-ct'
MODEL_PATH = Path('/kaggle/input/models/google/gemma-4/other') / MODEL / '2'
WORK = Path('/kaggle/working/gemma_research_smoke')


def bootstrap():
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError(
            'The attached official wheelhouse contains cp312 binaries. '
            'Use the host starter\'s Python 3.12 environment; do not rename ABI tags.'
        )
    for key, value in {
        'TRANSFORMERS_NO_TF': '1', 'TRANSFORMERS_NO_FLAX': '1',
        'TRANSFORMERS_OFFLINE': '1', 'VLLM_NO_USAGE_STATS': '1',
        'VLLM_WORKER_MULTIPROC_METHOD': 'spawn',
        'VLLM_ENGINE_READY_TIMEOUT_S': '1200',
        'VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS': '1',
        'LITELLM_LOCAL_MODEL_COST_MAP': 'True', 'LITELLM_TELEMETRY': 'False',
        'OTEL_SDK_DISABLED': 'true',
    }.items():
        os.environ[key] = value
    assert DATA.is_dir() and WHEELS.is_dir() and MODEL_PATH.is_dir()
    links = Path('/tmp/gemma-research-wheelhouse')
    links.mkdir(exist_ok=True)
    for wheel in sorted(WHEELS.glob('*.whl')):
        if 'cutlass' in wheel.name.lower():
            continue
        name = wheel.name.replace('cu128', '+cu128') if 'cu128' in wheel.name and '+' not in wheel.name else wheel.name
        target = links / name
        if not target.exists():
            target.symlink_to(wheel)
    wheels = sorted(str(wheel) for wheel in links.glob('*.whl'))
    assert wheels
    result = subprocess.run(
        [sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps',
         '--force-reinstall', *wheels], stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True,
    )
    print(result.stdout[-5000:])
    result.check_returncode()
    importlib.invalidate_caches()


def prepare_agent(variant='baseline'):
    from adk_submission import validate_directory
    from adk_submission.discovery import discover_declared_models
    from scripts.build_pilot import EVIDENCE, measured_config
    if variant not in ('baseline', 'qualified_evidence'):
        raise ValueError('Unknown screening variant')
    config = measured_config(MODEL)
    if variant == 'qualified_evidence':
        config['instruction'] += EVIDENCE
    agent = WORK / variant
    agent.mkdir(parents=True, exist_ok=False)
    (agent / 'agent.yaml').write_bytes(json.dumps(config, indent=2).encode('utf-8'))
    (agent / 'eval_config.yaml').write_text(json.dumps({'evaluation': {
        'timeout_seconds': 90, 'max_tool_calls': 40,
        'max_time_minutes': 5, 'max_turns': 60,
    }}, indent=2), encoding='utf-8')
    validate_directory(agent)
    assert discover_declared_models(agent) == {MODEL}
    return agent


def serve(agent):
    import litellm
    import torch
    from adk_submission import VllmConfig, VllmServer, discover_adapters
    from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS
    assert torch.cuda.device_count() == 4
    litellm.drop_params = True
    adapters = discover_adapters(str(agent), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
    config = VllmConfig(
        model=str(MODEL_PATH), host='127.0.0.1', port=8000,
        tool_call_parser='gemma4', reasoning_parser='gemma4',
        max_model_len=32768, dtype='bfloat16', gpu_memory_utilization=0.90,
        tensor_parallel_size=4, enable_auto_tool_choice=True,
        enable_lora=False, max_loras=1, max_lora_rank=128,
        scheduler_reserve_full_isl=False, startup_timeout=1200,
        extra_args=('--hf-overrides', '{"architectures":["Gemma4ForCausalLM"],"model_type":"gemma4"}'),
    )
    server = VllmServer(config, adapter_manifest=adapters)
    started = time.monotonic()
    server.start()
    startup_seconds = time.monotonic() - started
    models = server.create_model_registry(aliases=[MODEL], model_prefix='openai/', api_key='EMPTY')
    return server, models, adapters, startup_seconds


async def evaluate(agent, models, adapters, task_id):
    from google.adk.agents.context_cache_config import ContextCacheConfig
    from google.adk.apps._configs import EventsCompactionConfig
    from swegemma.config import EvalConfig, build_submission_limits
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks
    tasks = load_tasks(DATA / 'tasks.jsonl')
    task = next(task for task in tasks if task.instance_id == task_id)
    limits, generation = build_submission_limits()
    config = EvalConfig(
        tasks_path=DATA / 'tasks.jsonl', snapshots_dir=DATA / 'snapshots',
        results_dir=WORK / 'results' / Path(agent).name,
        submission_dir=agent, models=models,
        sandbox='subprocess', timeout_seconds=90, verification_timeout_seconds=300,
        max_time_minutes=5, max_tool_calls=40, max_turns=60,
        limits=limits, generation_constraints=generation, adapter_manifest=adapters,
        context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
        events_compaction_config=EventsCompactionConfig(
            compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5),
        graph_dir=str(DATA / 'graphs'), embeddings_dir=str(DATA / 'embeddings'),
        wheels_dir=DATA / 'wheels', verbose=False,
    )
    result = await Evaluator(config).evaluate_task(task=task, task_index=1, total_tasks=1)
    patch = result.agent_patch or ''
    # Preserve the exact generated patch independently of optional harness writers.
    patch_dir = WORK / 'results' / Path(agent).name / 'patches'
    patch_dir.mkdir(parents=True, exist_ok=True)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', task_id):
        raise ValueError('Unsafe task ID')
    with (patch_dir / f'{task_id}.patch').open('x', encoding='utf-8', newline='') as stream:
        stream.write(patch)
    return {
        'task_id': task_id, 'model': MODEL, 'resolved': result.resolved,
        'test_exit_code': result.test_exit_code, 'patch_chars': len(patch),
        'patch_sha256': hashlib.sha256(patch.encode('utf-8')).hexdigest(),
        'changed_paths': re.findall(r'^diff --git a/(\S+) b/', patch, re.MULTILINE),
        'tool_calls': result.tool_calls, 'duration_seconds': result.duration_seconds,
        'scope': 'operational_smoke_not_held_out_or_security_isolation_test',
    }


async def evaluate_suite(agent, models, adapters, task_ids, *, on_task=None):
    """Run a precommitted ordered task list and persist every outcome.

    The caller must load task IDs from a versioned frozen-suite file. This helper
    deliberately has no early-stop-on-failure path.
    """
    task_ids = list(task_ids)
    if not task_ids or len(task_ids) != len(set(task_ids)):
        raise ValueError('task_ids must be a non-empty unique ordered sequence')
    agent_bytes = (Path(agent) / 'agent.yaml').read_bytes()
    WORK.mkdir(parents=True, exist_ok=True)
    output = WORK / f'suite-{Path(agent).name}.json'
    journal = WORK / f'suite-{Path(agent).name}.jsonl'
    if output.exists() or journal.exists():
        raise FileExistsError('Use a new run directory; existing results must not be overwritten')
    rows = []
    # Exclusive creation also prevents two concurrent runs sharing this journal.
    with journal.open('x', encoding='utf-8') as stream:
        header = {'event': 'run_started', 'task_ids': task_ids,
                  'agent_config_sha256': hashlib.sha256(agent_bytes).hexdigest()}
        stream.write(json.dumps(header) + '\n')
        stream.flush()
        os.fsync(stream.fileno())
        for task_id in task_ids:
            started = time.monotonic()
            try:
                row = await evaluate(agent, models, adapters, task_id)
                row['execution_status'] = 'completed'
            except Exception as exc:
                # Keep infrastructure errors distinct from scored wrong repairs.
                row = {'task_id': task_id, 'resolved': None,
                       'execution_status': 'evaluation_error',
                       'error_type': type(exc).__name__,
                       'duration_seconds': time.monotonic() - started}
            rows.append(row)
            stream.write(json.dumps({'event': 'task_finished', **row}) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
            print('TASK_RESULT', json.dumps(row), flush=True)
            if on_task is not None:
                on_task(row)
    payload = {
        'model': MODEL,
        'agent_config_sha256': hashlib.sha256(agent_bytes).hexdigest(),
        'task_ids': task_ids,
        'results': rows,
        'scope': 'precommitted_public_training_screen_not_held_out_score',
    }
    with output.open('x', encoding='utf-8') as stream:
        json.dump(payload, stream, indent=2)
        stream.write('\n')
    return payload
