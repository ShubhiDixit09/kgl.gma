"""Check the frozen v3 notebook without GPU packages or competition data.

Compile every cell, verify its source pack, import the packaged helper modules in
an isolated interpreter, and reconstruct both frozen agents. This does not replace
the official validator, which runs in Kaggle before model startup.
"""
import argparse
import ast
import base64
import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(notebook_path):
    notebook = json.loads(Path(notebook_path).read_bytes())
    codes = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    for index, code in enumerate(codes):
        compile(code, f'cell-{index}', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    tree = ast.parse(codes[0])
    packed_call = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                       and any(isinstance(t, ast.Name) and t.id == 'packed' for t in n.targets))
    chunks = ast.literal_eval(packed_call.args[0].args[0])
    packed = base64.b64decode(''.join(chunks), validate=True)
    pack_sha = hashlib.sha256(packed).hexdigest()
    hash_check = next(n for n in tree.body if isinstance(n, ast.Assert)
                      and isinstance(n.test, ast.Compare)
                      and isinstance(n.test.left, ast.Name)
                      and n.test.left.id == 'observed_pack_hash')
    expected = ast.literal_eval(hash_check.test.comparators[0])
    if pack_sha != expected:
        raise ValueError('Embedded source pack digest mismatch')
    embedded = json.loads(gzip.decompress(packed))
    setup = next(code for code in codes if 'OFFICIAL_AGENT_VALIDATED' in code)
    setup_tree = ast.parse(setup)
    helper_imports = [n.module for n in ast.walk(setup_tree)
                      if isinstance(n, ast.ImportFrom) and n.module
                      and n.module.startswith('scripts.')]
    if 'from scripts import kaggle_smoke' in setup:
        helper_imports.append('scripts.kaggle_smoke')
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder)
        for name, value in embedded.items():
            relative = Path(name)
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Unsafe embedded source path')
            target = project / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(base64.b64decode(value, validate=True))
        command = ('import sys,importlib;sys.path.insert(0,sys.argv[1]);'
                   '[importlib.import_module(n) for n in sys.argv[2:]]')
        subprocess.run([sys.executable, '-I', '-c', command, str(project),
                        *sorted(set(helper_imports))], check=True, capture_output=True, text=True)
        # Exact baseline recovery, independent of build_pilot's imports.
        measured = project / 'experiments/measured-smoke-2026-10-21'
        manifest = json.loads((measured / 'manifest.json').read_bytes())
        entry = manifest['configs']['checkpoint_recovery_with_hygiene_gate']
        baseline = (measured / entry['file']).read_bytes()
        if hashlib.sha256(baseline).hexdigest() != entry['sha256']:
            raise ValueError('Baseline manifest mismatch')
        baseline = json.dumps(json.loads(baseline), indent=2).encode()
        guarded = (project / 'data/pilots/tool-interface-v1/tools_only/agent.yaml').read_bytes()
        protocol = json.loads((ROOT / 'experiments/frozen-guarded-tools-suite-v3.json').read_bytes())
        observed = dict(zip(protocol['candidate_arms'],
                            map(lambda b: hashlib.sha256(b).hexdigest(), (baseline, guarded))))
        for name, digest in observed.items():
            if digest != protocol['candidate_arms'][name]['agent_sha256']:
                raise ValueError(f'Frozen agent digest mismatch: {name}')
        before, after = json.loads(baseline), json.loads(guarded)
        before.pop('tools'); after.pop('tools')
        if before != after:
            raise ValueError('Frozen agents differ beyond tools')
    return {'code_cells_compiled': len(codes), 'embedded_files': len(embedded),
            'source_pack_sha256': pack_sha, 'isolated_imports': sorted(set(helper_imports)),
            'agent_sha256': observed,
            'official_validation': 'requires Kaggle wheelhouse; not performed by this check'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    print(json.dumps(check(parser.parse_args().notebook), indent=2))
