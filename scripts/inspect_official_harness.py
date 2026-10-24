"""Inspect attached official wheel sources on CPU without installing or loading models."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile


def inspect_wheelhouse(wheelhouse, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    records = []
    wanted = ('/evaluate.py', '/models.py', '/config.py', '/harness/verification.py')
    for wheel in sorted(Path(wheelhouse).glob('swegemma*.whl')):
        with zipfile.ZipFile(wheel) as archive:
            for name in archive.namelist():
                if not name.startswith('swegemma/') or not name.endswith(wanted):
                    continue
                payload = archive.read(name)
                text = payload.decode()
                tree = ast.parse(text)
                selected = []
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if any(w in node.name for w in ('verif', 'test', 'patch')):
                            selected.append(ast.get_source_segment(text, node))
                    elif isinstance(node, ast.ClassDef):
                        if any(w in node.name for w in ('Result', 'Config')):
                            selected.append(ast.get_source_segment(text, node))
                        else:
                            for method in node.body:
                                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
                                    w in method.name for w in ('evaluate_task', 'verif', 'test', 'patch')):
                                    selected.append(ast.get_source_segment(text, method))
                record = {'wheel': wheel.name, 'member': name,
                          'sha256': hashlib.sha256(payload).hexdigest(),
                          'characters': len(text), 'selected_sections': len(selected)}
                records.append(record)
                # Private local inspection only; no task labels or reference patches read.
                (output / name.replace('/', '__')).write_text(text)
                print('HARNESS_MEMBER', json.dumps(record), flush=True)
                for section in selected:
                    print('HARNESS_SECTION', name, '\n' + section, flush=True)
    if not records:
        raise ValueError('Official swegemma wheel source not found')
    (output / 'manifest.json').write_text(json.dumps(records, indent=2))
    print('HARNESS_INSPECTION_COMPLETE', len(records), flush=True)
    return records
