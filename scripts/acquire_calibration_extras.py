"""Acquire public test/runtime wheels for the offline calibration variant.

Run only in the network-enabled acquisition notebook, without competition data.
No reference patches or protected tests are used to select these dependencies.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PROFILES = {
    'requests-legacy': ['pytest==6.2.5', 'pytest-cov==4.1.0', 'certifi',
                        'charset-normalizer<4', 'idna<4', 'urllib3<1.27',
                        'PySocks', 'trustme', 'setuptools', 'wheel'],
    'requests-modern': ['pytest==8.3.4', 'pytest-cov==4.1.0', 'certifi',
                        'charset-normalizer<4', 'idna<4', 'urllib3<3',
                        'PySocks', 'trustme', 'setuptools', 'wheel'],
    'rich-test': ['pytest==7.4.4', 'pytest-cov==3.0.0', 'attrs==21.4.0',
                  'markdown-it-py>=2.2.0', 'pygments>=2.13,<3',
                  'typing-extensions>=4,<5'],
}


def acquire_extras(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    report = {'python': sys.version, 'profiles': [],
              'scope': 'Public wheel acquisition for explicit offline test profiles; not calibration.'}
    for name, requirements in PROFILES.items():
        directory = destination / name
        directory.mkdir()
        command = [sys.executable, '-m', 'pip', '--isolated', 'download', '--no-input',
                   '--only-binary=:all:', '--python-version', '3.12',
                   '--implementation', 'cp', '--abi', 'cp312',
                   '--platform', 'manylinux2014_x86_64', '--platform', 'manylinux_2_28_x86_64',
                   '--index-url', 'https://pypi.org/simple', '--dest', str(directory), *requirements]
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        (destination / (name + '-private-download.log')).write_text(result.stdout + '\n' + result.stderr)
        if result.returncode:
            raise RuntimeError('Extra wheel acquisition failed: ' + name)
        row = {'profile': name, 'requirements': requirements, 'wheels': [
            {'filename': p.name, 'bytes': p.stat().st_size,
             'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(directory.glob('*.whl'))]}
        report['profiles'].append(row)
        print('CALIBRATION_EXTRAS', json.dumps(row), flush=True)
    (destination / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
