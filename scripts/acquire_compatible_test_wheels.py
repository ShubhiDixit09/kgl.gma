"""Rebuild the validated local smoke bundle from a frozen hash manifest.

Downloads from PyPI and builds unmodified Flasgger source in a separate venv.
Nothing is installed into the host. No task, test or reference patch is read.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import venv


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def acquire(manifest, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    log_index = 0

    def execute(arguments, *, env=None):
        nonlocal log_index
        log_index += 1
        result = subprocess.run(arguments, capture_output=True, text=True, env=env, timeout=240)
        (output/f'private-command-{log_index:02d}.log').write_text(result.stdout+'\n'+result.stderr)
        if result.returncode:
            raise RuntimeError(f'Acquisition step {log_index} failed; inspect private log')

    pip = [sys.executable,'-m','pip','--isolated','--disable-pip-version-check']
    source = output/'source'; source.mkdir()
    execute(pip+['download','--no-input','--no-deps','--index-url','https://pypi.org/simple',
                 '--dest',str(source),'flasgger==0.9.7.1'])
    archive = source/'flasgger-0.9.7.1.tar.gz'
    build = manifest['built_wheel']
    if digest(archive) != build['sdist_sha256']:
        raise ValueError('Flasgger source hash does not match frozen manifest')
    build_env = output/'build-env'
    venv.EnvBuilder(with_pip=False,system_site_packages=False).create(build_env)
    interpreter = build_env/'bin/python3'
    build_requirements = [f'{name}=={version}' for name,version in build['build_tools'].items()]
    execute(pip+['--python',str(interpreter),'install','--no-input','--index-url',
                 'https://pypi.org/simple',*build_requirements])
    wheels = output/'built'; wheels.mkdir()
    clean = dict(os.environ, SOURCE_DATE_EPOCH=str(build['SOURCE_DATE_EPOCH']))
    execute(pip+['--python',str(interpreter),'wheel','--no-deps','--no-build-isolation',
                 '--wheel-dir',str(wheels),str(archive)],env=clean)
    wheel = wheels/'flasgger-0.9.7.1-py2.py3-none-any.whl'
    if digest(wheel) != build['wheel_sha256']:
        raise ValueError('Built wheel differs from validated local hash; do not silently replace it')
    bundles = output/'bundles'; bundles.mkdir()
    for group in manifest['groups']:
        directory = bundles/group['group']; directory.mkdir()
        lines = []
        for artifact in group['wheels']:
            # Frozen artifacts were already validated wheel filenames.
            name, version = artifact['filename'].split('-')[:2]
            lines.append(f"{name}=={version} --hash=sha256:{artifact['sha256']}")
        requirements = output/(group['group']+'-locked.txt')
        requirements.write_text('\n'.join(lines)+'\n')
        execute(pip+['download','--no-input','--no-deps','--require-hashes','--only-binary=:all:',
                     '--python-version','3.12','--implementation','cp','--abi','cp312',
                     '--platform','manylinux2014_x86_64','--platform','manylinux_2_28_x86_64',
                     '--index-url','https://pypi.org/simple','--find-links',str(wheels),
                     '--dest',str(directory),'-r',str(requirements)])
        actual = {p.name for p in directory.glob('*.whl')}
        if actual != {w['filename'] for w in group['wheels']}:
            raise ValueError('Reacquired wheel names differ from frozen manifest')
        for artifact in group['wheels']:
            path = directory/artifact['filename']
            if path.stat().st_size != artifact['bytes'] or digest(path) != artifact['sha256']:
                raise ValueError('Reacquired artifact differs from frozen manifest')
        print('COMPATIBILITY_GROUP_REACQUIRED',group['group'],len(actual),flush=True)
    report = {'status':'all_frozen_hashes_reproduced','python':sys.version,
              'built_wheel_sha256':digest(wheel),'groups':len(manifest['groups']),
              'scope':'Acquisition only. No target package installation or Kaggle calibration. Private build/source/wheel files and logs remain separate from public scalar reports.'}
    (output/'reacquisition-report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    print(json.dumps(acquire(json.loads(args.manifest.read_text()),args.output),indent=2))


if __name__ == '__main__':
    main()
