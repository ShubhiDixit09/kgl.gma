"""Create an exact model-only 12B/31B baseline pair, without loading weights.

Use after scorer calibration. Official validation, model config inspection and
serving checks are still required on Kaggle; these are not measured results.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(output):
    source = ROOT / 'data/pilots/tool-interface-v1/tools_only'
    original = (source / 'agent.yaml').read_bytes()
    expected = '638c30e6ccab275d5bc6185b92e48680118460b5e1fb821b0c6f73c6a117305a'
    if hashlib.sha256(original).hexdigest() != expected:
        raise ValueError('Guarded policy baseline changed')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    hashes = {}
    configs = []
    for size in ('12b', '31b'):
        folder = output / size
        folder.mkdir()
        config = json.loads(original)
        config['model'] = f'gemma-4-{size}-it-qat-w4a16-ct'
        content = json.dumps(config, indent=2).encode()
        if size == '12b' and content != original:
            raise ValueError('Baseline serialization changed')
        (folder / 'agent.yaml').write_bytes(content)
        (folder / 'eval_config.yaml').write_bytes((source / 'eval_config.yaml').read_bytes())
        hashes[size] = {'agent_sha256': hashlib.sha256(content).hexdigest(), 'model': config['model']}
        configs.append(config)
    a, b = ({k:v for k,v in c.items() if k != 'model'} for c in configs)
    if a != b:
        raise ValueError('Unexpected non-model difference')
    report = {'status':'prepared_not_officially_validated_or_executed',
              'source_agent_sha256':expected, 'arms':hashes,
              'per_task_limits': {'max_time_minutes':5,'max_tool_calls':40,'max_turns':60,'timeout_seconds':90},
              'requirements': ['Reference controls in the same environment',
                  'Inspect each attached model config; do not reuse the 12B architecture override blindly',
                  'Official model discovery/validation; record package and hardware identities',
                  'Keep task selection, actor policy, seed and total budget fixed',
                  'Fresh-repository repeated evaluation before claiming transfer'],
              'scope':'Model comparison preparation only. No runtime or repair gain established.'}
    (output / 'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    print(json.dumps(build(parser.parse_args().output),indent=2))
