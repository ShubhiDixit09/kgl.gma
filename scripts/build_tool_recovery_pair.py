"""Freeze a prompt-only test of bounded recovery from malformed edit calls.

No harness/parser changes. Both arms retain the same model, tools and generation
limits. The control is the already prepared concise 31B policy, not a newly
rewritten baseline. This builder makes no performance claim.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTROL_SHA256 = '2fe28be523d3ce03b0457cc6a68f9c2776017c8ffa747d8aba2c886d345ea3b8'
RECOVERY = '''

Use native tool calls, not tool-shaped text in fenced code blocks.
If edit_file rejects a call because required arguments are missing or malformed,
read the target again and retry once with a shorter exact old_string that avoids
docstrings and backticks. If that also fails, do not repeat the same call. Switch
to run_command with a short targeted Python replacement that asserts the old
text occurs exactly once before writing. Inspect the diff after that fallback.
Tool argument errors are not evidence that the source-code hypothesis is wrong.
Keep the original behavioral fix and test expectations unchanged while changing
only the editing method.'''


def build(output):
    source = ROOT / 'experiments/concise-policy-pair-v1/concise'
    raw = (source / 'agent.yaml').read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTROL_SHA256:
        raise ValueError('Concise control identity changed')
    control = json.loads(raw)
    candidate = dict(control, instruction=control['instruction'] + RECOVERY)
    assert {k:v for k,v in control.items() if k != 'instruction'} == {
        k:v for k,v in candidate.items() if k != 'instruction'}
    assert control['model'] == 'gemma-4-31b-it-qat-w4a16-ct'
    assert control['generate_content_config']['thinking_config']['include_thoughts'] is True
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    limits = (source / 'eval_config.yaml').read_bytes()
    arms = {}
    for label, payload in [('concise', raw),
                           ('concise_recovery', json.dumps(candidate,indent=2).encode())]:
        folder = output / label
        folder.mkdir()
        (folder / 'agent.yaml').write_bytes(payload)
        (folder / 'eval_config.yaml').write_bytes(limits)
        arms[label] = {'agent_sha256':hashlib.sha256(payload).hexdigest(),
                       'eval_sha256':hashlib.sha256(limits).hexdigest(),
                       'instruction_characters':len(json.loads(payload)['instruction'])}
    manifest = {'status':'prepared_not_runtime_tested', 'arms':arms,
        'changed_factor':'Additional bounded edit-call recovery instructions only',
        'environment':'subprocess_source_layout_v3_actor_and_scorer',
        'task_ids':['fastapi_14266','fastapi_11194','rich_3063','rich_3905','requests_7205','requests_6757'],
        'uncalibrated_task_ids':['fastapi_14266','requests_6757'],
        'fixed':['31B base','five built-in tools','seed 17','temperature 0.2',
                 '8192 output tokens','2048 thinking tokens','thought summaries enabled',
                 '5 minutes','40 tool calls','60 turns','90-second actor commands','300-second local verification'],
        'acceptance':'Compare resolved tasks and total cost, with all six retained. Count rejected calls, repeated calls and source edits from traces; reduced retries alone is not a repair gain. Repeat and evaluate on untouched repositories before promotion.',
        'scope':'Inspected development tasks only. Parser failure is externally reported, not established as the cause of our current failures. No external prompt or code copied.',
        'sources':['https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747168',
                   'https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250',
                   'https://mini-swe-agent.com/latest/advanced/v2_migration/']}
    (output / 'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    print(json.dumps(build(ROOT / 'experiments/tool-recovery-pair-v1'),indent=2))
