"""Verify the pilot checkpoint and summarize edits without extracting files."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]
TEST_COMMAND = re.compile(r'\b(pytest|unittest|tox|nox)\b')
SYNTAX_COMMAND = re.compile(r'\bpy_compile\b')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def audit(path):
    protocol = json.loads((ROOT / 'experiments/tool-interface-pilot-v1.json').read_bytes())
    expected_pack = json.loads((ROOT / 'results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json').read_bytes())['embedded_source_pack_sha256']
    path = Path(path)
    archive_hash = sha256(path.read_bytes())
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive members')
        if any(PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or '\\' in name for name in names):
            raise ValueError('Unsafe archive member name')
        if sum(info.file_size for info in archive.infolist()) > 513 * 1024**2:
            raise ValueError('Oversized experiment archive')
        inventory = json.loads(archive.read('SNAPSHOT.json'))['files']
        if set(names) != set(inventory) | {'SNAPSHOT.json'}:
            raise ValueError('Snapshot inventory mismatch')
        for name, item in inventory.items():
            content = archive.read(name)
            if len(content) != item['bytes'] or sha256(content) != item['sha256']:
                raise ValueError(f'Snapshot payload mismatch: {name}')

        source = json.loads(archive.read('embedded-sources.json'))
        if source['pack_sha256'] != expected_pack:
            raise ValueError('Unexpected source pack')
        run = json.loads(archive.read('run-manifest.json'))
        if run['protocol'] != protocol:
            raise ValueError('Run protocol differs from frozen pilot')

        rows = []
        for arm in protocol['arm_order']:
            expected_agent = protocol['arms'][arm]['agent_sha256']
            if sha256(archive.read(f'artifacts/{arm}/agent.yaml')) != expected_agent:
                raise ValueError(f'Unexpected {arm} policy')
            journal_name = f'artifacts/suite-{arm}.jsonl'
            if journal_name not in names:
                continue
            journal = [json.loads(line) for line in archive.read(journal_name).decode().splitlines()]
            if not journal or journal[0]['task_ids'] != protocol['task_ids'] or journal[0]['agent_config_sha256'] != expected_agent:
                raise ValueError(f'Unexpected {arm} journal header')
            finished = [item for item in journal[1:] if item.get('event') == 'task_finished']
            if [item['task_id'] for item in finished] != protocol['task_ids'][:len(finished)]:
                raise ValueError(f'{arm} task order differs')
            for item in finished:
                task = item['task_id']
                observation = {'arm':arm, 'task_id':task, 'resolved':item.get('resolved'),
                               'execution_status':item.get('execution_status'),
                               'patch_chars':item.get('patch_chars'),
                               'changed_paths':item.get('changed_paths'),
                               'reported_tool_calls':item.get('tool_calls')}
                if item.get('execution_status') == 'completed':
                    patch = archive.read(f'artifacts/results/{arm}/patches/{task}.patch')
                    if sha256(patch) != item['patch_sha256']:
                        raise ValueError(f'{arm}/{task} patch differs from journal')
                    observation['patch_sha256'] = sha256(patch)
                    trace_name = f'artifacts/results/{arm}/traces/trace_{task}.json'
                    if trace_name in names:
                        trace = json.loads(archive.read(trace_name))
                        calls = [call for step in trace['steps'] for call in step.get('tool_calls', [])]
                        functions = Counter(call.get('function_name') for call in calls)
                        commands = [str(call.get('arguments', {}).get('command', '')) for call in calls
                                    if call.get('function_name') == 'run_command']
                        observation.update(trace_tool_calls=len(calls),
                            tool_functions=dict(functions),
                            existing_test_commands=sum(bool(TEST_COMMAND.search(command)) for command in commands),
                            syntax_check_commands=sum(bool(SYNTAX_COMMAND.search(command)) for command in commands))
                rows.append(observation)
    expected_pairs = [(arm, task) for arm in protocol['arm_order'] for task in protocol['task_ids']]
    return {'archive_sha256':archive_hash, 'files_verified':len(inventory),
            'run_status':run['status'], 'complete_task_accounting':
            [(row['arm'], row['task_id']) for row in rows] == expected_pairs,
            'rows':rows, 'scope':'Archived public-training observations; trace counts are descriptive, not a leaderboard score'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive), indent=2))
