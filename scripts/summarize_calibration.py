"""Account for every frozen empty/reference control without hiding failures.

Consumes scalar records only. This is accounting, not archive authentication or
proof that the subprocess verifier matches the hidden competition environment.
"""
import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(panel, rows):
    tasks = panel['selected_task_ids']
    if not tasks or len(tasks) != len(set(tasks)):
        raise ValueError('Panel task IDs must be unique and nonempty')
    repos = {r['instance_id']: r['repo'] for r in panel['selection']}
    if len(repos) != len(panel['selection']) or set(repos) != set(tasks):
        raise ValueError('Panel repository metadata does not match task IDs')
    planned = [(mode, task) for mode in ('empty', 'reference') for task in tasks]
    observed = [(r['control'], r['task_id']) for r in rows]
    if observed != planned[:len(rows)]:
        raise ValueError('Unexpected, duplicate, out-of-order or non-prefix control rows')
    index = {}
    for row in rows:
        value = row.get('resolved')
        if value is not None and type(value) is not bool:
            raise ValueError('resolved must be boolean or null')
        if row.get('execution_status') == 'evaluation_error' and value is not None:
            raise ValueError('Evaluation errors must remain unknown')
        index[row['control'], row['task_id']] = value
    matrix = []
    for task in tasks:
        empty, reference = index.get(('empty', task)), index.get(('reference', task))
        if empty is True:
            status = 'negative_control_anomaly'
        elif reference is False:
            status = 'reference_failed'
        elif reference is True and empty is False:
            status = 'calibrated'
        else:
            status = 'unknown_or_incomplete'
        matrix.append({'task_id':task, 'repo':repos[task], 'empty_resolved':empty,
                       'reference_resolved':reference, 'calibration_status':status})
    counts = Counter(r['calibration_status'] for r in matrix)
    by_repo = {}
    for repo in sorted(set(repos.values())):
        selected = [r for r in matrix if r['repo'] == repo]
        by_repo[repo] = {'planned':len(selected),
                         **{label:sum(r['calibration_status'] == label for r in selected)
                            for label in ('calibrated','reference_failed','negative_control_anomaly','unknown_or_incomplete')}}
    return {
        'planned_tasks':len(tasks), 'planned_control_rows':len(planned),
        'recorded_control_rows':len(rows), 'missing_control_rows':len(planned)-len(rows),
        'all_control_rows_recorded':len(rows) == len(planned),
        'known_control_outcomes':sum(r.get('resolved') is not None for r in rows),
        'all_control_outcomes_known':len(rows) == len(planned) and all(r.get('resolved') is not None for r in rows),
        'counts':{label:counts[label] for label in ('calibrated','reference_failed','negative_control_anomaly','unknown_or_incomplete')},
        'has_negative_control_anomaly':counts['negative_control_anomaly'] > 0,
        'by_repo':by_repo, 'task_matrix':matrix,
        'primary_model_denominator':len(tasks),
        'interpretation':'A passing reference and failing empty control calibrate a task locally. Reference failures stay flagged in the full model denominator. A passing empty control requires scorer investigation. Unknown outcomes are never failures or passes.',
        'raw_archive_authenticated':False,
        'scope':'Frozen-panel calibration accounting only; private error/test text omitted. No hidden-scorer parity or model-performance claim.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', type=Path)
    parser.add_argument('control_record', type=Path)
    args = parser.parse_args()
    panel = json.loads(args.panel.read_text())
    record = json.loads(args.control_record.read_text())
    print(json.dumps(summarize(panel, record['results']),indent=2))


if __name__ == '__main__':
    main()
