"""Read own V23 traces and export behavior counts, never command or test text."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

EDIT = re.compile(r'\b(?:sed\s+-i|perl\s+-[pi]|apply_patch)\b|write_text\(|write_bytes\(')
TEST = re.compile(r'\b(?:pytest|unittest|tox|nox)\b')


def audit_trajectories(root, expected):
    root = Path(root)
    rows = []
    for arm, records in expected.items():
        for prior in records:
            task = prior['task_id']
            paths = [p for p in root.rglob('trace_' + task + '.json') if arm in p.parts]
            hashes = {hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
            row = {'arm': arm, 'task_id': task, 'prior_resolved': prior['resolved'],
                   'patch_chars': prior['patch_chars'], 'recorded_tool_calls': prior['tool_calls'],
                   'recorded_seconds': prior['duration_seconds']}
            if len(hashes) != 1:
                rows.append(dict(row, status='missing_or_ambiguous_trace', candidate_count=len(paths)))
                continue
            trace = json.loads(paths[0].read_text())
            calls = [c for step in trace.get('steps', []) for c in step.get('tool_calls', [])]
            functions = Counter(c.get('function_name', 'unknown') for c in calls)
            edits, tests, repeats, seen = [], [], 0, set()
            for index, call in enumerate(calls, 1):
                function = call.get('function_name', 'unknown')
                arguments = call.get('arguments') or {}
                if not isinstance(arguments, dict):
                    arguments = {}
                command = arguments.get('command', '')
                if not isinstance(command, str):
                    command = ''
                if function in ('edit_file', 'write_file') or (function == 'run_command' and EDIT.search(command)):
                    edits.append(index)
                if function == 'run_command' and TEST.search(command):
                    tests.append(index)
                if function not in ('get_status', 'submit_patch'):
                    signature = hashlib.sha256(json.dumps([function, arguments], sort_keys=True).encode()).hexdigest()
                    repeats += signature in seen
                    seen.add(signature)
            rows.append(dict(row, status='observed', trace_sha256=next(iter(hashes)),
                             observed_tool_calls=len(calls), tool_functions=dict(functions),
                             first_edit_call=edits[0] if edits else None,
                             edit_calls=len(edits), first_test_call=tests[0] if tests else None,
                             test_calls=len(tests), repeated_identical_nonstatus_calls=repeats,
                             submit_calls=functions['submit_patch'], status_calls=functions['get_status']))
    result = {'rows': rows, 'scope': 'Own V23 trace structure and regex-based behavior counts. Regex counts are lower bounds, not proof of useful tests or edits. No commands, code, model text, private tests or reference patches exported.'}
    for arm in expected:
        observed = [r for r in rows if r['arm'] == arm and r['status'] == 'observed']
        result.setdefault('by_arm', {})[arm] = {
            'traces_observed': len(observed),
            'no_edit_detected': sum(r['first_edit_call'] is None for r in observed),
            'no_test_detected': sum(r['first_test_call'] is None for r in observed),
            'no_explicit_submit': sum(r['submit_calls'] == 0 for r in observed),
            'first_edit_after_call_16': sum(r['first_edit_call'] is not None and r['first_edit_call'] > 16 for r in observed),
            'identical_nonstatus_repeats': sum(r['repeated_identical_nonstatus_calls'] for r in observed),
        }
    return result
