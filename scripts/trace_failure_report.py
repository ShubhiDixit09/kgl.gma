"""Read a verified screening backup and summarize agent behavior without extraction."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import zipfile

from scripts.audit_screening_backup import audit


TASKS = ('fastapi_13713', 'fastapi_15785', 'rich_3894',
         'rich_3130', 'requests_7433', 'httpx_3672')
ARMS = ('baseline', 'qualified_evidence')
EDIT = re.compile(r'\b(sed\s+-i|python\s+-c|perl\s+-|apply_patch|cat\s+<<|tee\s+|>\s*[^/])')
TEST = re.compile(r'\b(pytest|unittest|tox|nox)\b')


def report(path):
    verified = audit(path)
    rows = {(arm, row['task_id']): row
            for arm in ARMS for row in verified['arms'][arm]['rows']}
    details = []
    with zipfile.ZipFile(path) as archive:
        for arm in ARMS:
            for task in TASKS:
                name = f'artifacts/results/{arm}/traces/trace_{task}.json'
                trace = json.loads(archive.read(name))
                calls = [call for step in trace['steps']
                         for call in step.get('tool_calls', [])]
                commands = [call.get('arguments', {}).get('command', '')
                            for call in calls if call.get('function_name') == 'run_command']
                details.append({
                    'arm': arm, 'task_id': task,
                    'resolved': rows[arm, task].get('resolved'),
                    'patch_chars': rows[arm, task].get('patch_chars'),
                    'changed_paths': rows[arm, task].get('changed_paths'),
                    'reported_tool_calls': rows[arm, task].get('tool_calls'),
                    'trace_tool_calls': len(calls),
                    'tool_functions': dict(Counter(call.get('function_name') for call in calls)),
                    'submit_calls': sum(call.get('function_name') == 'submit_patch' for call in calls),
                    'status_calls': sum(call.get('function_name') == 'get_status' for call in calls),
                    'edit_command_count_lower_bound': sum(bool(EDIT.search(cmd)) for cmd in commands),
                    'test_command_count_lower_bound': sum(bool(TEST.search(cmd)) for cmd in commands),
                    'last_commands': commands[-5:],
                    'final_metrics': trace.get('final_metrics', {}),
                })
    return {'archive_sha256': verified['archive_sha256'],
            'scope': 'Trace observations; command regexes are lower bounds, not diagnoses',
            'tasks': details}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.archive), indent=2))
