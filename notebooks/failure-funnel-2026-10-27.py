"""Private CPU audit. No model execution, task text or patches exported."""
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

EDIT = re.compile(r'\b(?:sed\s+-i|perl\s+-[pi]|apply_patch)\b|write_text\(|write_bytes\(')
TEST = re.compile(r'\b(?:pytest|unittest|tox|nox)\b')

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

EXPECTED = {'verbose': [{'task_id': 'fastapi_14356', 'resolved': False, 'patch_chars': 715, 'tool_calls': 24, 'duration_seconds': 306.800767286}, {'task_id': 'requests_7427', 'resolved': False, 'patch_chars': 0, 'tool_calls': 14, 'duration_seconds': 301.0648299950001}, {'task_id': 'rich_4076', 'resolved': False, 'patch_chars': 1412, 'tool_calls': 37, 'duration_seconds': 304.557517772}, {'task_id': 'fastapi_14372', 'resolved': True, 'patch_chars': 1352, 'tool_calls': 39, 'duration_seconds': 171.23762940400002}, {'task_id': 'requests_7328', 'resolved': False, 'patch_chars': 0, 'tool_calls': 20, 'duration_seconds': 301.1591007499999}, {'task_id': 'rich_4077', 'resolved': False, 'patch_chars': 0, 'tool_calls': 25, 'duration_seconds': 301.80002454300006}, {'task_id': 'fastapi_15588', 'resolved': False, 'patch_chars': 1356, 'tool_calls': 21, 'duration_seconds': 309.1992098130004}, {'task_id': 'requests_7502', 'resolved': True, 'patch_chars': 1410, 'tool_calls': 29, 'duration_seconds': 344.6061332710001}, {'task_id': 'rich_3675', 'resolved': False, 'patch_chars': 858, 'tool_calls': 21, 'duration_seconds': 305.04010808199973}, {'task_id': 'fastapi_15745', 'resolved': False, 'patch_chars': 0, 'tool_calls': 31, 'duration_seconds': 304.5300213690002}, {'task_id': 'requests_6589', 'resolved': False, 'patch_chars': 439, 'tool_calls': 19, 'duration_seconds': 368.0906357250001}, {'task_id': 'rich_3067', 'resolved': True, 'patch_chars': 655, 'tool_calls': 23, 'duration_seconds': 215.9428870629995}, {'task_id': 'fastapi_14794', 'resolved': True, 'patch_chars': 791, 'tool_calls': 17, 'duration_seconds': 156.19908008199945}, {'task_id': 'requests_7505', 'resolved': True, 'patch_chars': 1049, 'tool_calls': 18, 'duration_seconds': 375.81871628299996}, {'task_id': 'rich_4070', 'resolved': False, 'patch_chars': 2437, 'tool_calls': 40, 'duration_seconds': 292.81035269699987}, {'task_id': 'fastapi_14246', 'resolved': False, 'patch_chars': 982, 'tool_calls': 40, 'duration_seconds': 306.35370652599977}, {'task_id': 'requests_6644', 'resolved': True, 'patch_chars': 680, 'tool_calls': 38, 'duration_seconds': 303.00926483500007}, {'task_id': 'rich_4006', 'resolved': False, 'patch_chars': 0, 'tool_calls': 14, 'duration_seconds': 301.7917281740001}, {'task_id': 'fastapi_14361', 'resolved': True, 'patch_chars': 877, 'tool_calls': 15, 'duration_seconds': 171.63411477799946}, {'task_id': 'requests_7309', 'resolved': True, 'patch_chars': 692, 'tool_calls': 29, 'duration_seconds': 168.62597900200035}, {'task_id': 'rich_3052', 'resolved': False, 'patch_chars': 2959, 'tool_calls': 14, 'duration_seconds': 268.8047113450002}, {'task_id': 'fastapi_9753', 'resolved': True, 'patch_chars': 965, 'tool_calls': 27, 'duration_seconds': 307.5148695500002}, {'task_id': 'requests_6592', 'resolved': True, 'patch_chars': 579, 'tool_calls': 36, 'duration_seconds': 348.2786472100006}, {'task_id': 'rich_3938', 'resolved': False, 'patch_chars': 0, 'tool_calls': 34, 'duration_seconds': 301.818242929}], 'concise': [{'task_id': 'fastapi_14356', 'resolved': False, 'patch_chars': 1866, 'tool_calls': 26, 'duration_seconds': 304.62193024499993}, {'task_id': 'requests_7427', 'resolved': True, 'patch_chars': 1034, 'tool_calls': 30, 'duration_seconds': 302.9373807229995}, {'task_id': 'rich_4076', 'resolved': False, 'patch_chars': 0, 'tool_calls': 39, 'duration_seconds': 300.9452647319995}, {'task_id': 'fastapi_14372', 'resolved': False, 'patch_chars': 0, 'tool_calls': 24, 'duration_seconds': 301.4272404200001}, {'task_id': 'requests_7328', 'resolved': True, 'patch_chars': 536, 'tool_calls': 24, 'duration_seconds': 322.14143740300096}, {'task_id': 'rich_4077', 'resolved': True, 'patch_chars': 403, 'tool_calls': 39, 'duration_seconds': 270.8469865140014}, {'task_id': 'fastapi_15588', 'resolved': False, 'patch_chars': 1933, 'tool_calls': 32, 'duration_seconds': 278.5552856810009}, {'task_id': 'requests_7502', 'resolved': True, 'patch_chars': 1410, 'tool_calls': 27, 'duration_seconds': 359.4060163760005}, {'task_id': 'rich_3675', 'resolved': False, 'patch_chars': 702, 'tool_calls': 29, 'duration_seconds': 259.1185871149992}, {'task_id': 'fastapi_15745', 'resolved': False, 'patch_chars': 0, 'tool_calls': 13, 'duration_seconds': 301.6586630769998}, {'task_id': 'requests_6589', 'resolved': False, 'patch_chars': 327, 'tool_calls': 22, 'duration_seconds': 248.9549299420014}, {'task_id': 'rich_3067', 'resolved': True, 'patch_chars': 655, 'tool_calls': 11, 'duration_seconds': 303.29719253499934}, {'task_id': 'fastapi_14794', 'resolved': True, 'patch_chars': 2107, 'tool_calls': 25, 'duration_seconds': 304.63005267600056}, {'task_id': 'requests_7505', 'resolved': False, 'patch_chars': 0, 'tool_calls': 13, 'duration_seconds': 300.66678712000066}, {'task_id': 'rich_4070', 'resolved': False, 'patch_chars': 3490, 'tool_calls': 40, 'duration_seconds': 306.0597287110013}, {'task_id': 'fastapi_14246', 'resolved': False, 'patch_chars': 734, 'tool_calls': 20, 'duration_seconds': 304.5727800150016}, {'task_id': 'requests_6644', 'resolved': True, 'patch_chars': 376, 'tool_calls': 18, 'duration_seconds': 119.63323534399933}, {'task_id': 'rich_4006', 'resolved': False, 'patch_chars': 0, 'tool_calls': 6, 'duration_seconds': 300.9144175169986}, {'task_id': 'fastapi_14361', 'resolved': True, 'patch_chars': 563, 'tool_calls': 28, 'duration_seconds': 304.5399793980014}, {'task_id': 'requests_7309', 'resolved': True, 'patch_chars': 692, 'tool_calls': 22, 'duration_seconds': 138.33446109100078}, {'task_id': 'rich_3052', 'resolved': False, 'patch_chars': 3596, 'tool_calls': 14, 'duration_seconds': 303.2243036199998}, {'task_id': 'fastapi_9753', 'resolved': False, 'patch_chars': 1543, 'tool_calls': 27, 'duration_seconds': 305.6293937440005}, {'task_id': 'requests_6592', 'resolved': True, 'patch_chars': 579, 'tool_calls': 24, 'duration_seconds': 199.38636255500023}, {'task_id': 'rich_3938', 'resolved': False, 'patch_chars': 1238, 'tool_calls': 40, 'duration_seconds': 281.3346071630003}]}

report=audit('/kaggle/input/notebooks/shubhidixit06/gemma-research-pinned-official-smoke',EXPECTED)
report['outcome_environment']='subprocess_dependency_repair_v4'
report['outcome_scope']='Unchanged original V3 actor patches rescored under corrected V4 environment; no new repairs generated.'
Path('/kaggle/working/failure-funnel.json').write_text(json.dumps(report,indent=2)+'\n')
for row in report['rows']:print('FAILURE_FUNNEL_ROW',json.dumps(row),flush=True)
print('FAILURE_FUNNEL_COMPLETE',json.dumps(report['by_arm']),flush=True)
