"""Audit frozen v3 checkpoints and report paired results, including missing rows.

No extraction or recorded-command execution. A verified ZIP proves copied bytes,
not correctness of its scorer or the semantic validity of an agent's patch.
"""
import argparse
import ast
import base64
import gzip
from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PACK = '74107389402d7aaacb683233e57e77de1944bcfc11e541ccfd7ca19c68ab7af3'
ARMS = ('measured_hygiene_three_tools', 'tools_only_guarded_five_tools')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def paired_summary(tasks, arms):
    """Unknown outcomes remain in denominator and widen the possible difference."""
    index = {arm: {row['task_id']: row for row in arms[arm]} for arm in ARMS}
    counts, bounds = {}, {}
    for arm in ARMS:
        resolved = sum(row.get('resolved') is True for row in arms[arm])
        failures = sum(row.get('resolved') is False for row in arms[arm])
        unknown = len(tasks) - resolved - failures
        counts[arm] = {'resolved': resolved, 'graded_failures': failures,
                      'unknown_or_missing': unknown, 'planned': len(tasks)}
        bounds[arm] = (resolved / len(tasks), (resolved + unknown) / len(tasks))
    wins = losses = ties = 0
    for task in tasks:
        a, b = (index[arm].get(task, {}).get('resolved') for arm in ARMS)
        if type(a) is not bool or type(b) is not bool:
            continue
        wins += b and not a
        losses += a and not b
        ties += a == b
    discordant = wins + losses
    pvalue = min(1.0, 2 * sum(math.comb(discordant, i)
                  for i in range(min(wins, losses) + 1)) / 2**discordant)
    low = bounds[ARMS[1]][0] - bounds[ARMS[0]][1]
    high = bounds[ARMS[1]][1] - bounds[ARMS[0]][0]
    return {'counts': counts, 'guarded_minus_baseline_resolution_bounds': [low, high],
            'fully_observed_pair_count': wins + losses + ties,
            'guarded_only_wins': wins, 'baseline_only_wins': losses, 'graded_ties': ties,
            'diagnostic_exact_paired_two_sided_p': pvalue,
            'inference_limit': 'Six public training tasks, fixed arm order and seed. Errors/missing outcomes stay unknown; paired p-value uses only graded pairs and is descriptive.'}


