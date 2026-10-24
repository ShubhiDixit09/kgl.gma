"""Build a CPU-only official-validation notebook for frozen submission candidates.

The notebook packages only the two allowlisted policy files. Evaluation code,
reference patches, source-layout instrumentation and research logs never enter
either archive. Validation does not assert model runtime or leaderboard quality.
"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(output, selected='12b'):
    if selected not in ('12b', '31b'):
        raise ValueError('Select one declared model')
    baseline = json.loads((ROOT / 'notebooks/environment-v3-controls-2026-10-24.ipynb').read_text())
    bootstrap = [c for c in baseline['cells'] if c['cell_type'] == 'code'][1]['source']
    payloads = {size: {name: (ROOT / 'experiments/model-size-baselines-v1' / size / name).read_text()
                       for name in ('agent.yaml', 'eval_config.yaml')} for size in ('12b', '31b')}
    expected = {size: {name: hashlib.sha256(text.encode()).hexdigest()
                       for name, text in files.items()} for size, files in payloads.items()}
    code = 'PAYLOADS = ' + repr(payloads) + '\nEXPECTED = ' + repr(expected) + '\nSELECTED = ' + repr(selected) + '\n'
    code += '''
import hashlib, importlib.metadata, json, shutil, zipfile
from pathlib import Path
from adk_submission import validate_directory
from adk_submission.discovery import discover_declared_models
OUTPUT = Path('/kaggle/working/submission-candidates')
OUTPUT.mkdir(exist_ok=False)
reports = {}
for size, files in PAYLOADS.items():
    folder = OUTPUT / size / 'policy'
    folder.mkdir(parents=True)
    assert set(files) == {'agent.yaml', 'eval_config.yaml'}
    for name, content in files.items():
        assert hashlib.sha256(content.encode()).hexdigest() == EXPECTED[size][name]
        (folder / name).write_text(content)
    config = json.loads(files['agent.yaml'])
    assert isinstance(config['instruction'], str)
    assert config['tools'] == ['run_command','read_file','edit_file','get_status','submit_patch']
    assert config['model'] == f'gemma-4-{size}-it-qat-w4a16-ct'
    validate_directory(folder)
    assert discover_declared_models(folder) == {config['model']}
    archive = folder.parent / 'submission.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for name, content in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, content.encode())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == set(files)
        assert all(z.read(name) == content.encode() for name, content in files.items())
        assert sum(i.file_size for i in z.infolist()) < 3 * 1024**3
    reports[size] = {'status':'official_schema_and_model_discovery_validated',
        'archive':str(archive), 'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'bytes':archive.stat().st_size, 'model':config['model'], 'files':EXPECTED[size],
        'tools':config['tools'], 'adapters':None, 'custom_code':None,
        'scope':'No inference, reference controls or leaderboard submission in this notebook.'}
    print('SUBMISSION_CANDIDATE', json.dumps(reports[size]), flush=True)
report = {'candidates':reports, 'packages':{p:importlib.metadata.version(p) for p in
          ('swegemma','adk-submission','adk-eval-core')},
          'selection':SELECTED,
          'selection_reason':'Initial 12B baseline has verified serving; this is not a claim that 12B beats 31B.' if SELECTED=='12b' else 'Explicit 31B candidate; runtime evidence must be checked separately.'}
root_archive = Path('/kaggle/working/submission.zip')
assert not root_archive.exists()
shutil.copyfile(reports[SELECTED]['archive'], root_archive)
assert hashlib.sha256(root_archive.read_bytes()).hexdigest() == reports[SELECTED]['sha256']
report['root_submission'] = {'model':SELECTED,'path':str(root_archive),
                           'sha256':reports[SELECTED]['sha256']}
print('ROOT_SUBMISSION', json.dumps(report['root_submission']), flush=True)
(OUTPUT / 'validation.json').write_text(json.dumps(report,indent=2))
'''
    codes = ["import sys\nassert sys.version_info[:2] == (3,12)\nprint('CPU_SUBMISSION_PACKAGING', sys.version, flush=True)\n",
             ''.join(bootstrap), code,
             "print(json.dumps(report, indent=2), flush=True)\n"]
    cells = [{'cell_type':'markdown','metadata':{},'source':[
        '# Officially validated submission candidates\n\nCPU-only packaging of the frozen 12B and 31B policies. Each ZIP contains exactly agent.yaml and eval_config.yaml. No model is loaded and no competition submission is made. Choose a candidate using runtime evidence, then submit its specific ZIP.\n']}]
    for index, source in enumerate(codes):
        compile(source, f'cell-{index}', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        cells.append({'cell_type':'code','metadata':{},'source':source.splitlines(True),
                      'outputs':[],'execution_count':None})
    notebook = {'cells':cells,'metadata':baseline['metadata'],'nbformat':4,'nbformat_minor':5}
    Path(output).write_text(json.dumps(notebook,indent=1)+'\n')


if __name__ == '__main__':
    build(ROOT / 'notebooks/submission-candidates-2026-10-24.ipynb')
