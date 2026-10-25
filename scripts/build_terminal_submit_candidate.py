"""Freeze a one-factor terminal-submit candidate from the 512-token baseline.

This produces a candidate, not an asserted improvement or a competition submission.
"""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'experiments/thinking-budget-pair-v1/thinking_512'
TARGET = ROOT / 'experiments/terminal-submit-v1'
APPENDIX = ('\nAfter submit_patch returns status ok, stop calling tools and give a brief final '
            'response. If it returns an error, diagnose that error, repair if needed, '
            'and submit again. Do not repeat a successful submit_patch call.')


def build(target=TARGET):
    target = Path(target)
    baseline = json.loads((BASE / 'agent.yaml').read_text())
    candidate = {**baseline, 'instruction': baseline['instruction'] + APPENDIX}
    if candidate['instruction'][:-len(APPENDIX)] != baseline['instruction']:
        raise AssertionError('Baseline changed')
    target.mkdir(parents=True, exist_ok=True)
    (target / 'agent.yaml').write_text(json.dumps(candidate, indent=2) + '\n')
    (target / 'eval_config.yaml').write_bytes((BASE / 'eval_config.yaml').read_bytes())
    return candidate


if __name__ == '__main__':
    build()
    print(TARGET)
