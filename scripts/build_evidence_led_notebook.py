"""Stage an unrun, one-factor policy comparison on fresh metadata-selected tasks.

This copies the pinned private comparison environment but does not run Kaggle,
open protected tests, or package calibration instrumentation with either agent.
"""
import ast
import hashlib
import json
from pathlib import Path

from scripts.build_confirmation_notebook import replace_literal, text

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'notebooks/thinking-budget-confirmation-v1-2026-10-25.ipynb'
TARGET = ROOT / 'notebooks/evidence-led-policy-pair-v1-2026-10-25.ipynb'
BASE = ROOT / 'experiments/thinking-budget-pair-v1/thinking_512'
CANDIDATE = ROOT / 'experiments/evidence-led-policy-v1'
CONFIRMATION_IDS = (
    'rich_3521', 'fastapi_14419', 'rich_3064', 'fastapi_14616',
    'rich_3454', 'fastapi_14964', 'rich_3472', 'fastapi_14791',
    'rich_3772', 'fastapi_12942', 'rich_3486', 'fastapi_14485',
)
SEED = 'gemma-evidence-led-v1-20261025'
PREFIX = 'gemma-evidence-led-v1'


def one(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f'Expected exactly one anchor: {before[:90]}')
    return source.replace(before, after)


def assignment(source, name):
    nodes = [n.value for n in ast.parse(source).body if isinstance(n, ast.Assign)
             and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id == name]
    if len(nodes) != 1:
        raise ValueError(f'Expected one literal assignment for {name}')
    return ast.literal_eval(nodes[0])


def sha(contents):
    return hashlib.sha256(contents.encode()).hexdigest()


def build(*, target=TARGET, protocol_path=None):
    target = Path(target)
    protocol_path = Path(protocol_path) if protocol_path else CANDIDATE / "build-protocol.json"
    notebook = json.loads(SOURCE.read_text())
    codes = [text(c) for c in notebook['cells'] if c['cell_type'] == 'code']
    if len(codes) != 4:
        raise ValueError('Pinned experiment layout changed')
    old = assignment(codes[2], 'EXPOSED')
    if len(old) != 41 or len(set(old)) != 41 or set(old) & set(CONFIRMATION_IDS):
        raise ValueError('Old exposure registry or confirmation panel changed')
    exposed = sorted(set(old) | set(CONFIRMATION_IDS))
    if len(exposed) != 53:
        raise ValueError('Expected 53 known exposed task IDs')

    payloads = {}
    arms = {}
    for arm, folder in [('baseline', BASE), ('candidate', CANDIDATE)]:
        agent = (folder / 'agent.yaml').read_text()
        eval_config = (folder / 'eval_config.yaml').read_text()
        payloads[arm] = {'agent.yaml': agent, 'eval_config.yaml': eval_config}
        arms[arm] = {'agent_sha256': sha(agent), 'eval_sha256': sha(eval_config)}
    baseline, candidate = (json.loads(payloads[a]['agent.yaml']) for a in payloads)
    if {k: v for k, v in baseline.items() if k != 'instruction'} != {
            k: v for k, v in candidate.items() if k != 'instruction'}:
        raise ValueError('This is not an instruction-only contrast')
    if payloads['baseline']['eval_config.yaml'] != payloads['candidate']['eval_config.yaml']:
        raise ValueError('Agent evaluation caps differ')
    assert baseline['model'] == 'gemma-4-31b-it-qat-w4a16-ct'
    assert baseline['generate_content_config']['thinking_config']['thinking_budget'] == 512
    protocol = {
        'status': 'staged_not_run', 'model': baseline['model'],
        'changed_factor': 'instruction only; both arms have thinking_budget=512',
        'arms': arms, 'selection_seed': SEED, 'planned_tasks': 8,
        'prior_exposures_excluded': len(exposed),
        'tasks_manifest_sha256': 'e4b3fd60f69dbc2b9213e54eeb9636db78aefe92c1d06269d73d9f5f8f3c8ad6',
        'wire_mapping_verified': True,
        'calibration': 'Empty and reference before actors; preserve all tasks, errors, and failed controls.',
        'metrics': ['paired all-task resolution', 'calibrated-subset resolution',
                    'empty patches', 'recorded tool calls', 'wall time'],
        'scope': 'Eight new public development tasks from FastAPI/Rich, metadata-only selection. No hidden-score, pretraining-clean, or repository-transfer claim.',
        'promotion': 'Eight-task screening cannot establish promotion. A promising gain triggers a separate larger independent confirmation; no leaderboard submission from this staging.',
    }
    codes[0] = one(codes[0], 'gemma-thinking-confirmation-v1-', PREFIX + '-')
    c = codes[2]
    c = one(c, "count=12, seed='gemma-thinking-confirmation-v1-20261025'",
            f'count=8, seed={SEED!r}')
    c = one(c, 'Twelve public development tasks in two familiar repositories',
            'Eight public development tasks in two familiar repositories')
    c = one(c, 'Exploratory one-factor development comparison, four public tasks, one seed',
            'Exploratory one-factor development comparison, eight public tasks, one seed')
    c = one(c, "start_model('thinking_2048')", "start_model('baseline')")
    c = one(c, "('thinking_2048', 'thinking_512') if index % 2 == 0 else ('thinking_512', 'thinking_2048')",
            "('baseline', 'candidate') if index % 2 == 0 else ('candidate', 'baseline')")
    c = one(c, "for arm in ('thinking_2048', 'thinking_512')", "for arm in ('baseline', 'candidate')")
    c = one(c, 'gemma-thinking-confirmation-v1-latest.zip', PREFIX + '-latest.zip')
    for name, value in [('PAYLOADS', payloads), ('PROTOCOL', protocol), ('EXPOSED', exposed)]:
        c = replace_literal(c, name, value)
    codes[2] = c
    for i, code in enumerate(codes):
        compile(code, f'evidence-led-cell-{i}', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    notebook['cells'] = [
        {'cell_type': 'markdown', 'metadata': {}, 'source': [
            '# Private evidence-led policy pair (staged, unrun)\n\n'
            'Eight new metadata-selected tasks, 53 known exposures excluded. '
            'Same pinned model, tool set, limits and environment. Only instruction differs. '
            'All control failures and actor outcomes remain in the primary denominator. '
            'No leaderboard submission or hidden-score inference.']},
        *[{'cell_type': 'code', 'metadata': {}, 'source': code.splitlines(keepends=True),
           'execution_count': None, 'outputs': []} for code in codes],
    ]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(notebook, indent=2) + '\n')
    protocol['notebook_sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_text(json.dumps(protocol, indent=2) + '\n')
    return protocol


if __name__ == '__main__':
    print(json.dumps(build(), indent=2))
