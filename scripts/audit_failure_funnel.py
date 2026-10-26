"""Conservative failure indicators from private ATIF traces; export scalars only.

These are observations, not root-cause diagnoses. Tool calls are intentions;
only explicit replies establish errors/no-ops. Missing traces remain in the
planned denominator. Raw arguments, messages, observations and hashes of private
content never enter the exported report.
"""
from collections import Counter
import json
from pathlib import Path
import re

from scripts.audit_confirmation_trajectories import EDIT, TEST

KNOWN_TOOLS = frozenset(('run_command', 'read_file', 'edit_file', 'write_file',
    'get_status', 'submit_patch', 'run_skill_script', 'search_code',
    'get_code_graph', 'get_embeddings', 'get_skill', 'list_skills'))
EDIT_TOOLS = frozenset(('edit_file', 'write_file'))
SIGNALS = {
    'dependency_error_observed': r'ModuleNotFoundError|No module named|ImportError|DistributionNotFound',
    'context_limit_observed': r'context_length_exceeded|maximum context length|context window.{0,30}exceed',
    'timeout_observed': r'TimeoutError|timed out|time budget.{0,30}(?:exceed|exhaust)',
    'assertion_failure_observed': r'AssertionError|(?:^|\n)FAILED\s',
}


def _arguments(call):
    args = call.get('arguments')
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except (ValueError, TypeError):
            return None
    return args if isinstance(args, dict) else None


def _reply(step):
    observation = step.get('observation')
    content = observation.get('content') if isinstance(observation, dict) else None
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except ValueError:
            parsed = None
        return parsed if isinstance(parsed, dict) else None, content
    return (content, json.dumps(content)) if isinstance(content, dict) else (None, '')


def summarize(trace):
    steps = trace.get('steps')
    if not isinstance(steps, list):
        raise ValueError('Trace needs a steps list')
    counts = Counter()
    flags = {name: False for name in SIGNALS}
    seen = set()
    first_edit = None
    total_calls = 0
    for step in steps:
        calls = step.get('tool_calls') or []
        reply, observation = _reply(step)
        for name, pattern in SIGNALS.items():
            flags[name] |= bool(re.search(pattern, observation, re.I))
        # A shared observation for parallel calls cannot identify which failed.
        if len(calls) > 1 and observation:
            counts['ambiguous_multi_call_observations'] += 1
        for call in calls:
            total_calls += 1
            name = call.get('function_name')
            safe_name = name if name in KNOWN_TOOLS else 'other'
            counts['calls_' + safe_name] += 1
            args = _arguments(call)
            if args is None:
                counts['unavailable_or_malformed_argument_objects'] += 1
            else:
                # Equality stays private; no content fingerprints are exported.
                signature = json.dumps([name, args], sort_keys=True, separators=(',', ':'))
                if name not in ('get_status', 'submit_patch'):
                    counts['repeated_identical_nonstatus_calls'] += signature in seen
                    seen.add(signature)
                command = args.get('command', '')
                if not isinstance(command, str):
                    command = ''
                edit_intent = name in EDIT_TOOLS or (name == 'run_command' and EDIT.search(command))
                if edit_intent:
                    counts['edit_intent_calls'] += 1
                    first_edit = first_edit or total_calls
                if name == 'run_command' and TEST.search(command):
                    counts['test_command_intent_calls'] += 1
            if len(calls) != 1 or not isinstance(reply, dict):
                continue
            counts['unambiguous_structured_replies'] += 1
            if reply.get('status') in ('error', 'failed'):
                counts['explicit_tool_errors'] += 1
                if name in EDIT_TOOLS:
                    counts['explicit_edit_errors'] += 1
            if name in EDIT_TOOLS and (reply.get('changed') is False or reply.get('applied') is False):
                counts['explicit_edit_not_applied'] += 1
            if name == 'submit_patch' and reply.get('status') in ('ok', 'success'):
                counts['successful_submit_replies'] += 1
    return {'trace_observed': True, 'observed_tool_calls': total_calls,
            'first_edit_intent_call': first_edit, 'counts': dict(sorted(counts.items())),
            'indicators': dict(flags, no_edit_intent_observed=first_edit is None,
                late_edit_intent=first_edit is not None and first_edit > 16,
                no_test_command_observed=not counts['test_command_intent_calls'],
                repeated_nonstatus_calls_observed=counts['repeated_identical_nonstatus_calls'] > 0,
                repeated_successful_submit_observed=counts['successful_submit_replies'] > 1,
                explicit_edit_failure_observed=bool(counts['explicit_edit_errors'] or counts['explicit_edit_not_applied']))}


def audit(root, outcomes):
    root = Path(root)
    rows = []
    seen = set()
    for arm, records in outcomes.items():
        for prior in records:
            task = prior['task_id']
            if (arm, task) in seen:
                raise ValueError('Duplicate planned actor')
            seen.add((arm, task))
            paths = [p for p in root.rglob('trace_' + task + '.json') if arm in p.parts]
            row = {'arm': arm, 'task_id': task, 'resolved': prior.get('resolved'),
                   'patch_nonempty': prior.get('patch_chars', 0) > 0,
                   'duration_seconds': prior.get('duration_seconds'),
                   'trace_observed': False, 'trace_status': 'missing_or_ambiguous'}
            if len(paths) == 1:
                try:
                    row.update(summarize(json.loads(paths[0].read_text())), trace_status='observed')
                except (ValueError, TypeError, KeyError, OSError):
                    row['trace_status'] = 'unreadable_or_invalid'
            rows.append(row)
    groups = {}
    for arm in outcomes:
        group = [r for r in rows if r['arm'] == arm]
        observed = [r for r in group if r['trace_observed']]
        associations = {}
        for name in sorted({k for r in observed for k in r['indicators']}):
            associations[name] = {}
            for state in (True, False):
                subset = [r for r in observed if r['indicators'][name] == state]
                associations[name]['present' if state else 'absent'] = {
                    'actors': len(subset), 'resolved': sum(r['resolved'] is True for r in subset),
                    'unknown_outcomes': sum(r['resolved'] is None for r in subset),
                    'nonempty_patches': sum(r['patch_nonempty'] for r in subset)}
        groups[arm] = {'planned': len(group), 'traces_observed': len(observed),
            'missing_or_invalid_traces': len(group)-len(observed),
            'resolved': sum(r['resolved'] is True for r in group),
            'nonempty_patches': sum(r['patch_nonempty'] for r in group),
            'call_counts': dict(sum((Counter(r['counts']) for r in observed), Counter())),
            'associations': associations}
    return {'schema_version': 1, 'rows': rows, 'by_arm': groups,
        'scope': 'Private development trace indicators, not causal failure classifications or a leaderboard score.',
        'limitations': ['Edit/test calls indicate intent, not changed bytes or useful tests.',
            'Parallel replies are not attributed to individual calls.',
            'Unreported durations, malformed JSON and missing traces remain unknown; wasted time is not inferred.',
            'Localization and patch semantics require independent evidence; absence of an edit does not identify their cause.']}
