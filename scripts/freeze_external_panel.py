"""Freeze repository-disjoint confirmation metadata without inspecting outcomes.

Disjointness is relative to explicit repository identities, not hidden tasks,
pretraining, repository forks or unknown aliases. This does not acquire tasks,
authenticate provenance, run controls or qualify an evaluation environment.
"""
from collections import Counter, defaultdict
import hashlib
import json
import re

from scripts.freeze_confirmation_panel import canonical, freeze

PUBLIC_DEVELOPMENT_REPOSITORIES = frozenset((
    'fastapi/fastapi', 'textualize/rich', 'psf/requests', 'encode/httpx'))
# Verified against GitHub repository IDs on 2026-10-27. A known fork is excluded
# separately: it is not relabeled as the canonical upstream repository.
KNOWN_REDIRECTS = {'tiangolo/fastapi': 'fastapi/fastapi',
                   'willmcgugan/rich': 'textualize/rich',
                   'requests/requests': 'psf/requests'}
KNOWN_DEVELOPMENT_FORKS = frozenset(('kennethreitz/requests',))


def repository(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', value):
        raise ValueError('Require explicit owner/repository metadata')
    normalized = value.lower()
    return KNOWN_REDIRECTS.get(normalized, normalized)


def freeze_external(metadata, excluded_repositories, exposed_ids, *, count=24,
                    min_repositories=6, max_per_repository=4,
                    seed='gemma-external-confirmation-v1-20261027'):
    for value in (count, min_repositories, max_per_repository):
        if type(value) is not int or value < 1:
            raise ValueError('Panel size, repository minimum and cap must be positive integers')
    if count < min_repositories or not isinstance(seed, str) or not seed:
        raise ValueError('Panel must accommodate the repository minimum and have a seed')
    blocked = (PUBLIC_DEVELOPMENT_REPOSITORIES | KNOWN_DEVELOPMENT_FORKS
               | {repository(r) for r in excluded_repositories})
    exposed = set(exposed_ids)
    if any(not isinstance(t, str) or not t or t.strip() != t for t in exposed):
        raise ValueError('Exposure registry requires normalized task IDs')
    rows, seen = [], set()
    for row in metadata:
        if set(row) != {'instance_id', 'repo'}:
            raise ValueError('Only task ID and repository metadata may reach selection')
        task = row['instance_id']
        if not isinstance(task, str) or not task or task.strip() != task or task in seen:
            raise ValueError('Require unique normalized task IDs before exclusions')
        seen.add(task)
        rows.append({'instance_id': task, 'repo': repository(row['repo'])})
    rows.sort(key=lambda r: r['instance_id'])

    def rank(value):
        return hashlib.sha256(canonical([seed, value])).hexdigest()

    buckets = defaultdict(list)
    for row in rows:
        if row['repo'] not in blocked and row['instance_id'] not in exposed:
            buckets[row['repo']].append(row)
    if len(buckets) < min_repositories:
        raise ValueError('Insufficient unexposed repositories; no fallback to public development repos')
    bounded = []
    for repo in sorted(buckets):
        bounded.extend(sorted(buckets[repo], key=lambda r: (rank(r['instance_id']), r['instance_id']))[:max_per_repository])
    if len(bounded) < count:
        raise ValueError('Insufficient tasks under repository cap; refusing to shrink or exceed cap')
    result = freeze(bounded, exposed, count=count, seed=seed)
    counts = Counter(r['repo'] for r in result['selection'])
    if len(counts) < min_repositories or max(counts.values()) > max_per_repository:
        raise ValueError('Selected panel violates repository diversity constraints')
    result.update({
        'input_metadata_sha256': hashlib.sha256(canonical(rows)).hexdigest(),
        'excluded_repositories': sorted(blocked),
        'excluded_repositories_sha256': hashlib.sha256(canonical(sorted(blocked))).hexdigest(),
        'repository_disjoint_relative_to_registry': True,
        'min_repositories': min_repositories, 'max_per_repository': max_per_repository,
        'eligible_repositories_before_cap': len(buckets),
        'reference_controls_run': False, 'empty_controls_run': False,
        'environment_qualified': False, 'model_runs': 0,
        'scope': 'External metadata selection only. Registry completeness, aliases, licenses, runtime and repository provenance require independent checks. Not a hidden score or measured transfer result.'})
    return result


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metadata', type=Path, help='JSONL with only instance_id and repo')
    parser.add_argument('excluded_repositories', type=Path, help='JSON array; public development repos are always blocked')
    parser.add_argument('exposed_ids', type=Path, help='JSON array of all previously inspected task IDs')
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.metadata.read_text().splitlines() if line.strip()]
    print(json.dumps(freeze_external(rows, json.loads(args.excluded_repositories.read_text()),
                                    json.loads(args.exposed_ids.read_text())), indent=2))
