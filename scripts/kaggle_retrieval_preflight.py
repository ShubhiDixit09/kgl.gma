"""CPU-only inspection of attached official assets; no model or actor run."""
import hashlib
import json
from pathlib import Path
import zipfile

root=Path('/kaggle/input')
observed=[]
for wheel in sorted(root.rglob('*.whl')):
    if not any(s in wheel.name.lower() for s in ('adk','swegemma')):
        continue
    with zipfile.ZipFile(wheel) as archive:
        for name in archive.namelist():
            info=archive.getinfo(name)
            if not name.endswith('.py') or info.file_size>500000:
                continue
            text=archive.read(name).decode('utf-8',errors='replace')
            if 'run_skill_script' not in text and not ('adk_submission' in name and 'skills' in name):
                continue
            lines=text.splitlines(); selected=set()
            for i,line in enumerate(lines):
                if 'run_skill_script' in line or ('class ' in line and 'Skill' in line):
                    selected.update(range(max(0,i-12),min(len(lines),i+45)))
            excerpt='\n'.join(f'{i+1}: {lines[i]}' for i in sorted(selected))[:18000]
            row={'wheel':wheel.name,'member':name,'source_sha256':hashlib.sha256(text.encode()).hexdigest(),'excerpt':excerpt}
            observed.append(row)
            print('RETRIEVAL_SDK_SOURCE',json.dumps(row),flush=True)
for path in root.rglob('HARNESS_README.md'):
    lines=path.read_text().splitlines(); selected=set()
    for i,line in enumerate(lines):
        if 'skill' in line.lower():selected.update(range(max(0,i-3),min(len(lines),i+12)))
    print('RETRIEVAL_HARNESS_SKILLS',json.dumps({'path':str(path),'excerpt':'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(selected))[:24000]}),flush=True)
for path in root.rglob('tasks.jsonl'):
    if not (path.parent/'snapshots').exists():continue
    with path.open() as stream: first=json.loads(next(stream))
    layout={'root':str(path.parent),'task_fields':{k:type(v).__name__ for k,v in first.items()},
            'snapshot_entries':[{'name':p.name,'directory':p.is_dir(),'bytes':p.stat().st_size} for p in sorted((path.parent/'snapshots').iterdir())[:3]]}
    print('RETRIEVAL_DATA_LAYOUT',json.dumps(layout),flush=True)
print('RETRIEVAL_PREFLIGHT_COMPLETE',len(observed),flush=True)
