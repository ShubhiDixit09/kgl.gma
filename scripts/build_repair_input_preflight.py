"""Emit a standalone CPU script from the exact frozen comparison manifest."""
import base64
import hashlib
import json
from pathlib import Path
import zlib

from scripts.build_evidence_led_notebook import assignment

ROOT = Path(__file__).resolve().parents[1]


def build():
    frozen = ROOT / 'notebooks/retrieval-skill-pair-v1-2026-10-26.py'
    manifest = assignment(frozen.read_text(), 'BUNDLE_MANIFEST')
    payload = base64.b64encode(zlib.compress(json.dumps(manifest, sort_keys=True).encode(), 9)).decode()
    source = (ROOT / 'scripts/check_repair_inputs.py').read_text()
    source += '\nimport base64, zlib\n'
    source += f'FROZEN_BUNDLES = json.loads(zlib.decompress(base64.b64decode({payload!r})))\n'
    source += "receipt = check_inputs('/kaggle/input', FROZEN_BUNDLES)\n"
    source += "Path('/kaggle/working/repair-input-preflight.json').write_text(json.dumps(receipt, indent=2)+'\\n')\n"
    source += "print('REPAIR_INPUT_PREFLIGHT_COMPLETE', json.dumps(receipt), flush=True)\n"
    source += "if receipt['status'] != 'passed': raise RuntimeError('Repair inputs incomplete; do not launch GPU run')\n"
    compile(source, '<repair-input-preflight>', 'exec')
    target = ROOT / 'notebooks/repair-input-preflight-2026-10-27.py'
    target.write_text(source)
    # A file import avoids the unreliable browser text-entry path. This is a
    # source artifact only; importing it must not be reported as execution.
    notebook = {'nbformat': 4, 'nbformat_minor': 5,
                'metadata': {'kernelspec': {'display_name': 'Python 3',
                                           'language': 'python', 'name': 'python3'},
                             'language_info': {'name': 'python'},
                             'preflight_source_sha256': hashlib.sha256(source.encode()).hexdigest()},
                'cells': [{'id': 'repair-input-check', 'cell_type': 'code',
                           'metadata': {}, 'source': source.splitlines(keepends=True),
                           'execution_count': None, 'outputs': []}]}
    target.with_suffix('.ipynb').write_text(json.dumps(notebook, indent=2)+'\n')
    receipt = {'status': 'built_not_run', 'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
               'source_bytes': len(source.encode()), 'accelerator': 'None', 'gemma_inference_requests': 0,
               'comparison_source_sha256': hashlib.sha256(frozen.read_bytes()).hexdigest()}
    target.with_suffix('.source.json').write_text(json.dumps(receipt, indent=2)+'\n')
    return receipt


if __name__ == '__main__':
    print(json.dumps(build(), indent=2))
