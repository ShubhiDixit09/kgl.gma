"""Freeze a balanced public-training confirmation panel from metadata only.

Selection never uses issue text, reference patches, test names or outcomes.
Task novelty is relative to a caller-supplied exposure registry, not pretraining.
"""
import hashlib
import json
from collections import Counter, defaultdict


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def freeze(metadata, exposed_ids, *, count=24, seed='gemma-confirmation-v1'):
    if type(count) is not int or count < 1:
        raise ValueError('count must be a positive integer')
    if not isinstance(seed, str) or not seed:
        raise ValueError('seed must be a nonempty string')
    rows, seen = [], set()
    for row in metadata:
        if set(row) != {'instance_id', 'repo'}:
            raise ValueError('Selector accepts task ID and repository metadata only')
        task, repo = row['instance_id'], row['repo']
        if not all(isinstance(v, str) and v.strip() == v and v for v in (task, repo)):
            raise ValueError('Task and repository must be nonempty normalized strings')
        if task in seen:
            raise ValueError('Duplicate task ID')
        seen.add(task)
        rows.append(dict(row))
    rows.sort(key=lambda r: r['instance_id'])
    exposed = sorted(set(exposed_ids))
    if any(not isinstance(t, str) or not t for t in exposed):
        raise ValueError('Exposure IDs must be nonempty strings')
    exposed_repos = {r['repo'] for r in rows if r['instance_id'] in exposed}
    eligible = [r for r in rows if r['instance_id'] not in exposed]
    if len(eligible) < count:
        raise ValueError('Insufficient unexposed tasks; refusing to shrink or reuse tasks')

    def rank(label):
        return hashlib.sha256(canonical([seed, label])).hexdigest()

    buckets = defaultdict(list)
    for row in eligible:
        buckets[row['repo']].append(row)
    for bucket in buckets.values():
        bucket.sort(key=lambda r: (rank(r['instance_id']), r['instance_id']))
    repos = sorted(buckets, key=lambda repo: (rank(repo), repo))
    selected = []
    offset = 0
    while len(selected) < count:
        for repo in repos:
            if offset < len(buckets[repo]):
                selected.append(buckets[repo][offset])
                if len(selected) == count:
                    break
        offset += 1
    novel_repo_tasks = [r['instance_id'] for r in eligible if r['repo'] not in exposed_repos]
    return {
        'status': 'frozen_not_evaluated', 'seed': seed, 'planned': count,
        'metadata_sha256': hashlib.sha256(canonical(rows)).hexdigest(),
        'exposure_registry_sha256': hashlib.sha256(canonical(exposed)).hexdigest(),
        'known_exposed_task_ids': exposed,
        'selection': selected,
        'selected_task_ids': [r['instance_id'] for r in selected],
        'selected_by_repo': dict(sorted(Counter(r['repo'] for r in selected).items())),
        'available_by_repo': dict(sorted(Counter(r['repo'] for r in eligible).items())),
        'selected_from_previously_exposed_repositories': any(r['repo'] in exposed_repos for r in selected),
        'repository_transfer_eligible_task_count': len(novel_repo_tasks),
        'repository_transfer_claim': False,
        'selection_method': 'Seeded SHA-256 task order within repositories, seeded repository order, round-robin balanced selection. Input-order invariant; no outcome filtering.',
        'calibration_policy': 'Run reference and empty controls after freezing. Retain all planned tasks in primary model results; report calibration failures separately. Never replace failures with easier tasks.',
        'policy_freeze': 'Pin exact policy hashes before model evaluation. Do not retune using confirmation outcomes; consumed tasks enter the exposure registry.',
        'scope': 'Public-training confirmation panel relative to known exposure IDs. Registry completeness is not certified; not a hidden score, pretraining-clean benchmark or repository-transfer result.',
    }
