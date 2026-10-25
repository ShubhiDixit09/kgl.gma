"""Convert this project's frozen four-code-cell experiment to executable Python.

Never execute serialized notebook JSON as Python. This exporter removes the sole
IPython-only top-level await and emits a source digest for browser readback.
"""
import ast
import hashlib
import json
from pathlib import Path


def convert(notebook):
    if notebook.get('nbformat') != 4:
        raise ValueError('Expected nbformat 4')
    cells = [''.join(c['source']) if isinstance(c['source'], list) else c['source']
             for c in notebook['cells'] if c['cell_type'] == 'code']
    if len(cells) != 4:
        raise ValueError('Expected four frozen experiment code cells')
    entry = 'probe_report=await run_probe(DATA,RUN_ROOT,agents,PROTOCOL,EXPOSED)'
    if cells[-1].strip() != entry:
        raise ValueError('Unexpected experiment entrypoint')
    cells[-1] = 'import asyncio\nprobe_report = asyncio.run(run_probe(DATA,RUN_ROOT,agents,PROTOCOL,EXPOSED))\n'
    source = '\n\n'.join(cells)
    compile(source, '<kaggle-experiment>', 'exec')
    tree = ast.parse(source)
    if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Dict):
        raise ValueError('Serialized notebook is not executable experiment source')
    return source


def build(path):
    path = Path(path)
    source = convert(json.loads(path.read_text()))
    target = path.with_suffix('.py')
    target.write_text(source)
    receipt = {'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
               'source_bytes': len(source.encode()), 'kernel_type': 'script',
               'entrypoint': 'asyncio.run(run_probe(...))',
               'required_remote_check': 'Read the saved Script DOM code text and compare exact source digest before Save & Run All. A JSON object beginning with metadata/cells is invalid Python experiment source.'}
    target.with_suffix('.source.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('notebook'); args = p.parse_args()
    print(json.dumps(build(args.notebook), indent=2))
