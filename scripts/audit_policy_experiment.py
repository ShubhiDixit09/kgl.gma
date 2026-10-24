"""Audit a model/recovery checkpoint against its frozen notebook, without execution.

Only scalar results are exported. Reference/test logs and command text are never
returned. This proves artifact identities and accounting, not repair correctness.
"""
import argparse
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def notebook_bindings(path):
    raw = Path(path).read_bytes()
    nb = json.loads(raw)
    codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    loader, setup = ast.parse(codes[0]), ast.parse(codes[2])
    packed_call = next(n.value for n in loader.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='packed' for t in n.targets))
    packed = base64.b64decode(''.join(ast.literal_eval(packed_call.args[0].args[0])),validate=True)
    source = {k:base64.b64decode(v,validate=True) for k,v in json.loads(gzip.decompress(packed)).items()}
    literals = {n.targets[0].id:ast.literal_eval(n.value) for n in setup.body
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('PAYLOADS','BASELINES','TASK_IDS','ENVIRONMENT_ID','PREFIX')}
    environment = next(ast.literal_eval(n.args[0]) for n in ast.walk(setup)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text'
        and isinstance(n.func.value,ast.BinOp) and isinstance(n.func.value.right,ast.Constant)
        and n.func.value.right.value=='local-environment-source.py')
    return {'notebook_sha256':sha(raw),'pack_sha256':sha(packed),'source':source,
            'environment_source':environment.encode(),**literals}


def audit(archive_path, notebook_path):
    binding = notebook_bindings(notebook_path)
    tasks, payloads = binding['TASK_IDS'], binding['PAYLOADS']
    if not tasks or len(tasks)!=len(set(tasks)):
        raise ValueError('Invalid frozen task list')
    with zipfile.ZipFile(archive_path) as z:
        names = z.namelist()
        if len(names)!=len(set(names)):
            raise ValueError('Duplicate archive members')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):
            raise ValueError('Unsafe archive members')
        if sum(i.file_size for i in z.infolist()) > 513*1024**2:
            raise ValueError('Oversized archive')
        if any(stat.S_ISLNK(i.external_attr >> 16) or i.is_dir() for i in z.infolist()):
            raise ValueError('Non-file archive entry')
        inventory = json.loads(z.read('SNAPSHOT.json'))['files']
        if set(names)!=set(inventory)|{'SNAPSHOT.json'}:
            raise ValueError('Snapshot inventory mismatch')
        for name, item in inventory.items():
            content=z.read(name)
            if sha(content)!=item['sha256'] or len(content)!=item['bytes']:
                raise ValueError('Snapshot payload mismatch')
        source=json.loads(z.read('embedded-sources.json'))
        if source['pack_sha256']!=binding['pack_sha256'] or source['files']!={k:sha(v) for k,v in binding['source'].items()}:
            raise ValueError('Embedded source inventory mismatch')
        for name, content in binding['source'].items():
            if z.read('project/'+name)!=content:
                raise ValueError('Pinned source bytes changed')
        if z.read('local-environment-source.py')!=binding['environment_source']:
            raise ValueError('Pinned environment source changed')
        run=json.loads(z.read('run-manifest.json'))
        if run['protocol']!=binding['BASELINES'] or run['tasks']!=tasks or run['arm_order']!=list(payloads):
            raise ValueError('Run protocol mismatch')
        if run['environment']['environment']!=binding['ENVIRONMENT_ID'] or run['environment']['prefix_sha256']!=sha(binding['PREFIX'].encode()):
            raise ValueError('Environment identity mismatch')
        arms={}
        for arm, files in payloads.items():
            for name, content in files.items():
                if z.read(f'artifacts/{arm}/{name}')!=content.encode():
                    raise ValueError('Pinned policy bytes changed')
            journal_name=f'artifacts/suite-{arm}.jsonl'
            rows=[]
            if journal_name in names:
                journal=[json.loads(line) for line in z.read(journal_name).decode().splitlines()]
                expected_header={'event':'run_started','task_ids':tasks,'agent_config_sha256':sha(files['agent.yaml'].encode())}
                if not journal or journal[0]!=expected_header:
                    raise ValueError('Journal header mismatch')
                rows=journal[1:]
                if any(r.get('event')!='task_finished' for r in rows) or [r['task_id'] for r in rows]!=tasks[:len(rows)]:
                    raise ValueError('Journal task order or duplicates')
            for row in rows:
                if row.get('resolved') is not None and type(row['resolved']) is not bool:
                    raise ValueError('Invalid graded outcome')
                if row.get('execution_status') not in ('completed','evaluation_error'):
                    raise ValueError('Invalid execution status')
                if row['execution_status']=='evaluation_error' and row.get('resolved') is not None:
                    raise ValueError('Evaluation error cannot claim resolution')
                if row['execution_status']=='completed':
                    patch=z.read(f"artifacts/results/{arm}/patches/{row['task_id']}.patch")
                    if sha(patch)!=row['patch_sha256'] or len(patch.decode())!=row['patch_chars']:
                        raise ValueError('Patch and journal disagree')
            successes=sum(r.get('resolved') is True for r in rows)
            failures=sum(r.get('resolved') is False for r in rows)
            scalar_fields=('task_id','resolved','execution_status','error_type','test_exit_code',
                           'patch_chars','patch_sha256','changed_paths','tool_calls','duration_seconds')
            safe_rows=[{k:r[k] for k in scalar_fields if k in r} for r in rows]
            arms[arm]={'planned':len(tasks),'recorded':len(rows),'resolved':successes,
                'graded_failures':failures,'unknown_or_missing':len(tasks)-successes-failures,
                'resolution_lower_bound':successes/len(tasks),
                'resolution_upper_bound':(len(tasks)-failures)/len(tasks),'rows':safe_rows}
        complete=all(a['recorded']==len(tasks) for a in arms.values())
        if run['status']=='completed' and not complete:
            raise ValueError('Completed run is missing task outcomes')
    return {'archive_sha256':sha(Path(archive_path).read_bytes()),
        'notebook_sha256':binding['notebook_sha256'],'files_verified':len(inventory),
        'run_status':run['status'],'complete_task_accounting':complete,'arms':arms,
        'scope':'Exact artifact identities and recorded development outcomes; not hidden score or semantic proof. Private verification text and recorded commands are not exported.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('notebook',type=Path)
    args=parser.parse_args()
    print(json.dumps(audit(args.archive,args.notebook),indent=2))
