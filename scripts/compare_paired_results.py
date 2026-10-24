"""Summarize two frozen development arms without dropping unknown outcomes.

This consumes scalar rows, not private traces. It does not authenticate a run;
use audit_policy_experiment.py on the raw archive separately.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def compare(task_ids, control_rows, candidate_rows, *, uncalibrated=()):
    control_rows, candidate_rows = list(control_rows), list(candidate_rows)
    tasks = list(task_ids)
    if not tasks or len(tasks) != len(set(tasks)):
        raise ValueError('Planned task IDs must be nonempty and unique')
    if any(not isinstance(t, str) or not t for t in tasks):
        raise ValueError('Task IDs must be nonempty strings')
    excluded = set(uncalibrated)
    if not excluded <= set(tasks):
        raise ValueError('Uncalibrated task is outside the planned panel')

    def index(rows):
        result = {}
        for row in rows:
            task = row['task_id']
            if task not in tasks or task in result:
                raise ValueError('Unexpected or duplicate task result')
            outcome = row.get('resolved')
            if outcome is not None and type(outcome) is not bool:
                raise ValueError('resolved must be boolean or null')
            if row.get('execution_status') == 'evaluation_error' and outcome is not None:
                raise ValueError('Evaluation error must remain unknown')
            result[task] = outcome
        return result

    control, candidate = index(control_rows), index(candidate_rows)
    details = {'control': {r['task_id']: r for r in control_rows},
               'candidate': {r['task_id']: r for r in candidate_rows}}

    # Missing costs remain missing, including when old summaries contain only
    # resolution. Never extrapolate a partially observed arm to a full run.
    for rows in details.values():
        for row in rows.values():
            for field in ('tool_calls', 'patch_chars', 'duration_seconds'):
                value = row.get(field)
                if value is None:
                    continue
                numeric = (type(value) is int if field != 'duration_seconds'
                           else type(value) in (int, float))
                if not numeric or not math.isfinite(value) or value < 0:
                    raise ValueError(f'{field} must be nonnegative and finite, or null')

    def panel(ids):
        n = len(ids)
        summaries = {}
        for name, rows in [('control', control), ('candidate', candidate)]:
            wins = sum(rows.get(t) is True for t in ids)
            losses = sum(rows.get(t) is False for t in ids)
            summaries[name] = {
                'planned': n, 'resolved': wins, 'graded_failures': losses,
                'unknown_or_missing': n - wins - losses,
                'resolution_lower_bound': wins / n if n else None,
                'resolution_upper_bound': (n - losses) / n if n else None,
            }
            observed = [details[name][t] for t in ids if t in details[name]]
            calls = [r['tool_calls'] for r in observed if r.get('tool_calls') is not None]
            durations = [r['duration_seconds'] for r in observed if r.get('duration_seconds') is not None]
            patches = [r['patch_chars'] for r in observed if r.get('patch_chars') is not None]
            summaries[name]['observed_costs'] = {
                'tool_calls_total': sum(calls) if calls else None,
                'tool_call_rows_observed': len(calls), 'tool_call_rows_missing': n - len(calls),
                'duration_seconds_total': sum(durations) if durations else None,
                'duration_rows_observed': len(durations), 'duration_rows_missing': n - len(durations),
                'empty_patches_observed': sum(v == 0 for v in patches) if patches else None,
                'patch_rows_observed': len(patches), 'patch_rows_missing': n - len(patches),
                'scope': 'Recorded tool calls and per-task elapsed duration, which may include verification overhead; excludes shared model startup. Partial arms and differently sized subsets are not cost-matched comparisons.',
            }
        pairs = [(t, control.get(t), candidate.get(t)) for t in ids]
        known = [(t, a, b) for t, a, b in pairs if a is not None and b is not None]
        improved = [t for t, a, b in known if not a and b]
        regressed = [t for t, a, b in known if a and not b]
        unknown = [t for t, a, b in pairs if a is None or b is None]
        net = len(improved) - len(regressed)
        discordant = len(improved) + len(regressed)
        tail = sum(math.comb(discordant, k) for k in range(min(len(improved), len(regressed)) + 1))
        p = min(1.0, 2 * tail / (2 ** discordant)) if discordant else 1.0
        # Each unobserved pair can contribute -1, 0 or +1. These deliberately
        # conservative bounds never turn a partial run into a completed score.
        return {
            'arms': summaries, 'known_pairs': len(known), 'unknown_pairs': unknown,
            'candidate_only_repairs': improved, 'control_only_repairs': regressed,
            'both_resolved': [t for t, a, b in known if a and b],
            'both_failed': [t for t, a, b in known if not a and not b],
            'net_resolved_known_pairs': net,
            'net_resolved_bounds': [net - len(unknown), net + len(unknown)],
            'exact_paired_sign_test_two_sided_p': p,
            'sign_test_discordant_pairs': discordant,
            'sign_test_scope': 'Descriptive only: assumes independent exchangeable task pairs under the null; inspected tasks, shared repositories, fixed arm order and adaptive selection limit inference.',
        }

    return {
        'all_planned_tasks': panel(tasks),
        'calibration_passing_subset': panel([t for t in tasks if t not in excluded]),
        'uncalibrated_task_ids': [t for t in tasks if t in excluded],
        'calibration_scope': 'Caller-supplied reference-control exclusions, never silently removed from the primary denominator.',
        'raw_archive_authenticated': False,
        'promotion_established': False,
        'scope': 'Paired development accounting only. A positive delta is not proof of generalization or an official leaderboard score. Repeat frozen policies on untouched tasks before promotion.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON with task_ids, control_rows, candidate_rows, optional uncalibrated_task_ids')
    args = parser.parse_args()
    raw = args.input.read_bytes()
    data = json.loads(raw)
    report = compare(data['task_ids'], data['control_rows'], data['candidate_rows'],
                     uncalibrated=data.get('uncalibrated_task_ids', []))
    report['scalar_input_sha256'] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
