"""Explicit local scorer environment repair; never package with the actor.

Keeps protected tests, pytest commands, assertions and TLS validation untouched.
Requests and Rich use clean venvs; FastAPI retains the V3 host inheritance with
the missing declared test tools installed locally. This is not Docker parity.
"""
from contextvars import ContextVar
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

ACTIVE_TASK = ContextVar('calibration_active_task', default=None)
ENVIRONMENT_ID = 'subprocess_dependency_repair_v4'


def dependency_profile(task_id, data):
    repo = task_id.split('_')[0]
    declarations = []
    with tarfile.open(Path(data) / 'snapshots' / (task_id + '.tgz')) as archive:
        for member in archive.getmembers():
            name = member.name.removeprefix('./')
            if name in ('requirements-dev.txt', 'requirements-tests.txt', 'pyproject.toml', 'setup.py') and member.isfile():
                raw = archive.extractfile(member).read()
                declarations.append({'file': name, 'sha256': hashlib.sha256(raw).hexdigest(),
                                     'text': raw.decode('utf-8')})
    text = '\n'.join(row['text'] for row in declarations)
    if repo == 'requests':
        match = re.search(r'pytest-httpbin\s*==\s*(2\.[01]\.0)', text)
        if not match:
            raise ValueError('Unrecognized declared Requests fixture version: ' + task_id)
        fixture = match.group(1)
        legacy = bool(re.search(r'pytest[^\n]*<=\s*6\.2\.5', text))
        profile = 'requests-legacy' if legacy else 'requests-modern'
        requirements = ['pytest==' + ('6.2.5' if legacy else '8.3.4'),
                        'pytest-cov==4.1.0', 'pytest-httpbin==' + fixture,
                        'httpbin==0.10.0', 'Werkzeug==2.3.8', 'Flask==2.2.5',
                        'flasgger==0.9.7.1', 'certifi', 'charset-normalizer<4',
                        'idna<4', 'urllib3<1.27' if legacy else 'urllib3<3',
                        'PySocks', 'trustme', 'setuptools', 'wheel']
        # 2.0.0 -> requests-httpbin20; 2.1.0 -> requests-httpbin21.
        bundle = 'requests-httpbin' + ''.join(fixture.split('.')[:2])
        inherited = False
    elif repo == 'rich':
        profile, bundle, inherited = 'rich-test', 'fastapi-missing-modules', False
        requirements = ['pytest==7.4.4', 'pytest-cov==3.0.0', 'attrs==21.4.0',
                        'markdown-it-py>=2.2.0', 'pygments>=2.13,<3',
                        'typing-extensions>=4,<5']
    elif repo == 'fastapi':
        profile, bundle, inherited = None, 'fastapi-missing-modules', True
        requirements = ['dirty-equals==0.9.0', 'inline-snapshot>=0.21.1', 'pytest==8.3.4']
    else:
        raise ValueError('Unsupported calibration repository: ' + repo)
    return {'task_id': task_id, 'profile': profile, 'bundle': bundle,
            'system_site_packages': inherited, 'requirements': requirements,
            'declarations': [{k: v for k, v in row.items() if k != 'text'} for row in declarations]}


def install_environment(data, supplemental, output):
    from swegemma.sandbox.subprocess import SubprocessManager
    data, supplemental, output = Path(data), Path(supplemental), Path(output)
    bundles = supplemental / 'hash-locked-compatibility-repair' / 'bundles'
    extras = supplemental / 'calibration-additional-wheels'
    if not (extras / 'manifest.json').is_file():
        raise FileNotFoundError('Attach the completed acquisition notebook Version 6 output')
    extra_manifest = json.loads((extras / 'manifest.json').read_text())
    for profile in extra_manifest['profiles']:
        for artifact in profile['wheels']:
            path = extras / profile['profile'] / artifact['filename']
            if path.stat().st_size != artifact['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != artifact['sha256']:
                raise ValueError('Extra wheel integrity failure: ' + path.name)
    # Frozen smoke bundles are checked independently against the local manifest
    # by the notebook before installing this adapter.
    original_init, original_start = SubprocessManager.__init__, SubprocessManager.start
    output.mkdir(parents=True, exist_ok=True)

    def initialize(self, *args, **kwargs):
        profile = ACTIVE_TASK.get()
        if profile is None:
            raise RuntimeError('Sandbox constructed outside explicit task context')
        if len(args) > 2:
            raise RuntimeError('Unexpected positional system_site_packages argument')
        kwargs['system_site_packages'] = profile['system_site_packages']
        original_init(self, *args, **kwargs)
        self._calibration_v4_profile = dict(profile)

    def start(self):
        sandbox_id = original_start(self)
        paths = self.sandboxes[sandbox_id]
        profile = self._calibration_v4_profile
        links = [bundles / profile['bundle'], data / 'wheels',
                 Path('/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse')]
        if profile['profile']:
            links.insert(0, extras / profile['profile'])
        command = [sys.executable, '-m', 'pip', '--isolated', '--disable-pip-version-check',
                   '--python', str(paths['venv'] / 'bin/python3'), 'install', '--no-input',
                   '--no-index', '--ignore-installed']
        for directory in links:
            command += ['--find-links', str(directory)]
        command += profile['requirements']
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        name = profile['task_id'] + '-' + sandbox_id
        (output / (name + '-private-install.log')).write_text(result.stdout + '\n' + result.stderr)
        record = dict(profile, install_returncode=result.returncode,
                      sandbox_id=sandbox_id, environment=ENVIRONMENT_ID)
        (output / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
        print('CALIBRATION_ENVIRONMENT_SETUP', json.dumps({k: record[k] for k in
              ('task_id', 'profile', 'system_site_packages', 'install_returncode')}), flush=True)
        if result.returncode:
            self.stop(sandbox_id)
            raise RuntimeError('Offline dependency setup failed for ' + profile['task_id'])
        return sandbox_id

    SubprocessManager.__init__, SubprocessManager.start = initialize, start

    def restore():
        if SubprocessManager.__init__ is not initialize or SubprocessManager.start is not start:
            raise RuntimeError('Backend changed; refusing to overwrite')
        SubprocessManager.__init__, SubprocessManager.start = original_init, original_start
    return restore
