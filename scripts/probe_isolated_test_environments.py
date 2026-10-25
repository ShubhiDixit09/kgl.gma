"""Offline package/interface probes in fresh Python 3.12 virtual environments.

No task snapshots, reference patches or repository tests are read here. This is
an environment smoke check, not calibration or an agent submission component.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import venv


def verify_bundle(root, groups):
    root = Path(root)
    for group in groups:
        directory = root / group['group']
        if {p.name for p in directory.glob('*.whl')} != {w['filename'] for w in group['wheels']}:
            raise ValueError('Attached wheel inventory does not match frozen acquisition')
        for wheel in group['wheels']:
            path = directory / wheel['filename']
            if path.stat().st_size != wheel['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != wheel['sha256']:
                raise ValueError('Attached wheel bytes do not match frozen acquisition')


PROBE = '''import importlib,importlib.metadata,json,sys
from pathlib import Path
names=json.loads(sys.argv[1])
results={}
for name in names:
    try:
        importlib.import_module(name)
        results[name]={'imported':True}
    except Exception as exc:
        results[name]={'imported':False,'error_type':type(exc).__name__,
                       'message':str(exc)[:500]}
language=None
try:
    from pygments.lexers import guess_lexer_for_filename
    lexer=guess_lexer_for_filename('probe.py','import this\\n')
    language={'name':lexer.name,'aliases':list(lexer.aliases)}
except Exception as exc:
    language={'error_type':type(exc).__name__}
outside=[p for p in sys.path if ('site-packages' in p or 'dist-packages' in p)
         and not Path(p).resolve().is_relative_to(Path(sys.prefix).resolve())]
print(json.dumps({'python':sys.version,'is_virtual_environment':sys.prefix!=sys.base_prefix,
                 'outside_environment_package_paths':len(outside),'modules':results,
                 'lexer':language,'distributions':sorted([{'name':d.metadata.get('Name'),'version':d.version}
                 for d in importlib.metadata.distributions()],key=lambda d:(d['name'] or '').lower())}))
'''


def interface_checks_passed(row, expected_modules):
    """Require every requested observation; an empty import map cannot pass."""
    probe = row.get('probe', {})
    modules = probe.get('modules', {})
    passed = (row.get('install_returncode') == 0 and row.get('probe_returncode') == 0
              and probe.get('is_virtual_environment') is True
              and probe.get('outside_environment_package_paths') == 0
              and bool(expected_modules) and set(modules) == set(expected_modules)
              and all(v.get('imported') is True for v in modules.values()))
    if row['group'].startswith('requests-'):
        passed = passed and row.get('fixture_returncode') == 0 and set(row.get('fixture_names_observed', [])) == {'httpbin','httpbin_secure'}
    if row['group'] == 'rich-lexer-only':
        passed = passed and probe.get('lexer', {}).get('name') == 'Python'
    return bool(passed)


def run(bundle_root, frozen_groups, wheel_roots, output, *, extra_requirements_by_group=None):
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError('This probe requires Python 3.12')
    verify_bundle(bundle_root, frozen_groups)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    parents = sorted({p.parent for root in wheel_roots for p in Path(root).rglob('*.whl')})
    if not parents:
        raise ValueError('Official task wheel roots are empty')
    plans = [
        ('fastapi-missing-modules', ['dirty-equals==0.9.0','inline-snapshot>=0.21.1','pytest==8.3.4'], ['dirty_equals','inline_snapshot']),
        ('requests-httpbin20', ['pytest-httpbin==2.0.0','httpbin==0.10.0','pytest==8.3.4'], ['pytest_httpbin','httpbin']),
        ('requests-httpbin21', ['pytest-httpbin==2.1.0','httpbin==0.10.0','pytest==8.3.4'], ['pytest_httpbin','httpbin']),
        ('rich-lexer-only', ['pygments==2.21.0','pytest==8.3.4'], ['pygments']),
    ]
    extras = extra_requirements_by_group or {}
    if not set(extras) <= {p[0] for p in plans}:
        raise ValueError('Compatibility constraint names an unknown group')
    rows = []
    clean = {k:v for k,v in os.environ.items() if not k.startswith(('PYTHON','PIP_'))}
    clean['PYTHONNOUSERSITE'] = '1'
    for name, requirements, modules in plans:
        requirements = requirements + list(extras.get(name, []))
        started = time.monotonic()
        destination = output / name
        venv.EnvBuilder(with_pip=False, system_site_packages=False).create(destination)
        python = destination / 'bin/python3'
        links = list(parents)
        if name != 'rich-lexer-only':
            links.insert(0, Path(bundle_root) / name)
        command = [sys.executable,'-m','pip','--isolated','--disable-pip-version-check',
                   '--python',str(python),'install','--no-index','--only-binary=:all:']
        for directory in links:
            command += ['--find-links',str(directory)]
        command += requirements
        row = {'group':name,'requirements':requirements,'system_site_packages':False,
               'expected_modules':modules,'all_interface_checks_passed':False}
        try:
            result = subprocess.run(command, env=clean, capture_output=True, text=True, timeout=180)
            (output / (name+'-private-install.log')).write_text(result.stdout+'\n'+result.stderr)
            row['install_returncode'] = result.returncode
            if result.returncode == 0:
                check = subprocess.run([str(python),'-I','-c',PROBE,json.dumps(modules)],
                                       env=clean,cwd=destination,capture_output=True,text=True,timeout=60)
                (output / (name+'-private-probe.log')).write_text(check.stdout+'\n'+check.stderr)
                row['probe_returncode'] = check.returncode
                if check.returncode == 0:
                    row['probe'] = json.loads(check.stdout)
                if name.startswith('requests-'):
                    empty = destination / 'empty-probe'; empty.mkdir()
                    fixtures = subprocess.run([str(python),'-I','-m','pytest','--fixtures','-q',str(empty)],
                                              env=clean,cwd=empty,capture_output=True,text=True,timeout=60)
                    (output / (name+'-private-fixtures.log')).write_text(fixtures.stdout+'\n'+fixtures.stderr)
                    row['fixture_returncode'] = fixtures.returncode
                    row['fixture_names_observed'] = [f for f in ('httpbin','httpbin_secure')
                        if re.search(r'^'+f+r'(?:\s|$)',fixtures.stdout,re.M)]
            passed = interface_checks_passed(row, modules)
            row['all_interface_checks_passed'] = bool(passed)
            row['status'] = 'passed' if passed else 'installation_or_interface_check_failed'
        except subprocess.TimeoutExpired:
            row['status'] = 'timed_out'
        except (ValueError, OSError) as exc:
            row['status'] = 'probe_observation_error'
            row['error_type'] = type(exc).__name__
        row['duration_seconds'] = time.monotonic()-started
        rows.append(row)
        print('ISOLATED_ENVIRONMENT_PROBE',json.dumps(row),flush=True)
        (output/'summary.json').write_text(json.dumps({'rows':rows},indent=2)+'\n')
    report = {'python':sys.version,'bundle_hashes_verified':True,'rows':rows,
              'scope':'Fresh isolated environment interface probes only. Fixed pytest8.3.4 is an explicit smoke setting, not a claim to reproduce every repository requirement. No task or reference patch read, no repository test changes, no calibration or hidden-score claim.'}
    (output/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print('ISOLATED_ENVIRONMENT_PROBES_COMPLETE',json.dumps({'groups':len(rows)}),flush=True)
    return report
