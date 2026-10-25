"""Summarize private coding-agent traces without exporting task content.

Run on the private Kaggle output archive. Only scalar counts leave that
environment; never export issue text, commands, model messages, or patches.
"""

from collections import Counter
import json
from pathlib import Path
import statistics


def summarize_trace(trace):
    steps = trace['steps']
    if not isinstance(steps, list):
        raise ValueError('Invalid trace steps')
    calls = []
    agent_turns = []
    submit_statuses = Counter()
    submit_observation_keys = Counter()
    submit_streak = max_submit_streak = 0
    submit_patch_sizes = []
    for step in steps:
        if step.get('source') == 'agent':
            agent_turns.append(step)
        turn_calls = step.get('tool_calls') or []
        calls.extend(turn_calls)
        if any(c.get('function_name') == 'submit_patch' for c in turn_calls):
            submit_streak += 1
            max_submit_streak = max(max_submit_streak, submit_streak)
            observation = step.get('observation') or {}
            content = observation.get('content') if isinstance(observation, dict) else None
            try:
                reply = json.loads(content) if isinstance(content, str) else content
            except (ValueError, TypeError):
                reply = None
            if isinstance(reply, dict):
                submit_statuses[str(reply.get('status', 'missing'))] += 1
                submit_observation_keys.update(reply.keys())
                if type(reply.get('patch_size')) is int:
                    submit_patch_sizes.append(reply['patch_size'])
            else:
                submit_statuses['non_dict_or_unavailable'] += 1
        elif step.get('source') == 'agent':
            submit_streak = 0
    metrics = trace.get('final_metrics') or {}
    tool_names = Counter(c.get('function_name', 'unknown') for c in calls)
    call_names = [c.get('function_name', 'unknown') for c in calls]
    first_submit = call_names.index('submit_patch') if 'submit_patch' in call_names else None
    calls_after_first_submit = call_names[first_submit + 1:] if first_submit is not None else []
    message_lengths = [len(s.get('message') or '') for s in agent_turns]
    per_turn = [s.get('metrics') or {} for s in agent_turns]
    return {
        'agent_turns': len(agent_turns),
        'tool_calls': len(calls),
        'tool_names': dict(sorted(tool_names.items())),
        'prompt_tokens': metrics.get('total_prompt_tokens'),
        'completion_tokens': metrics.get('total_completion_tokens'),
        'max_prompt_tokens_per_turn': max((m.get('prompt_tokens') or 0 for m in per_turn), default=0),
        'max_completion_tokens_per_turn': max((m.get('completion_tokens') or 0 for m in per_turn), default=0),
        'long_agent_messages_over_1000_chars': sum(n > 1000 for n in message_lengths),
        'max_agent_message_chars': max(message_lengths, default=0),
        'submit_statuses': dict(sorted(submit_statuses.items())),
        'submit_observation_keys': dict(sorted(submit_observation_keys.items())),
        'max_consecutive_submit_turns': max_submit_streak,
        'first_submit_call_index': first_submit + 1 if first_submit is not None else None,
        'edit_file_calls_after_first_submit': calls_after_first_submit.count('edit_file'),
        'run_command_calls_after_first_submit': calls_after_first_submit.count('run_command'),
        'distinct_submit_patch_sizes': len(set(submit_patch_sizes)),
    }


def audit(root, outcomes):
    root = Path(root)
    rows = []
    for arm, records in outcomes.items():
        for record in records:
            task = record['task_id']
            paths = [p for p in root.rglob('trace_' + task + '.json') if arm in p.parts]
            if len(paths) != 1:
                raise ValueError(f'Expected exactly one private trace for {arm}/{task}; found {len(paths)}')
            row = summarize_trace(json.loads(paths[0].read_text()))
            rows.append({'arm': arm, 'task_id': task, 'resolved': record['resolved'],
                         'patch_chars': record['patch_chars'],
                         'duration_seconds': record['duration_seconds'], **row})
    by_arm = {}
    for arm in outcomes:
        group = [r for r in rows if r['arm'] == arm]
        by_arm[arm] = {
            'tasks': len(group),
            'total_prompt_tokens': sum(r['prompt_tokens'] or 0 for r in group),
            'total_completion_tokens': sum(r['completion_tokens'] or 0 for r in group),
            'median_completion_tokens': statistics.median(r['completion_tokens'] or 0 for r in group),
            'long_message_turns': sum(r['long_agent_messages_over_1000_chars'] for r in group),
            'no_edit_file_call': sum(not r['tool_names'].get('edit_file') for r in group),
            'no_edit_file_call_and_empty_patch': sum(r['patch_chars'] == 0 and not r['tool_names'].get('edit_file') for r in group),
        }
    return {'rows': rows, 'by_arm': by_arm,
            'scope': 'Own development traces, scalar efficiency audit. A long message or absent edit is not proof of the underlying failure cause. No model text, commands, issue content, test content, or patch content exported.'}
