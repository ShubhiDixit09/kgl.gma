"""Install an observational, scorer-only probe before each verification pytest.

No task answers, source edits, dependency changes, or certificate bypasses.
Keep this module out of actor packs. The original pytest command is unchanged.
"""
import json
from pathlib import Path
import shlex

PROBE = '''import importlib.util,json,os,sys
from pathlib import Path
modules={}
for name in ('requests','fastapi','rich','inline_snapshot','pytest_httpbin'):
    try:
        spec=importlib.util.find_spec(name)
        modules[name]=None if spec is None else spec.origin
    except Exception as exc:
        modules[name]={'error_type':type(exc).__name__}
print(json.dumps({'executable':sys.executable,'cwd':os.getcwd(),'path':sys.path,'modules':modules}))
'''


def install_probe(output):
    from swegemma.harness import verification
    original = verification.sandbox_exec
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    count = 0

    async def observed_exec(docker, container_id, command, *args, **kwargs):
        nonlocal count
        if 'python3 -s -m pytest' in command:
            count += 1
            try:
                observed = await original(docker, container_id,
                    'cd /workspace && PYTHONSAFEPATH=1 PYTHONNOUSERSITE=1 python3 -s -c ' + shlex.quote(PROBE),
                    timeout=30)
                record = {'index':count,'exit_code':observed.exit_code,
                          'stdout':observed.stdout,'stderr':observed.stderr}
                (output / f'probe_{count:03d}.json').write_text(json.dumps(record,indent=2))
                print('SCORER_IMPORT_PROBE',json.dumps(record),flush=True)
            except Exception as exc:
                print('SCORER_IMPORT_PROBE_ERROR',type(exc).__name__,flush=True)
        return await original(docker, container_id, command, *args, **kwargs)

    verification.sandbox_exec = observed_exec
    return original
