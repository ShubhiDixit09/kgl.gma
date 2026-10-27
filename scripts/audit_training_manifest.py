"""Audit metadata before downloading or converting public repair trajectories.

No trajectory text or code is executed. Passing this audit is not permission to
train: content, license notices, tokenizer mapping and adapter application still
need independent checks. Repository exclusions must cover every development and
confirmation panel, including unsuccessful or abandoned experiments.
"""
from collections import Counter, defaultdict
import hashlib
import json
import re


REPOSITORY_LICENSES = frozenset(('MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause'))
DATASET_LICENSES = REPOSITORY_LICENSES | {'CC-BY-4.0'}


def repo_name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', value):
        raise ValueError('Repository must be an explicit owner/name, not inferred from task text')
    return value.lower()


def audit(rows, excluded_repositories, *, seed='gemma-training-repository-split-v1', validation_fraction=0.2):
    if not 0 < validation_fraction < 1 or not seed:
        raise ValueError('Require a split seed and validation fraction between zero and one')
    blocked = {repo_name(r) for r in excluded_repositories}
    if not blocked:
        raise ValueError('Explicit evaluation repository exclusion registry required')
    rejected, parsed, blocked_digests = Counter(), [], set()
    input_rows = 0
    for row in rows:
        input_rows += 1
        try:
            repo = repo_name(row.get('repo'))
        except ValueError:
            rejected['missing_or_invalid_repository'] += 1
            continue
        reason = None
        if repo in blocked:
            reason = 'evaluation_repository_overlap'
            fingerprint = row.get('content_sha256')
            if isinstance(fingerprint,str) and re.fullmatch(r'[0-9a-f]{64}',fingerprint):
                blocked_digests.add(fingerprint)
        elif not isinstance(row.get('dataset_id'), str) or '/' not in row['dataset_id']:
            reason = 'missing_dataset_identity'
        elif not isinstance(row.get('revision'), str) or not re.fullmatch(r'[0-9a-f]{40}', row['revision']):
            reason = 'unpinned_dataset_revision'
        elif row.get('dataset_license') not in DATASET_LICENSES:
            reason = 'dataset_license_needs_review'
        elif row.get('repository_license') not in REPOSITORY_LICENSES:
            reason = 'repository_license_needs_review'
        elif row.get('resolved') is not True:
            reason = 'no_explicit_success_label'
        elif not isinstance(row.get('instance_id'), str) or not row['instance_id']:
            reason = 'missing_instance_identity'
        elif not isinstance(row.get('content_sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', row['content_sha256']):
            reason = 'missing_content_digest'
        if reason:
            rejected[reason] += 1
            continue
        parsed.append(dict(row, repo=repo))

    # Same content under different repository identities cannot certify a
    # repository-disjoint split. Drop all such copies, not just the second row.
    content_repos = defaultdict(set)
    for row in parsed:
        content_repos[row['content_sha256']].add(row['repo'])
    ambiguous = {h for h, repos in content_repos.items() if len(repos) > 1}
    eligible = []
    seen_issues = set()
    for row in sorted(parsed, key=lambda r: (r['repo'], r['instance_id'], r['dataset_id'],
                                            r['revision'], r['content_sha256'])):
        issue = (row['repo'], row['instance_id'])
        if row['content_sha256'] in blocked_digests:
            rejected['evaluation_content_overlap'] += 1
        elif row['content_sha256'] in ambiguous:
            rejected['cross_repository_content_duplicate'] += 1
        elif issue in seen_issues:
            rejected['repeated_issue_or_format'] += 1
        else:
            seen_issues.add(issue)
            eligible.append(row)

    def partition(repo):
        value = int(hashlib.sha256((seed+'|'+repo).encode()).hexdigest(),16) / 2**256
        return 'validation' if value < validation_fraction else 'train'

    counts = {name: Counter() for name in ('train', 'validation')}
    provenance = Counter()
    for row in eligible:
        counts[partition(row['repo'])][row['repo']] += 1
        provenance[(row['dataset_id'],row['revision'])] += 1
    return {'status':'metadata_audited_only', 'training_ready':False,
            'input_rows':input_rows,
            'eligible_metadata_rows':len(eligible), 'rejected_rows':sum(rejected.values()),
            'rejections':dict(sorted(rejected.items())), 'seed':seed,
            'validation_fraction':validation_fraction,
            'excluded_repositories':sorted(blocked),
            'partitions':{name:{'rows':sum(c.values()),'repositories':dict(sorted(c.items()))}
                          for name,c in counts.items()},
            'dataset_revisions':[{'dataset_id':d,'revision':r,'eligible_rows':n}
                                 for (d,r),n in sorted(provenance.items())],
            'limitations':['Manifest claims and content digests are not independently authenticated.',
                'No near-duplicate, issue-equivalence or pretraining contamination guarantee.',
                'Only one trajectory per explicit repository/instance pair is retained; this is a narrow SFT pilot policy.',
                'Card license metadata does not replace underlying source licenses and attribution.',
                'Successful historical labels do not establish Gemma tool compatibility or a current execution pass.',
                'No model training, dataset download, credential access or Gemma repair measurement was performed.']}


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest');parser.add_argument('exclusions',help='JSON list of repository names')
    args=parser.parse_args()
    with open(args.manifest) as stream: rows=[json.loads(line) for line in stream if line.strip()]
    with open(args.exclusions) as stream: exclusions=json.load(stream)
    print(json.dumps(audit(rows, exclusions),indent=2))
