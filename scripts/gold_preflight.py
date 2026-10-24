"""Scorer-only reference/empty-patch controls in the unchanged Kaggle evaluator.

Never import this into an actor source pack. It reads reference patches only in
the scorer, performs no model calls, and exports scalar outcomes, not patches.
The subprocess environment is not claimed to match the hidden Docker scorer.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

TASK_IDS = ('fastapi_14266', 'fastapi_11194', 'rich_3063', 'rich_3905',
            'requests_7205', 'requests_6757')


def capture_diagnostics(result, destination, max_bytes=65536):
    """Save only named verification text, never serialize the whole result.

    Private scorer output may contain protected test text; do not commit these
    files or include them in an actor archive. Missing fields remain explicit:
    this adapter cannot recover logs the installed evaluator does not expose.
    """
    if max_bytes <= 0:
        raise ValueError('max_bytes must be positive')
    fields = ('test_output', 'test_stdout', 'test_stderr',
              'verification_output', 'verification_stdout', 'verification_stderr')
    try:
        available = sorted(vars(result))
    except TypeError:
        available = []
    content, identities = {}, {}
    for field in fields:
        value = getattr(result, field, None)
        if not isinstance(value, str) or not value:
            continue
        raw = value.encode('utf-8')
        # Keep both ends: setup failures often appear first, test summaries last.
        if len(raw) > max_bytes:
            left = max_bytes // 2
            value = (raw[:left].decode('utf-8', errors='replace') +
                     '\n[DIAGNOSTIC TRUNCATED]\n' +
                     raw[-(max_bytes-left):].decode('utf-8', errors='replace'))
        content[field] = value
        identities[field] = {'original_bytes': len(raw),
                             'original_sha256': hashlib.sha256(raw).hexdigest(),
                             'truncated': len(raw) > max_bytes}
    if content:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(content, indent=2))
    return {'result_fields': available, 'captured': identities,
            'status': 'captured_private_text' if content else 'no_supported_text_exposed'}


async def run(data, output, task_ids=TASK_IDS):
    from adk_eval_core.tracing import SessionTrace
    from swegemma.config import EvalConfig
    from swegemma.evaluate import Evaluator
    from swegemma.models import load_tasks

    data, output = Path(data), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest_bytes = (data / 'tasks.jsonl').read_bytes()
    tasks = {t.instance_id: t for t in load_tasks(data / 'tasks.jsonl')}
    ids = list(task_ids)
    if not ids or len(ids) != len(set(ids)) or any(t not in tasks for t in ids):
        raise ValueError('Task IDs must be a nonempty unique subset of the source manifest')
    packages = {}
    for name in ('swegemma', 'adk-eval-core', 'adk-submission', 'pytest', 'pydantic', 'starlette', 'httpx'):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    metadata = {'task_ids': ids, 'tasks_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
                'python': sys.version, 'packages': packages,
                'sandbox': 'subprocess_default_unchanged',
                'scope': 'Scorer-only controls; no actor, no model serving, no task-specific dependency pins, no hidden-scorer equivalence claim.'}
    (output / 'manifest.json').write_text(json.dumps(metadata, indent=2))

    class FixedPatchEvaluator(Evaluator):
        control_mode = 'reference'

        async def _run_agent_sandbox(self, task, snapshot_path, task_index, total_tasks, **kwargs):
            # Reference labels stay in scorer memory and never enter an actor prompt.
            return (task.patch if self.control_mode == 'reference' else ''), None, SessionTrace()

    rows = []
    with (output / 'controls.jsonl').open('x') as journal:
        for mode in ('empty', 'reference'):
            config = EvalConfig(tasks_path=data / 'tasks.jsonl', snapshots_dir=data / 'snapshots',
                results_dir=output / mode, submission_dir=output, models=None,
                sandbox='subprocess', wheels_dir=data / 'wheels',
                graph_dir=str(data / 'graphs'), embeddings_dir=str(data / 'embeddings'),
                timeout_seconds=90, verification_timeout_seconds=300,
                max_time_minutes=5, max_tool_calls=40, max_turns=60, verbose=False)
            evaluator = FixedPatchEvaluator(config)
            evaluator.control_mode = mode
            for index, task_id in enumerate(ids, 1):
                started = time.monotonic()
                try:
                    result = await evaluator.evaluate_task(task=tasks[task_id], task_index=index, total_tasks=len(ids))
                    row = {'task_id': task_id, 'control': mode, 'resolved': result.resolved,
                           'test_exit_code': result.test_exit_code,
                           'error': (getattr(result, 'error', None) or '')[:400],
                           'execution_status': 'completed'}
                    # Diagnostics must not convert a valid scorer outcome into
                    # an evaluation exception if optional logging fails.
                    try:
                        row['diagnostics'] = capture_diagnostics(
                            result, output / 'private_diagnostics' / f'{mode}_{index:03d}.json')
                    except Exception as diagnostic_error:
                        row['diagnostics'] = {'status': 'capture_error',
                                              'error_type': type(diagnostic_error).__name__}
                except Exception as exc:
                    row = {'task_id': task_id, 'control': mode, 'resolved': None,
                           'execution_status': 'evaluation_error', 'error_type': type(exc).__name__,
                           'error': str(exc)[:400]}
                row['duration_seconds'] = time.monotonic() - started
                rows.append(row)
                journal.write(json.dumps(row) + '\n'); journal.flush()
                print('CONTROL_RESULT', json.dumps(row), flush=True)
                (output / 'summary.json').write_text(json.dumps({'manifest': metadata, 'rows': rows}, indent=2))
    summary = {'manifest': metadata, 'rows': rows,
               'reference_resolved': sum(r['control'] == 'reference' and r.get('resolved') is True for r in rows),
               'reference_total': len(ids),
               'empty_resolved': sum(r['control'] == 'empty' and r.get('resolved') is True for r in rows),
               'limits': 'An empty-patch control may bypass verification. Reference failures identify uncalibrated tasks, not necessarily agent errors; passing references do not prove the hidden scorer matches.'}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2))
    print('GOLD_PREFLIGHT_RESULT', json.dumps(summary), flush=True)
    return summary


if __name__ == '__main__':
    import asyncio
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(run(args.data, args.output))
