"""Fresh-panel, counterbalanced one-factor actor comparison in Kaggle.

This orchestration stays outside both submission directories. Reference labels
are used only by the scorer controls, never by the actor or its configuration.
"""
import gc
import hashlib
import json
from pathlib import Path
import time


def select_probe_panel(data, exposure_ids):
    raw = (Path(data) / 'tasks.jsonl').read_bytes()
    metadata = []
    for line in raw.decode().splitlines():
        row = json.loads(line)
        if row['repo'] in ('fastapi/fastapi', 'Textualize/rich'):
            metadata.append({'instance_id': row['instance_id'], 'repo': row['repo']})
    panel = freeze(metadata, exposure_ids, count=4, seed='gemma-thinking-budget-v1-20261025')
    panel.update(tasks_manifest_sha256=hashlib.sha256(raw).hexdigest(),
                 exposure_registry_complete=False,
                 scope='Four public development tasks in two familiar repositories, excluding known prior exposures. No pretraining-clean, repository-transfer or hidden-score claim.')
    return panel


async def run_probe(data, output, agents, protocol, exposure_ids):
    if protocol.get('wire_mapping_verified') is not True:
        raise RuntimeError('Verify a real HTTP thinking-budget contrast before running this GPU experiment')
    from adk_eval_core.tracing import SessionTrace
    from swegemma.config import EvalConfig
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    data, output = Path(data), Path(output)
    panel = select_probe_panel(data, exposure_ids)
    tasks = {t.instance_id: t for t in load_tasks(data / 'tasks.jsonl')}
    ids = panel['selected_task_ids']
    (output / 'fresh-panel.json').write_text(json.dumps(panel, indent=2) + '\n')
    (output / 'actor-protocol.json').write_text(json.dumps(protocol, indent=2) + '\n')
    print('FRESH_THINKING_PANEL', json.dumps(panel), flush=True)
    profiles = {task_id: dependency_profile(task_id, data) for task_id in ids}

    class FixedPatchEvaluator(Evaluator):
        mode = 'empty'

        async def _run_agent_sandbox(self, task, snapshot_path, task_index, total_tasks, **kwargs):
            return (task.patch if self.mode == 'reference' else ''), None, SessionTrace()

    controls = []
    for mode in ('empty', 'reference'):
        for index, task_id in enumerate(ids, 1):
            token = ACTIVE_TASK.set(profiles[task_id])
            try:
                config = EvalConfig(tasks_path=data / 'tasks.jsonl', snapshots_dir=data / 'snapshots',
                    results_dir=output / 'controls' / mode / task_id, submission_dir=output,
                    models=None, sandbox='subprocess', wheels_dir=data / 'wheels',
                    graph_dir=str(data / 'graphs'), embeddings_dir=str(data / 'embeddings'),
                    timeout_seconds=90, verification_timeout_seconds=300,
                    max_time_minutes=5, max_tool_calls=40, max_turns=60, verbose=False)
                evaluator = FixedPatchEvaluator(config); evaluator.mode = mode
                result = await evaluator.evaluate_task(task=tasks[task_id], task_index=index, total_tasks=len(ids))
                row = {'task_id': task_id, 'control': mode, 'resolved': result.resolved,
                       'test_exit_code': result.test_exit_code, 'execution_status': 'completed'}
                private = output / 'private-control-diagnostics'; private.mkdir(exist_ok=True)
                (private / (mode + '_' + task_id + '.txt')).write_text(getattr(result, 'test_output', '') or '')
            except Exception as exc:
                row = {'task_id': task_id, 'control': mode, 'resolved': None,
                       'execution_status': 'evaluation_error', 'error_type': type(exc).__name__}
            finally:
                ACTIVE_TASK.reset(token)
            controls.append(row)
            (output / 'controls.json').write_text(json.dumps(controls, indent=2) + '\n')
            print('THINKING_PROBE_CONTROL', json.dumps(row), flush=True)
    calibrated = {task_id for task_id in ids
                  if any(r['task_id'] == task_id and r['control'] == 'reference' and r['resolved'] is True for r in controls)
                  and any(r['task_id'] == task_id and r['control'] == 'empty' and r['resolved'] is False for r in controls)}
    if not calibrated or any(r['control'] == 'empty' and r['resolved'] is True for r in controls):
        raise RuntimeError('No usable calibration or a passing negative control; do not spend GPU time on actors')
    print('THINKING_PROBE_CALIBRATED', len(calibrated), len(ids), flush=True)

    results, server = [], None
    try:
        server, models, adapters, startup_seconds = start_model('thinking_2048')
        print('THINKING_PROBE_MODEL_READY', startup_seconds, flush=True)
        for index, task_id in enumerate(ids):
            # Exactly balanced pair order, with deterministic panel-order rotation.
            order = ('thinking_2048', 'thinking_512') if index % 2 == 0 else ('thinking_512', 'thinking_2048')
            for arm in order:
                token = ACTIVE_TASK.set(profiles[task_id])
                started = time.monotonic()
                try:
                    row = await smoke.evaluate(agents[arm], models, adapters, task_id)
                    row.update(arm=arm, execution_status='completed', calibrated=task_id in calibrated)
                except Exception as exc:
                    row = {'arm': arm, 'task_id': task_id, 'resolved': None,
                           'execution_status': 'evaluation_error', 'error_type': type(exc).__name__,
                           'duration_seconds': time.monotonic() - started,
                           'calibrated': task_id in calibrated}
                finally:
                    ACTIVE_TASK.reset(token)
                results.append(row)
                with (output / 'actor-journal.jsonl').open('a') as journal:
                    journal.write(json.dumps(row) + '\n')
                print('THINKING_PROBE_ACTOR_RESULT', json.dumps(row), flush=True)
                print('THINKING_PROBE_CHECKPOINT', json.dumps(snapshot_run(output, BACKUP)), flush=True)
    finally:
        if server is not None:
            server.stop()
        gc.collect()
    comparison = {arm: {'resolved': sum(r['arm'] == arm and r.get('resolved') is True for r in results),
                        'recorded': sum(r['arm'] == arm for r in results), 'planned': len(ids),
                        'calibrated_resolved': sum(r['arm'] == arm and r['calibrated'] and r.get('resolved') is True for r in results)}
                  for arm in ('thinking_2048', 'thinking_512')}
    report = {'panel': panel, 'protocol': protocol, 'controls': controls,
              'results': results, 'comparison': comparison,
              'scope': 'Exploratory one-factor development comparison, four public tasks, one seed; not a leaderboard score or reliable generalization estimate.'}
    (output / 'comparison.json').write_text(json.dumps(report, indent=2) + '\n')
    print('THINKING_PROBE_COMPLETE', json.dumps(comparison), flush=True)
    print('THINKING_PROBE_CHECKPOINT', json.dumps(snapshot_run(output, BACKUP)), flush=True)
    return report
