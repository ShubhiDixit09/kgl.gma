"""CPU schema/discovery check; does not load model weights or prove runtime validity."""
import hashlib
import json
from pathlib import Path


def validate_pair(payloads, output):
    from adk_submission import validate_directory
    from adk_submission.discovery import discover_declared_models
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    report = {'status': 'schema_and_model_discovery_only', 'arms': {}, 'attached_configs': []}
    for name, files in payloads.items():
        folder = output / name
        folder.mkdir()
        for path, text in files.items():
            if path not in ('agent.yaml', 'eval_config.yaml'):
                raise ValueError('Unexpected payload file')
            (folder / path).write_text(text)
        try:
            validate_directory(folder)
            models = sorted(discover_declared_models(folder))
            if models != ['gemma-4-31b-it-qat-w4a16-ct']:
                raise ValueError('Unexpected declared models')
            report['arms'][name] = {'validated': True, 'declared_models': models,
                'agent_sha256': hashlib.sha256((folder / 'agent.yaml').read_bytes()).hexdigest()}
        except Exception as exc:
            report['arms'][name] = {'validated': False, 'error_type': type(exc).__name__, 'error': str(exc)[:500]}
    # Read config metadata only; no weights or task answers are accessed here.
    for path in sorted(Path('/kaggle/input').rglob('config.json')):
        if 'gemma' not in str(path).lower():
            continue
        data = json.loads(path.read_text())
        text = data.get('text_config', {})
        report['attached_configs'].append({'path': str(path),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'architectures': data.get('architectures'), 'model_type': data.get('model_type'),
            'text_model_type': text.get('model_type'), 'text_architectures': text.get('architectures'),
            'quant_method': data.get('quantization_config', {}).get('quant_method')})
    (output / 'validation.json').write_text(json.dumps(report, indent=2))
    print('CANDIDATE_VALIDATION', json.dumps(report), flush=True)
    return report
