"""Check an exported notebook against source and a captured JSON artifact.

This checks consistency, not authenticity: obtain all exports from the same
authenticated saved version. It does not establish repair accuracy.
"""
import argparse
import hashlib
import json
from pathlib import Path


def joined(value):
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return ''.join(value)
    if isinstance(value, str):
        return value
    raise ValueError('Notebook source/output must be text or a list of text')


def verify(notebook, expected_source, artifact, marker):
    if not isinstance(marker, str) or not marker or '\n' in marker:
        raise ValueError('Expected one nonempty marker line prefix')
    if not expected_source.strip():
        raise ValueError('Expected source must not be empty')
    cells = [c for c in notebook['cells'] if c.get('cell_type') == 'code']
    # Require exactly one cell, matching the standalone diagnostic convention.
    if len(cells) != 1:
        raise ValueError('Expected exactly one saved code cell')
    cell = cells[0]
    source = joined(cell.get('source', ''))
    if source != expected_source:
        raise ValueError('Saved source differs from expected source (or is empty)')
    streams = []
    errors = []
    for output in cell.get('outputs', []):
        if output.get('output_type') == 'stream' and output.get('name') == 'stdout':
            streams.append(joined(output['text']))
        if output.get('output_type') == 'error':
            errors.append(output.get('ename', 'unknown'))
    receipts = []
    for line in ''.join(streams).splitlines():
        if line.startswith(marker + ' '):
            receipts.append(json.loads(line[len(marker) + 1:]))
    if len(receipts) != 1 or not isinstance(receipts[0], dict):
        raise ValueError('Expected exactly one application JSON receipt in stdout')
    if not isinstance(artifact, dict) or artifact != receipts[0]:
        raise ValueError('Output artifact disagrees with application stdout')
    # A blocked diagnostic can execute correctly and raise intentionally. Keep
    # that distinction explicit; never promote it to passed inputs.
    checks = artifact.get('checks', [])
    required = {'python', 'competition', 'official_wheelhouse', '31b_model',
                'frozen_compatibility_wheels', 'acquired_test_wheels'}
    complete = (isinstance(checks, list) and len(checks) == len(required)
                and all(isinstance(c, dict) and c.get('passed') is True for c in checks)
                and {c.get('check') for c in checks} == required)
    return {'saved_source_matches': True,
            'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
            'application_receipt_matches_artifact': True,
            'execution_errors': errors,
            'input_preflight_passed': marker == 'REPAIR_INPUT_PREFLIGHT_COMPLETE'
                and artifact.get('status') == 'passed' and complete and not errors
                and artifact.get('model_loaded') is False
                and type(artifact.get('gemma_inference_requests')) is int
                and artifact['gemma_inference_requests'] == 0,
            'authenticated_version': False,
            'scope': 'Export consistency only; authenticate the saved version separately. Not a repair score.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('expected_source', type=Path)
    parser.add_argument('artifact', type=Path)
    parser.add_argument('--marker', required=True)
    args = parser.parse_args()
    report = verify(json.loads(args.notebook.read_text()),
                    args.expected_source.read_bytes().decode('utf-8'),
                    json.loads(args.artifact.read_text()), args.marker)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
