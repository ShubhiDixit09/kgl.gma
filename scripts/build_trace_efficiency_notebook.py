"""Build a private CPU-only notebook auditing existing V23 trace scalars."""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'notebooks/confirmation-trajectory-audit-2026-10-25.ipynb'
TARGET = ROOT / 'notebooks/trace-efficiency-audit-2026-10-25.ipynb'
SCRIPT = ROOT / 'scripts/audit_trace_efficiency.py'


def build():
    old = json.loads(OLD.read_text())
    source = ''.join(old['cells'][1]['source'])
    assignments = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
                   and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                   and n.targets[0].id == 'EXPECTED']
    if len(assignments) != 1:
        raise ValueError('Expected exactly one frozen outcome binding')
    expected = ast.literal_eval(assignments[0].value)
    if set(expected) != {'verbose', 'concise'} or any(len(rows) != 24 for rows in expected.values()):
        raise ValueError('Unexpected historical panel; do not silently change denominator')
    code = SCRIPT.read_text() + '\n\nEXPECTED = ' + repr(expected) + '''
report = audit('/kaggle/input/notebooks/shubhidixit06/gemma-research-pinned-official-smoke', EXPECTED)
Path('/kaggle/working/trace-efficiency-audit.json').write_text(json.dumps(report, indent=2) + '\\n')
for row in report['rows']:
    print('TRACE_EFFICIENCY_ROW', json.dumps(row), flush=True)
print('TRACE_EFFICIENCY_COMPLETE', json.dumps(report['by_arm']), flush=True)
'''
    compile(code, str(TARGET), 'exec')
    nb = {'cells': [
        {'cell_type': 'markdown', 'metadata': {}, 'source': [
            '# Private V23 trace efficiency audit\n\n'
            'CPU-only. Audits our prior 48 trajectories and emits scalar counts only. '
            'No actor rerun, reference text, test text, model message, or patch is exported.']},
        {'cell_type': 'code', 'metadata': {}, 'source': code.splitlines(keepends=True),
         'execution_count': None, 'outputs': []}],
          'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
          'nbformat': 4, 'nbformat_minor': 5}
    TARGET.write_text(json.dumps(nb, indent=2) + '\n')
    return code


if __name__ == '__main__':
    build()
    print(TARGET)
