"""Scorer-only controls and hash-authenticated rescoring of existing actor patches.

Never load this into an actor package. No model calls, prompt changes, reference
patch export, test changes, grading-command changes or TLS bypass.
"""
import asyncio
import hashlib
import json
from pathlib import Path
import time


def recover_actor_patches(root, expected):
    """Accept existing actor patches only if their complete bytes match V23 hashes."""
    wanted = {r['patch_sha256'] for rows in expected.values() for r in rows if r['patch_chars']}
    recovered = {}
    for path in sorted(Path(root).rglob('*')):
        if not path.is_file() or 'private-verification' in path.parts:
            continue
        if path.suffix not in ('.patch', '.diff', '.json') or path.stat().st_size > 4_000_000:
            continue
        candidates = []
        if path.suffix in ('.patch', '.diff'):
            candidates.append(path.read_bytes())
        else:
            try:
                value = json.loads(path.read_text())
                if isinstance(value, dict):
                    for field in ('patch', 'submitted_patch', 'model_patch'):
                        if isinstance(value.get(field), str):
                            candidates.append(value[field].encode())
            except (ValueError, UnicodeError):
                continue
        for candidate in candidates:
            digest = hashlib.sha256(candidate).hexdigest()
            if digest in wanted:
                recovered[digest] = candidate.decode('utf-8')
    return recovered


async def corrected_run(data, output, task_ids, expected_actor_rows, actor_output, concurrency=3):
    from adk_eval_core.tracing import SessionTrace
    from swegemma.config import EvalConfig
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    data, output = Path(data), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    tasks = {t.instance_id: t for t in load_tasks(data / 'tasks.jsonl')}
    if len(task_ids) != 24 or len(set(task_ids)) != 24 or not set(task_ids) <= tasks.keys():
        raise ValueError('Expected complete frozen 24-task panel')
    profiles = {task_id: dependency_profile(task_id, data) for task_id in task_ids}
    metadata = {'environment': ENVIRONMENT_ID, 'concurrency': concurrency,
                'tasks_manifest_sha256': hashlib.sha256((data / 'tasks.jsonl').read_bytes()).hexdigest(),
                'task_ids': task_ids, 'profiles': profiles,
                'verification_timeout_seconds': 300,
                'scope': 'Explicit local dependency variant; no hidden Docker parity. Requests/Rich isolated, FastAPI supplements V3 inheritance. Existing V23 patches are rescored, not regenerated.'}
    (output / 'manifest.json').write_text(json.dumps(metadata, indent=2) + '\n')

    class FixedPatchEvaluator(Evaluator):
        fixed_mode = 'empty'
        fixed_patch = ''

        async def _run_agent_sandbox(self, task, snapshot_path, task_index, total_tasks, **kwargs):
            return (task.patch if self.fixed_mode == 'reference' else self.fixed_patch), None, SessionTrace()

    rows = []
    semaphore = asyncio.Semaphore(concurrency)

    async def evaluate(mode, task_id, patch='', patch_sha256=None):
        async with semaphore:
            token = ACTIVE_TASK.set(profiles[task_id])
            started = time.monotonic()
            try:
                config = EvalConfig(tasks_path=data / 'tasks.jsonl', snapshots_dir=data / 'snapshots',
                    results_dir=output / mode / task_id, submission_dir=output, models=None,
                    sandbox='subprocess', wheels_dir=data / 'wheels', graph_dir=str(data / 'graphs'),
                    embeddings_dir=str(data / 'embeddings'), timeout_seconds=90,
                    verification_timeout_seconds=300, max_time_minutes=5,
                    max_tool_calls=40, max_turns=60, verbose=False)
                evaluator = FixedPatchEvaluator(config)
                evaluator.fixed_mode, evaluator.fixed_patch = mode, patch
                result = await evaluator.evaluate_task(task=tasks[task_id], task_index=task_ids.index(task_id)+1, total_tasks=len(task_ids))
                row = {'task_id': task_id, 'control': mode, 'resolved': result.resolved,
                       'test_exit_code': result.test_exit_code, 'execution_status': 'completed'}
                try:
                    row['diagnostics'] = capture_diagnostics(result, output / 'private_diagnostics' / (mode + '_' + task_id + '.json'))
                except Exception as exc:
                    row['diagnostics'] = {'status': 'capture_error', 'error_type': type(exc).__name__}
            except Exception as exc:
                # Exception messages can contain private source/test text.
                row = {'task_id': task_id, 'control': mode, 'resolved': None,
                       'execution_status': 'evaluation_error', 'error_type': type(exc).__name__}
                folder = output / 'private_diagnostics'; folder.mkdir(exist_ok=True)
                (folder / (mode + '_' + task_id + '-exception.txt')).write_text(str(exc))
            finally:
                ACTIVE_TASK.reset(token)
            row['duration_seconds'] = time.monotonic() - started
            if patch_sha256 is not None:
                row['actor_patch_sha256'] = patch_sha256
            return row

    def record(row):
        rows.append(row)
        with (output / 'scalar-journal.jsonl').open('a') as journal:
            journal.write(json.dumps(row) + '\n')
        safe = {k: v for k, v in row.items() if k != 'diagnostics'}
        print('CORRECTED_SCORER_RESULT', json.dumps(safe), flush=True)
        (output / 'summary.json').write_text(json.dumps({'manifest': metadata, 'rows': rows}, indent=2) + '\n')

    for mode in ('empty', 'reference'):
        for future in asyncio.as_completed([evaluate(mode, task_id) for task_id in task_ids]):
            record(await future)
        print('CORRECTED_CONTROL_PHASE_COMPLETE', mode,
              sum(r['control'] == mode and r.get('resolved') is True for r in rows), len(task_ids), flush=True)

    recovered = recover_actor_patches(actor_output, expected_actor_rows)
    print('FROZEN_ACTOR_PATCH_RECOVERY', json.dumps({'expected_nonempty_unique': len({r['patch_sha256'] for arm in expected_actor_rows.values() for r in arm if r['patch_chars']}),
                                                   'recovered_nonempty_unique': len(recovered)}), flush=True)
    for arm, previous in expected_actor_rows.items():
        futures = []
        for prior in previous:
            digest = prior['patch_sha256']
            if not prior['patch_chars']:
                patch = ''
            elif digest in recovered:
                patch = recovered[digest]
            else:
                record({'task_id': prior['task_id'], 'control': arm, 'resolved': None,
                        'execution_status': 'missing_authenticated_actor_patch', 'actor_patch_sha256': digest})
                continue
            if hashlib.sha256(patch.encode()).hexdigest() != digest:
                raise ValueError('Actor patch hash mismatch')
            futures.append(evaluate(arm, prior['task_id'], patch, digest))
        for future in asyncio.as_completed(futures):
            record(await future)
    summary = {'manifest': metadata, 'rows': rows,
               'resolved_by_mode': {mode: sum(r['control'] == mode and r.get('resolved') is True for r in rows)
                                    for mode in ('empty', 'reference', *expected_actor_rows)},
               'planned_per_mode': len(task_ids),
               'scope': 'Reference calibration and unchanged-patch rescoring only. No new actor run or leaderboard score.'}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('CORRECTED_CALIBRATION_COMPLETE', json.dumps({k: v for k, v in summary.items() if k not in ('manifest', 'rows')}), flush=True)
    return summary
