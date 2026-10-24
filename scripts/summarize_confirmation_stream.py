"""Account for a frozen sequential two-arm run from exported public scalars.

Arm labels are inferred from the frozen loop, not authenticated by these rows.
Use only a complete, ordered TASK_RESULT stream starting at task one. Audit the
raw archive independently before treating this as authenticated run evidence.
"""
import argparse
import json
from pathlib import Path

try:
    from .compare_paired_results import compare
except ImportError:
    from compare_paired_results import compare


def summarize(evidence, binding):
    tasks = binding['primary_model_task_ids']
    if not tasks or len(tasks) != len(set(tasks)):
        raise ValueError('Frozen task panel must be nonempty and unique')
    rows = evidence['task_results']
    if len(rows) > 2 * len(tasks):
        raise ValueError('More rows than the frozen two-arm plan')
    for i, row in enumerate(rows):
        if row['task_id'] != tasks[i % len(tasks)]:
            raise ValueError('Stream is not an ordered prefix of the frozen plan')
        if row.get('execution_status') not in ('completed', 'evaluation_error'):
            raise ValueError('Unknown execution status')
        if row['execution_status'] == 'completed' and type(row.get('resolved')) is not bool:
            raise ValueError('Completed grading requires a boolean outcome')
        if row['execution_status'] == 'evaluation_error' and row.get('resolved') is not None:
            raise ValueError('Evaluation error must remain unknown')
    n = len(tasks)
    data = {
        'task_ids': tasks, 'control_rows': rows[:n], 'candidate_rows': rows[n:],
        'uncalibrated_task_ids': binding['reference_failed_task_ids'],
        'arm_mapping': {'control': 'verbose', 'candidate': 'concise'},
        'status': 'all_scalar_rows_observed' if len(rows) == 2*n else 'partial_running_or_interrupted',
        'arm_assignment': 'Inferred from frozen verbose-first sequential loop and ordered scalar stream; raw archive authentication pending.',
    }
    report = compare(tasks, rows[:n], rows[n:], uncalibrated=data['uncalibrated_task_ids'])
    report.update(status=data['status'], observed_model_runs=len(rows), planned_model_runs=2*n,
                  arm_mapping=data['arm_mapping'])
    # A complete stream is not evidence that the notebook finished, nor that
    # runtime policy bytes and tools match. Keep those claims separate.
    report['notebook_completion_verified'] = False
    return data, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('binding', type=Path)
    parser.add_argument('--output-prefix', type=Path, required=True)
    args = parser.parse_args()
    data, report = summarize(json.loads(args.evidence.read_text()), json.loads(args.binding.read_text()))
    for suffix, value in [('input', data), ('report', report)]:
        path = Path(str(args.output_prefix) + '-' + suffix + '.json')
        path.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps({'observed': report['observed_model_runs'], 'planned': report['planned_model_runs'],
                      'status': report['status']}, indent=2))


if __name__ == '__main__':
    main()
