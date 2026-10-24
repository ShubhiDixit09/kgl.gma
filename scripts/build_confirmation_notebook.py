"""Bind existing verbose/concise 31B policies to the frozen 24-task panel.

No policy is rewritten and no issue/reference text is included. This is a
prepared paired evaluation, not evidence that the concise policy generalizes.
"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def text(cell):
    source = cell['source']
    return ''.join(source) if isinstance(source, list) else source


def literal(source, name):
    matches = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
               and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
               and n.targets[0].id == name]
    if len(matches) != 1:
        raise ValueError(f'Expected one literal assignment: {name}')
    return ast.literal_eval(matches[0].value)


def replace_literal(source, name, value):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
             and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id == name]
    if len(nodes) != 1:
        raise ValueError(f'Expected one assignment: {name}')
    node = nodes[0]
    lines = source.splitlines(keepends=True)
    start, end = sum(map(len, lines[:node.lineno-1])), sum(map(len, lines[:node.end_lineno]))
    return source[:start] + name + ' = ' + repr(value) + '\n' + source[end:]


def build():
    panel_path = ROOT / 'experiments/confirmation-panel-v1/manifest.json'
    panel_raw = panel_path.read_bytes()
    panel = json.loads(panel_raw)
    if panel['status'] != 'frozen_not_evaluated' or panel['planned'] != 24:
        raise ValueError('Expected the pre-evaluation 24-task panel')
    tasks = panel['selected_task_ids']
    if len(tasks) != 24 or len(set(tasks)) != 24 or set(tasks) & set(panel['known_exposed_task_ids']):
        raise ValueError('Panel identity/exposure mismatch')
    model_nb = json.loads((ROOT / 'notebooks/model-comparison-v2-environment-v3-2026-10-24.ipynb').read_text())
    recovery_path = ROOT / 'notebooks/tool-recovery-pair-v1-2026-10-24.ipynb'
    recovery_raw = recovery_path.read_bytes()
    recovery = json.loads(recovery_raw)
    model_codes = [text(c) for c in model_nb['cells'] if c['cell_type'] == 'code']
    codes = [text(c) for c in recovery['cells'] if c['cell_type'] == 'code']
    payloads = {'verbose': literal(model_codes[2], 'PAYLOADS')['31b'],
                'concise': literal(codes[2], 'PAYLOADS')['concise']}
    expected = {'verbose':'d5eeed34526faa4dfff7d2f12fd87986f60727a738de6d50bdffc2ac1477cd6b',
                'concise':'2fe28be523d3ce03b0457cc6a68f9c2776017c8ffa747d8aba2c886d345ea3b8'}
    arms = {}
    for name, files in payloads.items():
        if hashlib.sha256(files['agent.yaml'].encode()).hexdigest() != expected[name]:
            raise ValueError('Frozen policy bytes changed')
        config = json.loads(files['agent.yaml'])
        arms[name] = {'agent_sha256':expected[name],
                      'eval_sha256':hashlib.sha256(files['eval_config.yaml'].encode()).hexdigest(),
                      'model':config['model'], 'instruction_characters':len(config['instruction'])}
    configs = [json.loads(p['agent.yaml']) for p in payloads.values()]
    if [{k:v for k,v in c.items() if k != 'instruction'} for c in configs][0] != {
            k:v for k,v in configs[1].items() if k != 'instruction'}:
        raise ValueError('Policies differ beyond instructions')
    if payloads['verbose']['eval_config.yaml'] != payloads['concise']['eval_config.yaml']:
        raise ValueError('Evaluation budgets differ')
    protocol = {
        'status':'prepared_not_runtime_tested', 'arms':arms,
        'arm_order':list(payloads), 'task_ids':tasks,
        'changed_factor':'Existing verbose versus existing concise instructions only; no new prompt tuning',
        'panel_file_sha256':hashlib.sha256(panel_raw).hexdigest(),
        'panel_metadata_sha256':panel['metadata_sha256'],
        'environment':'subprocess_source_layout_v3_actor_and_scorer',
        'fixed':['31B base','five tools','seed 17','temperature 0.2','8192 output tokens',
                 '2048 thinking tokens','thought summaries enabled','5 minutes','40 tool calls',
                 '60 turns','90-second actor commands','300-second local verification'],
        'calibration':'Run controls separately; keep all 24 tasks in the primary denominator. Report failed controls and missing outcomes explicitly.',
        'acceptance':'Compare paired resolution, empty patches and recorded costs. No tuning on this panel. Any follow-up training/evaluation must use a separate panel.',
        'limitations':'Fixed verbose-first arm order, public training tasks, only three eligible familiar repositories, incomplete historical exposure registry, one seed; no repository-transfer or hidden-score claim.',
        'parent_notebook_sha256':hashlib.sha256(recovery_raw).hexdigest(),
    }
    codes[0] = codes[0].replace('gemma-tool-recovery-v1', 'gemma-confirmation-policy-v1')
    for name, value in [('PAYLOADS', payloads), ('BASELINES', protocol), ('TASK_IDS', tasks)]:
        codes[2] = replace_literal(codes[2], name, value)
    codes[2] = codes[2].replace("'arm_order':['concise','concise_recovery']", "'arm_order':['verbose','concise']")
    codes[2] = codes[2].replace('gemma-tool-recovery-v1-latest.zip', 'gemma-confirmation-policy-v1-latest.zip')
    codes[2] = codes[2].replace('Prompt-only recovery comparison, same 31B server, fixed order and seed on inspected development tasks; no held-out claim. Two reference-failing tasks remain in the denominator.', protocol['limitations'])
    codes[3] = codes[3].replace("start_model('concise')", "start_model('verbose')")
    codes[3] = codes[3].replace('TOOL_RECOVERY_COMPARISON', 'CONFIRMATION_POLICY_COMPARISON')
    for i, source in enumerate(codes):
        compile(source, f'confirmation-cell-{i}', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    nb = {'cells':[{'cell_type':'markdown','metadata':{},'source':[
        '# Frozen 24-task verbose versus concise 31B confirmation\n\n'
        'Exact existing policies, one shared 31B server, fixed verbose-first order. '
        'Panel selected from metadata before outcome calibration; no issue text or reference '
        'patches are embedded. Keep all 24 tasks and report calibration failures. '
        'Prepared only; run after current experiment and control review. No leaderboard claim.']}]
        + [{'cell_type':'code','metadata':{},'source':s.splitlines(keepends=True),
            'execution_count':None,'outputs':[]} for s in codes],
        'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
        'nbformat':4,'nbformat_minor':5}
    path = ROOT / 'notebooks/confirmation-policy-pair-v1-2026-10-24.ipynb'
    path.write_text(json.dumps(nb,indent=2)+'\n')
    (ROOT / 'experiments/confirmation-panel-v1/policy-protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    return path, protocol


if __name__ == '__main__':
    path, protocol = build()
    print(json.dumps({'notebook':str(path),'protocol':protocol},indent=2))
