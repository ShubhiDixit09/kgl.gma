"""CPU-only localization diagnostic on public development snapshots.

Evaluator-only: developer patch paths are labels, never retrieval inputs. The
source-only archive projection is a proxy for the actor's tracked working tree;
it does not recover the original Git index. No repository code is executed.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import statistics
import subprocess
import tarfile
import tempfile
import time

from agent_tools.retrieve_context import EXTENSIONS, SKIP_PARTS

SEED = 'gemma-snapshot-localization-v1-20261026'
MAX_PROJECT_BYTES = 128 * 1024**2
MAX_SOURCE_BYTES = 512 * 1024


def safe_path(name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or '\\' in name or '\0' in name:
        raise ValueError('Unsafe relative path')
    return p


def source_path(name):
    p = safe_path(name)
    return p.suffix in EXTENSIONS and not (set(p.parts) & (SKIP_PARTS | {'.git'}))


def patch_paths(patch):
    """File paths only, from developer patch headers; ignore patch bodies."""
    found = set()
    old_path = None
    old_left = new_left = 0
    for line in patch.splitlines():
        hunk = re.match(r'^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@', line)
        if hunk:
            old_left = int(hunk[1]) if hunk[1] is not None else 1
            new_left = int(hunk[2]) if hunk[2] is not None else 1
            old_path = None
            continue
        if old_left or new_left:
            if line.startswith(' '): old_left -= 1; new_left -= 1
            elif line.startswith('-'): old_left -= 1
            elif line.startswith('+'): new_left -= 1
            elif line.startswith('\\ No newline'): continue
            else: raise ValueError('Malformed unified hunk')
            if old_left < 0 or new_left < 0:
                raise ValueError('Inconsistent unified hunk size')
            continue
        if line.startswith('--- '):
            old_path = line[4:].split('\t',1)[0]
        elif line.startswith('+++ ') and old_path is not None:
            path = line[4:].split('\t',1)[0]
            path = old_path if path == '/dev/null' else path
            if path.startswith('"'):
                parsed = shlex.split(path)
                if len(parsed) != 1: raise ValueError('Unsupported quoted patch path')
                path = parsed[0]
            if path.startswith(('a/','b/')): path = path[2:]
            if source_path(path): found.add(path)
            old_path = None
    if old_left or new_left:
        raise ValueError('Truncated unified hunk')
    return sorted(found)


def select_panel(tasks, per_repo=8, seed=SEED):
    if per_repo < 1:
        raise ValueError('per_repo must be positive')
    groups = defaultdict(list)
    seen = set()
    for row in tasks:
        identifier = row['instance_id']
        if identifier in seen or not re.fullmatch(r'[A-Za-z0-9_.-]+', identifier):
            raise ValueError('Invalid or duplicate task ID')
        seen.add(identifier)
        groups[row['repo']].append(row)
    selected = []
    for repo in sorted(groups):
        ranked = sorted(groups[repo], key=lambda r: hashlib.sha256((seed+'|'+r['instance_id']).encode()).hexdigest())
        selected.extend(ranked[:per_repo])
    return selected


def project_sources(archive_path, target, *, max_bytes=MAX_PROJECT_BYTES):
    """Stream regular source files only; never extract links, Git, or tar paths.

    Use a fresh Git index containing the projection, not archived Git config or
    hooks. Bounds fail the case explicitly instead of biasing ranking by order.
    """
    target = Path(target)
    total = 0
    names = set()
    skipped = Counter()
    with tarfile.open(archive_path, mode='r|gz') as archive:
        for member in archive:
            path = safe_path(member.name)
            if not source_path(str(path)):
                continue
            if not member.isfile():
                skipped['non_regular'] += 1
                continue
            if member.size > MAX_SOURCE_BYTES:
                skipped['oversize'] += 1
                continue
            if str(path) in names:
                raise ValueError('Duplicate archive source path')
            if len(names) >= 20000 or total + member.size > max_bytes:
                raise ValueError('Source projection budget exceeded')
            data = archive.extractfile(member).read(MAX_SOURCE_BYTES+1)
            if len(data) != member.size:
                raise ValueError('Archive size mismatch')
            destination = target / str(path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            names.add(str(path))
            total += len(data)
    subprocess.run(['git','init','-q',str(target)], check=True, capture_output=True, timeout=20)
    # -f neutralizes source .gitignore rules; only selected regular files exist.
    subprocess.run(['git','-C',str(target),'add','-f','--','.'], check=True, capture_output=True, timeout=30)
    return {'source_files':len(names), 'source_bytes':total, 'skipped':dict(skipped)}, names


def aggregate(rows):
    eligible = [r for r in rows if r['status'] != 'no_supported_source_label']
    methods = {}
    for method in ('plain','lexical'):
        methods[method] = {
            'macro_file_recall': statistics.mean(r.get('methods',{}).get(method,{}).get('recall',0) for r in eligible) if eligible else None,
            'all_files_hit_rate': statistics.mean(r.get('methods',{}).get(method,{}).get('all_expected_retrieved',False) for r in eligible) if eligible else None,
            'incomplete_scans': sum(r.get('methods',{}).get(method,{}).get('scan_incomplete',False) for r in eligible),
            'mean_query_seconds_completed': statistics.mean(r['methods'][method]['elapsed_seconds'] for r in eligible if 'methods' in r) if any('methods' in r for r in eligible) else None,
        }
    deltas = [r['methods']['lexical']['recall'] - r['methods']['plain']['recall'] for r in eligible if 'methods' in r]
    return {'selected':len(rows),'eligible':len(eligible),'completed':sum('methods' in r for r in rows),
            'errors':sum(r['status']=='error' for r in rows),
            'no_supported_source_label':len(rows)-len(eligible),
            'recall_wins':sum(d>0 for d in deltas),'recall_losses':sum(d<0 for d in deltas),
            'recall_ties':sum(d==0 for d in deltas), 'by_method':methods}


def run(data, output, *, per_repo=8):
    data, output = Path(data), Path(output)
    manifest = (data/'tasks.jsonl').read_bytes()
    tasks = [json.loads(line) for line in manifest.splitlines() if line.strip()]
    panel = select_panel(tasks, per_repo)
    rows = []
    report = {'scope':'Source-file localization on public development snapshots; not repair accuracy or leaderboard score.',
              'source_scope':'Regular supported archive source files projected into a new Git index; original tracked-file parity unverified.',
              'selection_seed':SEED,'per_repo':per_repo,'manifest_sha256':hashlib.sha256(manifest).hexdigest(),
              'query':'First 20000 characters of problem_statement only; hints and patch/test text excluded.',
              'label':'Distinct supported destination paths in developer patch; absent paths count as misses.',
              'control':'Alphabetical matching-file order, not interactive grep; all other retrieval budgets identical.',
              'top_k':6,'model_runs':0,'rows':rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    for index, task in enumerate(panel):
        started = time.monotonic()
        row = {'task_id_sha256':hashlib.sha256(task['instance_id'].encode()).hexdigest(), 'repo':task['repo']}
        try:
            expected = patch_paths(task['patch'])
            row['expected_files'] = len(expected)
            if not expected:
                row['status'] = 'no_supported_source_label'
            else:
                with tempfile.TemporaryDirectory(prefix='gemma-source-projection-') as folder:
                    projection, names = project_sources(data/'snapshots'/(task['instance_id']+'.tgz'), folder)
                    row.update(projection)
                    row['expected_files_absent_from_projection'] = len(set(expected)-names)
                    case = {'repo_root':folder,'query':task['problem_statement'][:20000], 'expected_paths':expected}
                    # Preserve alternating order across cases, rather than
                    # restarting compare_methods' parity for every single case.
                    from scripts.evaluate_retrieval import evaluate
                    order = ('plain','lexical') if index % 2 == 0 else ('lexical','plain')
                    row['methods'] = {m:evaluate([case],top_k=6,ranking=m)['rows'][0] for m in order}
                    row['status'] = 'completed'
        except Exception as exc:
            row['status'] = 'error'
            row['error_type'] = type(exc).__name__  # No issue or patch data in output.
        row['total_seconds'] = time.monotonic()-started
        rows.append(row)
        report['aggregate'] = aggregate(rows)
        output.write_text(json.dumps(report,indent=2)+'\n')
        print('RETRIEVAL_SNAPSHOT_PROGRESS',json.dumps({'finished':len(rows),'planned':len(panel),'status':row['status']}),flush=True)
    report['by_repo'] = {repo:aggregate([r for r in rows if r['repo']==repo]) for repo in sorted({r['repo'] for r in rows})}
    output.write_text(json.dumps(report,indent=2)+'\n')
    print('RETRIEVAL_SNAPSHOT_COMPLETE',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data'); parser.add_argument('output'); parser.add_argument('--per-repo',type=int,default=8)
    args = parser.parse_args()
    run(args.data,args.output,per_repo=args.per_repo)
