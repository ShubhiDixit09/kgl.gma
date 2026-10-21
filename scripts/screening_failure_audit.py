"""Summarize verified screening rows before inspecting individual traces."""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath

from scripts.audit_screening_backup import audit


ARMS = ('baseline', 'qualified_evidence')


def patch_shape(row):
    """Classify only what the saved result proves; names are a review cue."""
    if row.get('execution_status') != 'completed' or row.get('resolved') is None:
        return 'evaluation_error'
    if row.get('resolved') is True:
        return 'resolved'
    paths = row.get('changed_paths', [])
    if not paths or row.get('patch_chars', 0) == 0:
        return 'no_patch'
    names = [PurePosixPath(path).name.lower() for path in paths]
    if all(name.startswith(('repro', 'scratch', 'fix_')) for name in names):
        return 'scratch_named_paths_only'
    return 'patch_unresolved'


def summarize(verified):
    expected = verified['arms']
    by_arm = {arm: {row['task_id']: row for row in expected[arm]['rows']}
              for arm in ARMS}
    task_ids = json.loads((Path(__file__).resolve().parents[1] /
        'experiments/frozen-suite-v2.json').read_bytes())['task_ids']
    tasks = []
    for task_id in task_ids:
        arms = {}
        for arm in ARMS:
            row = by_arm[arm].get(task_id)
            if row is None:
                arms[arm] = {'status': 'not_recorded'}
            else:
                arms[arm] = {'status': patch_shape(row), 'resolved': row.get('resolved'),
                             'tool_calls': row.get('tool_calls'),
                             'duration_seconds': row.get('duration_seconds'),
                             'test_exit_code': row.get('test_exit_code'),
                             'changed_paths': row.get('changed_paths', [])}
        tasks.append({'task_id': task_id, 'arms': arms})
    comparable = [task for task in tasks if all(
        task['arms'][arm].get('resolved') is not None for arm in ARMS)]
    wins = sum(task['arms']['qualified_evidence']['resolved'] is True and
               task['arms']['baseline']['resolved'] is False for task in comparable)
    losses = sum(task['arms']['baseline']['resolved'] is True and
                 task['arms']['qualified_evidence']['resolved'] is False for task in comparable)
    return {
        'scope': 'Six frozen public-training tasks; shape labels do not diagnose causes',
        'archive_sha256': verified['archive_sha256'],
        'source_pack_sha256': verified['source_pack_sha256'],
        'run_status': verified['run_status'],
        'complete_task_accounting': verified['complete_task_accounting'],
        'arms': {arm: dict(Counter(task['arms'][arm]['status'] for task in tasks))
                 for arm in ARMS},
        'paired': {'comparable': len(comparable), 'evidence_only_wins': wins,
                   'baseline_only_wins': losses},
        'tasks': tasks,
        'interpretation_limits': [
            'A name such as repro.py suggests scratch work but is not proof of intent.',
            'No patch can reflect timing, diagnosis, or tool errors; inspect the trace.',
            'Elapsed evaluator time is not a direct measure of model generation time.',
            'Incomplete or errored pairs are excluded from paired wins and losses.',
        ],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(audit(args.archive)), indent=2))
