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

import base64, zlib
FROZEN_BUNDLES = json.loads(zlib.decompress(base64.b64decode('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')))
receipt = check_inputs('/kaggle/input', FROZEN_BUNDLES)
Path('/kaggle/working/repair-input-preflight.json').write_text(json.dumps(receipt, indent=2)+'\n')
print('REPAIR_INPUT_PREFLIGHT_COMPLETE', json.dumps(receipt), flush=True)
if receipt['status'] != 'passed': raise RuntimeError('Repair inputs incomplete; do not launch GPU run')
