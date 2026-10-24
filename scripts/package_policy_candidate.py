"""Build a reproducible, minimal policy ZIP and an external provenance record.

Only the two declared config files enter the ZIP. This is packaging, not official
schema validation, a model run, or a competition submission.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from scripts.preflight_archive import check_archive


def build(source, output, expected_agent_sha256, expected_eval_sha256):
    source, output = Path(source), Path(output)
    payloads = {name: (source / name).read_bytes()
                for name in ('agent.yaml', 'eval_config.yaml')}
    for name, expected in [('agent.yaml', expected_agent_sha256),
                           ('eval_config.yaml', expected_eval_sha256)]:
        if hashlib.sha256(payloads[name]).hexdigest() != expected:
            raise ValueError(f'Frozen input identity changed: {name}')
    config = json.loads(payloads['agent.yaml'])
    if not isinstance(config.get('instruction'), str):
        raise ValueError('This builder requires an inline prompt')
    if not config.get('tools') or not all(isinstance(t, str) for t in config['tools']):
        raise ValueError('This builder supports only named built-in tools')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in sorted(payloads.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, payload)
    envelope = check_archive(output)
    if envelope['errors']:
        raise ValueError(envelope['errors'])
    with zipfile.ZipFile(output) as archive:
        if set(archive.namelist()) != set(payloads):
            raise ValueError('Unexpected archive contents')
        for name, payload in payloads.items():
            if archive.read(name) != payload:
                raise ValueError(f'ZIP roundtrip changed {name}')
    record = {'status': 'packaged_not_officially_validated_or_run',
              'archive': output.name, 'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
              'bytes': output.stat().st_size, 'model': config['model'],
              'files': {n: hashlib.sha256(p).hexdigest() for n,p in payloads.items()},
              'prompt': 'inline in agent.yaml', 'tools': config['tools'],
              'adapters': None, 'custom_tools_or_skills': None,
              'envelope': envelope,
              'remaining': ['Official schema/model validation in the competition environment',
                            'Serving architecture and runtime validation',
                            'Calibrated matched evaluation and untouched-repository transfer',
                            'Select and submit only after measured evidence']}
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--agent-sha256', required=True)
    parser.add_argument('--eval-sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output, args.agent_sha256, args.eval_sha256), indent=2))
