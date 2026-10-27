"""Read-only CPU preflight for the frozen Kaggle repair comparison.

Checks attachments before SDK installation or model loading. It does not open
issue text, patches, tests or repository snapshots, and never repairs an input.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys


TASKS_SHA256 = 'e4b3fd60f69dbc2b9213e54eeb9636db78aefe92c1d06269d73d9f5f8f3c8ad6'
MODEL = 'gemma-4-31b-it-qat-w4a16-ct'
MODEL_CONFIG_SHA256 = 'b100d85e571c25b688e82919d819253063a1defb0e6cee3b9b1c1fbad99bd0c2'


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def child(root, name):
    """Manifest filenames must stay under the declared attachment."""
    part = PurePosixPath(name)
    if not name or part.is_absolute() or '..' in part.parts or '\\' in name:
        raise ValueError('Unsafe artifact path in input manifest')
    target = root / part
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError('Artifact resolves outside input attachment')
    return target


def check_inputs(input_root, bundle_manifest, *, python_version=None):
    root = Path(input_root)
    checks = []

    def check(name, operation):
        try:
            detail = operation()
            checks.append({'check': name, 'passed': True, 'detail': detail})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            checks.append({'check': name, 'passed': False,
                           'error_type': type(exc).__name__, 'message': str(exc)[:400]})

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def python_check():
        version = tuple(python_version or sys.version_info[:2])
        require(version == (3, 12), 'Use Python 3.12 for pinned official binary wheels')
        return {'major_minor': list(version)}

    def data_check():
        data = root / 'competitions/gemma-4-developer-agent'
        require(digest(data / 'tasks.jsonl') == TASKS_SHA256, 'Task manifest differs from frozen panel input')
        require((data / 'snapshots').is_dir(), 'Competition snapshots input missing')
        require((data / 'wheels').is_dir(), 'Competition test wheels input missing')
        return {'manifest_sha256': TASKS_SHA256, 'snapshot_contents_read': False}

    def wheels_check():
        folder = root / 'datasets/metric/gemma-4-developer-agent-wheelhouse'
        # Presence is a mount check, not a substitute for the pinned SDK receipt.
        prefixes = ('adk_submission-', 'swegemma-', 'adk_eval_core-', 'vllm-', 'torch-')
        names = [p.name for p in folder.glob('*.whl')]
        missing = [p for p in prefixes if not any(n.startswith(p) for n in names)]
        require(not missing, 'Official wheelhouse missing required wheel prefixes: ' + ', '.join(missing))
        return {'wheel_count': len(names), 'scope': 'presence only; SDK identity checked by runtime qualification'}

    def model_check():
        folder = root / 'models/google/gemma-4/other' / MODEL / '2'
        require(digest(folder / 'config.json') == MODEL_CONFIG_SHA256, '31B config differs from pinned model')
        index = json.loads((folder / 'model.safetensors.index.json').read_text())
        shards = sorted(set(index['weight_map'].values()))
        require(bool(shards), 'Model shard index is empty')
        missing = [n for n in shards if not child(folder, n).is_file() or child(folder, n).stat().st_size == 0]
        require(not missing, 'Model shards missing: ' + ', '.join(missing[:3]))
        return {'model': MODEL, 'config_sha256': MODEL_CONFIG_SHA256,
                'shards_present': len(shards), 'weight_bytes_hashed': False}

    supplemental = root / 'notebooks/shubhidixit06/gemma-isolated-environment-calibration'

    def bundles_check():
        folder = supplemental / 'hash-locked-compatibility-repair/bundles'
        count = 0
        groups = bundle_manifest['groups']
        require(bool(groups), 'Frozen compatibility manifest has no groups')
        for group in groups:
            group_root = child(folder, group['group'])
            for artifact in group['wheels']:
                path = child(group_root, artifact['filename'])
                require(path.stat().st_size == artifact['bytes'] and digest(path) == artifact['sha256'],
                        'Frozen compatibility wheel missing or changed: ' + artifact['filename'])
                count += 1
        return {'wheels_hashed': count, 'frozen_manifest_sha256': hashlib.sha256(
            json.dumps(bundle_manifest, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}

    def extras_check():
        folder = supplemental / 'calibration-additional-wheels'
        manifest = json.loads((folder / 'manifest.json').read_text())
        profiles = manifest['profiles']
        require(any(p['profile'] == 'rich-test' for p in profiles), 'Acquisition output lacks rich-test profile')
        count = 0
        for profile in profiles:
            profile_root = child(folder, profile['profile'])
            for artifact in profile['wheels']:
                path = child(profile_root, artifact['filename'])
                require(path.stat().st_size == artifact['bytes'] and digest(path) == artifact['sha256'],
                        'Acquired wheel disagrees with its manifest: ' + artifact['filename'])
                count += 1
        require(count > 0, 'Acquisition output contains no wheels')
        return {'wheels_hashed': count, 'manifest_sha256': digest(folder / 'manifest.json'),
                'scope': 'Internal consistency only; manifest identity is recorded, not independently authenticated'}

    for name, operation in [('python', python_check), ('competition', data_check),
                            ('official_wheelhouse', wheels_check), ('31b_model', model_check),
                            ('frozen_compatibility_wheels', bundles_check), ('acquired_test_wheels', extras_check)]:
        check(name, operation)
    return {'status': 'passed' if all(c['passed'] for c in checks) else 'blocked',
            'checks': checks, 'gemma_inference_requests': 0, 'model_loaded': False,
            'scope': 'CPU attachment and artifact checks only; not SDK execution, calibration, GPU quota or repair accuracy.'}