def audit(path):
    path = Path(path)
    protocol = json.loads((ROOT / 'experiments/frozen-guarded-tools-suite-v3.json').read_bytes())
    tasks = protocol['task_ids']
    if not tasks or len(tasks) != len(set(tasks)):
        raise ValueError('Invalid frozen task IDs')
    file_hash = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(65536):
            file_hash.update(chunk)
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive member')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):
            raise ValueError('Unsafe archive member')
        if sum(x.file_size for x in archive.infolist()) > 513 * 1024**2:
            raise ValueError('Oversized archive')
        inventory = json.loads(archive.read('SNAPSHOT.json'))['files']
        if set(names) != set(inventory) | {'SNAPSHOT.json'}:
            raise ValueError('Snapshot inventory mismatch')
        for name, expected in inventory.items():
            observed, size = hashlib.sha256(), 0
            with archive.open(name) as stream:
                while chunk := stream.read(65536):
                    observed.update(chunk); size += len(chunk)
            if observed.hexdigest() != expected['sha256'] or size != expected['bytes']:
                raise ValueError(f'Snapshot payload mismatch: {name}')
        source = json.loads(archive.read('embedded-sources.json'))
        if source['pack_sha256'] != EXPECTED_PACK:
            raise ValueError('Unexpected source pack')
        notebook = json.loads((ROOT / 'notebooks/frozen-guarded-tools-v3-2026-10-24.ipynb').read_bytes())
        first = next(c for c in notebook['cells'] if c['cell_type'] == 'code')
        tree = ast.parse(''.join(first['source']))
        packed_call = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                           and any(isinstance(t, ast.Name) and t.id == 'packed' for t in n.targets))
        packed = base64.b64decode(''.join(ast.literal_eval(packed_call.args[0].args[0])), validate=True)
        if digest(packed) != EXPECTED_PACK:
            raise ValueError('Committed notebook pack changed')
        embedded = json.loads(gzip.decompress(packed))
        expected_sources = {name: digest(base64.b64decode(value, validate=True))
                            for name, value in embedded.items()}
        if source['files'] != expected_sources:
            raise ValueError('Embedded source inventory changed')
        for name, sha in expected_sources.items():
            if digest(archive.read('project/' + name)) != sha:
                raise ValueError('Extracted embedded source changed: ' + name)
        run = json.loads(archive.read('run-manifest.json'))
        recorded_protocol = run['protocol']
        if recorded_protocol['name'] != protocol['name'] or recorded_protocol['task_ids'] != tasks:
            raise ValueError('Run task protocol changed')
        if recorded_protocol['arm_order'] != list(ARMS):
            raise ValueError('Run arm order changed')
        if recorded_protocol['per_task_limits'] != protocol['per_task_limits']:
            raise ValueError('Run budget changed')
        arms, traces = {}, []
        for arm in ARMS:
            expected_agent = protocol['candidate_arms'][arm]['agent_sha256']
            if recorded_protocol['arms'][arm]['agent_sha256'] != expected_agent:
                raise ValueError('Run policy binding changed')
            if digest(archive.read(f'artifacts/{arm}/agent.yaml')) != expected_agent:
                raise ValueError('Agent identity mismatch')
            budget = json.loads(archive.read(f'artifacts/{arm}/eval_config.yaml'))['evaluation']
            limits = protocol['per_task_limits']
            expected_budget = {k: limits[k] for k in ('max_time_minutes', 'max_tool_calls', 'max_turns')}
            expected_budget['timeout_seconds'] = limits['command_timeout_seconds']
            if budget != expected_budget:
                raise ValueError('Agent budget mismatch')
            journal_name = f'artifacts/suite-{arm}.jsonl'
            rows = []
            if journal_name in names:
                journal = [json.loads(line) for line in archive.read(journal_name).decode().splitlines()]
                if not journal or journal[0].get('event') != 'run_started' or journal[0]['task_ids'] != tasks or journal[0]['agent_config_sha256'] != expected_agent:
                    raise ValueError('Journal header mismatch')
                if any(row.get('event') != 'task_finished' for row in journal[1:]):
                    raise ValueError('Unexpected journal event')
                rows = journal[1:]
                if [row['task_id'] for row in rows] != tasks[:len(rows)]:
                    raise ValueError('Journal order/duplicate task mismatch')
            for row in rows:
                if row.get('resolved') is not None and type(row['resolved']) is not bool:
                    raise ValueError('Resolution must be bool or null')
                if row.get('execution_status') not in ('completed', 'evaluation_error'):
                    raise ValueError('Unexpected execution status')
                if row['execution_status'] == 'evaluation_error' and row.get('resolved') is not None:
                    raise ValueError('Evaluation error cannot claim a graded result')
                if row['execution_status'] == 'completed':
                    patch = archive.read(f"artifacts/results/{arm}/patches/{row['task_id']}.patch")
                    if digest(patch) != row['patch_sha256'] or len(patch.decode()) != row['patch_chars']:
                        raise ValueError('Patch differs from journal')
                name = f"artifacts/results/{arm}/traces/trace_{row['task_id']}.json"
                if name in names:
                    trace = json.loads(archive.read(name))
                    calls = [call for step in trace['steps'] for call in step.get('tool_calls', [])]
                    commands = [call.get('arguments', {}).get('command') for call in calls
                                if call.get('function_name') == 'run_command']
                    commands = [c for c in commands if isinstance(c, str)]
                    edits = [i for i, call in enumerate(calls, 1)
                             if call.get('function_name') in ('edit_file', 'write_file')]
                    traces.append({'arm': arm, 'task_id': row['task_id'],
                        'raw_trace_call_count': len(calls), 'reported_tool_calls': row.get('tool_calls'),
                        'function_counts': dict(Counter(c.get('function_name') for c in calls)),
                        'first_declared_file_edit_attempt_call': edits[0] if edits else None,
                        'repeated_exact_shell_command_count': len(commands) - len(set(commands)),
                        'limits': 'Edit attempts need not succeed. Shell edits are not classified. Repeated commands can be valid. Raw calls include status/submit.'})
            arms[arm] = rows
    return {'archive_sha256': file_hash.hexdigest(), 'files_verified': len(inventory),
            'run_status': run['status'], 'source_pack_sha256': source['pack_sha256'],
            'complete_task_accounting': all(len(rows) == len(tasks) for rows in arms.values()),
            'comparison': paired_summary(tasks, arms), 'arms': arms, 'traces': traces,
            'scope': 'Artifact integrity and recorded public-training outcomes; no hidden score or semantic proof.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    print(json.dumps(audit(parser.parse_args().archive), indent=2))
