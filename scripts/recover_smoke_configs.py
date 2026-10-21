"""Recover measured configs from notebook literals without executing notebook code."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

from scripts.audit_notebook_backup import audit


NAMES = {'MODEL_NAME', 'instruction', 'recovery_instruction', 'hygiene_instruction', 'smoke_agent'}


def literal(node, values):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name) and node.id in values:
        return values[node.id]
    if isinstance(node, ast.List):
        return [literal(item, values) for item in node.elts]
    if isinstance(node, ast.Dict) and all(key is not None for key in node.keys):
        return {literal(key, values): literal(value, values) for key, value in zip(node.keys, node.values)}
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = literal(node.left, values), literal(node.right, values)
        if isinstance(left, str) and isinstance(right, str):
            return left + right
    raise ValueError('Unsupported expression: notebook recovery never executes calls or code')


def recover(path):
    path = Path(path)
    saved = audit(path)
    notebook = json.loads(path.read_bytes())
    values, cells = {}, {}
    for index, cell in enumerate(notebook['cells']):
        if cell['cell_type'] != 'code':
            continue
        for node in ast.parse(''.join(cell.get('source', []))).body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name) or target.id not in NAMES:
                continue
            if target.id in values:
                raise ValueError(f'Ambiguous assignment: {target.id}')
            values[target.id] = literal(node.value, values)
            cells[target.id] = index
    if NAMES != values.keys():
        raise ValueError(f'Missing literal assignments: {NAMES - values.keys()}')
    recovered = {}
    for name, instruction_name, marker in (
        ('minimal_baseline', 'instruction', 'SMOKE_RESULT'),
        ('checkpoint_recovery', 'recovery_instruction', 'RECOVERY_RESULT'),
        ('checkpoint_recovery_with_hygiene_gate', 'hygiene_instruction', 'HYGIENE_RESULT'),
    ):
        config = dict(values['smoke_agent'], instruction=values[instruction_name])
        # Match json.dumps used by the original notebook, including no final newline.
        encoded = json.dumps(config, indent=2).encode('utf-8')
        digest = hashlib.sha256(encoded).hexdigest()
        if digest != saved['results'][marker]['config_sha256']:
            raise ValueError(f'Recovered config differs from measured hash: {name}')
        recovered[name] = {'config': config, 'sha256': digest, 'bytes': encoded}
    return saved, cells, recovered


def export(path, destination):
    saved, cells, recovered = recover(path)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    manifest = {'notebook_sha256': saved['sha256'],
                'recovery_method': 'restricted_literal_AST_no_cell_execution',
                'assignment_cells_zero_based': cells, 'configs': {}}
    for name, item in recovered.items():
        filename = name + '.json'
        (destination / filename).write_bytes(item['bytes'])
        manifest['configs'][name] = {'file': filename, 'sha256': item['sha256']}
    (destination / 'manifest.json').write_bytes((json.dumps(manifest, indent=2) + '\n').encode('utf-8'))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        report = export(args.notebook, args.output)
    else:
        saved, cells, recovered = recover(args.notebook)
        report = {'notebook_sha256': saved['sha256'], 'configs': {name: item['sha256'] for name, item in recovered.items()}}
    print(json.dumps(report, indent=2))
