"""Project a sequential scoring budget from local scalar actor records.

This estimates throughput only. It is not a hidden score or a guarantee about
the competition executor. It rejects incomplete/non-scalar input.
"""

import argparse
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/confirmation-policy-v1-observed-scalars-2026-10-25.json'


def project(source, tasks=120, hours=12):
    records = json.loads(Path(source).read_text())['task_results']
    if len(records) != 48:
        raise ValueError(f'Expected all 48 paired actor records, got {len(records)}')
    for row in records:
        if type(row.get('resolved')) is not bool or type(row.get('patch_chars')) is not int:
            raise ValueError('Missing resolution or patch scalar')
        duration = row.get('duration_seconds')
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
            raise ValueError('Missing, invalid, or nonpositive duration')
    times = [r['duration_seconds'] for r in records]
    mean = statistics.mean(times)
    margin = hours * 3600 - tasks * mean
    return {
        'scope': 'Descriptive local public-task projection, not official scoring telemetry or a hidden result.',
        'source': str(Path(source).relative_to(ROOT)),
        'actor_records': len(records),
        'actor_seconds_mean': mean,
        'actor_seconds_median': statistics.median(times),
        'duration_at_least_295_seconds': sum(t >= 295 for t in times),
        'duration_above_300_seconds': sum(t > 300 for t in times),
        'empty_patches': sum(r['patch_chars'] == 0 for r in records),
        'successful_actor_seconds_mean': statistics.mean(r['duration_seconds'] for r in records if r['resolved']),
        'failed_actor_seconds_mean': statistics.mean(r['duration_seconds'] for r in records if not r['resolved']),
        'assumed_sequential_tasks': tasks,
        'assumed_wall_hours': hours,
        'projected_actor_minutes': tasks * mean / 60,
        'remaining_non_actor_minutes': margin / 60,
        'remaining_non_actor_seconds_per_task': margin / tasks,
        'caveat': 'Actor durations may include local verification, and hidden task mix and executor overhead differ. Reserve margin for startup, checkout, verification, runtime variance and final packaging.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tasks', type=int, default=120)
    parser.add_argument('--hours', type=float, default=12)
    args = parser.parse_args()
    if args.tasks < 1 or not math.isfinite(args.hours) or args.hours <= 0:
        parser.error('tasks and hours must be positive and finite')
    print(json.dumps(project(SOURCE, args.tasks, args.hours), indent=2))
