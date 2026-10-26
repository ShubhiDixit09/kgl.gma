"""Build a self-contained CPU diagnostic Script for Kaggle, without installing packages."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ['agent_tools/retrieve_context.py','scripts/evaluate_retrieval.py',
           'scripts/run_snapshot_retrieval.py']


def build(target=None):
    target = Path(target) if target else ROOT/'notebooks/snapshot-retrieval-v1-2026-10-26.py'
    payloads = {name:(ROOT/name).read_text() for name in MODULES}
    source = '''"""Private CPU-only development diagnostic. No model, scorer, or actor run."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile

'''
    source += 'PAYLOADS = '+repr(payloads)+'\n'
    source += '''
module_root = Path(tempfile.mkdtemp(prefix='gemma-localization-modules-'))
for relative, text in PAYLOADS.items():
    path = module_root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    (path.parent / '__init__.py').touch()
sys.path.insert(0, str(module_root))
from scripts.run_snapshot_retrieval import run
data_roots = [p.parent for p in Path('/kaggle/input').rglob('tasks.jsonl')
              if (p.parent/'snapshots').is_dir() and 'competitions' in p.parts]
if len(data_roots) != 1:
    raise ValueError('Expected exactly one competition task manifest')
manifest_rows = [json.loads(line) for line in (data_roots[0]/'tasks.jsonl').read_text().splitlines() if line.strip()]
print('RETRIEVAL_MANIFEST_FORMAT',json.dumps({
    'rows':len(manifest_rows),
    'nonempty_patch':sum(bool(row.get('patch')) for row in manifest_rows),
    'git_header':sum('diff --git ' in row.get('patch','') for row in manifest_rows),
    'unified_header':sum('+++ ' in row.get('patch','') for row in manifest_rows)}),flush=True)
report = run(data_roots[0], '/kaggle/working/snapshot-retrieval-v1.json', per_repo=8)

# Inspect primary compiler and executor source; no imported wheel code runs.
for wheel in sorted(Path('/kaggle/input').rglob('*.whl')):
    if not any(s in wheel.name.lower() for s in ('adk_submission','google_adk')):
        continue
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.infolist():
            if not member.filename.endswith('.py') or member.file_size > 500000:
                continue
            text = archive.read(member).decode('utf-8', errors='replace')
            lines = text.splitlines()
            if member.filename == 'google/adk/tools/skill_toolset.py':
                selected = range(490,min(715,len(lines)))
            elif 'adk_submission' in member.filename and ('SkillToolset(' in text or 'load_skill_from_dir' in text):
                selected = set()
                for i,line in enumerate(lines):
                    if any(token in line for token in ('SkillToolset(', 'load_skill_from_dir', 'code_executor', 'skills:')):
                        selected.update(range(max(0,i-10),min(len(lines),i+25)))
                selected = sorted(selected)
            else:
                continue
            print('RETRIEVAL_EXECUTOR_SOURCE', json.dumps({
                'wheel':wheel.name, 'member':member.filename,
                'source_sha256':hashlib.sha256(text.encode()).hexdigest(),
                'excerpt':'\\n'.join(f'{i+1}: {lines[i]}' for i in selected)[:30000]}), flush=True)
'''
    compile(source,'<snapshot-retrieval>','exec')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(source)
    receipt = {'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
               'source_bytes':len(source.encode()), 'kernel_type':'script', 'accelerator':'None',
               'module_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in payloads.items()},
               'evaluation':'CPU file localization only; no model or repair runs.',
               'required_check':'Copy the complete Script editor text and compare exactly before Save & Run.'}
    target.with_suffix('.source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


if __name__ == '__main__':
    print(json.dumps(build(),indent=2))
