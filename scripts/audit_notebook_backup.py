"""Audit an exported notebook without executing cells or printing their contents."""
import argparse
import hashlib
import json
from pathlib import Path


def audit(path):
    data = Path(path).read_bytes()
    notebook = json.loads(data)
    outputs = []
    for cell in notebook['cells']:
        for output in cell.get('outputs', []):
            text = output.get('text', output.get('data', {}).get('text/plain', []))
            outputs.append(''.join(text) if isinstance(text, list) else text)
    joined = '\n'.join(outputs)
    results = {}
    for marker in ('SMOKE_RESULT', 'RECOVERY_RESULT', 'HYGIENE_RESULT'):
        start = joined.find(marker + ' {')
        if start < 0:
            raise ValueError(f'Missing saved result: {marker}')
        results[marker], _ = json.JSONDecoder().raw_decode(joined[start + len(marker) + 1:])
    return {
        'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
        'cells': len(notebook['cells']),
        'cells_with_outputs': sum(bool(c.get('outputs')) for c in notebook['cells']),
        'results': results,
        'limits': 'Cell outputs preserved; this does not prove remote working-directory files were saved.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.notebook), indent=2))
