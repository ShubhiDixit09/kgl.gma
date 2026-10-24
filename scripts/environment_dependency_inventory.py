"""Read installed and offline-wheel dependency metadata without importing plugins.

Run in a separate CPU diagnostic session. This does not install packages, load
entry points, inspect tasks, run pytest, or change the active agent environment.
"""
import argparse
import configparser
import hashlib
import importlib.metadata as metadata
import json
from email.parser import BytesParser
from pathlib import Path
import re
import sys
import zipfile

TARGETS = {'dirty-equals', 'inline-snapshot', 'pytest-httpbin', 'httpbin',
           'pytest', 'pygments', 'ipython', 'ipython-pygments-lexers'}
GROUPS = {'pytest11', 'pygments.lexers'}


def normalized(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def entries(raw):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read_string(raw)
    return [{'group': group, 'name': name, 'value': value}
            for group in sorted(GROUPS) if parser.has_section(group)
            for name, value in parser.items(group)]


def inspect_wheel(path):
    """Return only targeted package/plugin metadata; never execute wheel code."""
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        # Build backends may vendor other distributions' metadata. Wheel
        # identity belongs to its top-level dist-info, never a vendored copy.
        files = [n for n in names if n.endswith('.dist-info/METADATA')
                 and len(n.split('/')) == 2]
        if len(files) != 1:
            raise ValueError('Wheel must contain exactly one METADATA file')
        info = BytesParser().parsebytes(archive.read(files[0]))
        if not info.get('Name') or not info.get('Version'):
            raise ValueError('Wheel identity metadata is missing')
        prefix = files[0].rsplit('/', 1)[0]
        ep = prefix + '/entry_points.txt'
        plugins = entries(archive.read(ep).decode()) if ep in names else []
        if normalized(info['Name']) not in TARGETS and not plugins:
            return None
        digest = hashlib.sha256()
        with Path(path).open('rb') as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                digest.update(chunk)
        return {'filename': Path(path).name, 'name': info['Name'], 'version': info['Version'],
                'requires_python': info.get('Requires-Python'),
                'requires_dist': info.get_all('Requires-Dist', []),
                'entry_points': plugins, 'sha256': digest.hexdigest()}


def inventory(roots):
    installed = []
    for dist in metadata.distributions():
        name = dist.metadata.get('Name', '')
        plugins = [{'group': e.group, 'name': e.name, 'value': e.value}
                   for e in dist.entry_points if e.group in GROUPS]
        if normalized(name) in TARGETS or plugins:
            installed.append({'name': name, 'version': dist.version, 'entry_points': plugins})
    wheels, errors, seen = [], [], set()
    root_states = []
    for index, root in enumerate(map(Path, roots)):
        root_states.append({'root_index': index, 'exists': root.is_dir()})
        for path in sorted(root.rglob('*.whl')) if root.is_dir() else []:
            identity = str(path.resolve())
            if identity in seen:
                continue
            seen.add(identity)
            try:
                item = inspect_wheel(path)
                if item:
                    item['root_index'] = index
                    wheels.append(item)
            except Exception as exc:
                errors.append({'filename': path.name, 'root_index': index, 'error_type': type(exc).__name__})
    return {'python': sys.version, 'target_distributions': sorted(TARGETS),
            'installed': sorted(installed, key=lambda d: normalized(d['name'])),
            'offline_wheels': wheels, 'wheel_errors': errors, 'roots': root_states,
            'scope': 'Read-only metadata inventory. Package metadata and entry points do not establish fixture discovery, dependency compatibility, successful installation or reference calibration. No code/plugins imported or environment modified.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheel_roots', nargs='*', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = json.dumps(inventory(args.wheel_roots), indent=2) + '\n'
    if args.output:
        args.output.write_text(result)
    else:
        print(result, end='')


if __name__ == '__main__':
    main()
