"""Package the adaptive tool-interface diagnostic as a pinned Kaggle notebook."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from scripts.build_screening_notebook import cell


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    'scripts/kaggle_smoke.py', 'scripts/experiment_backup.py',
    'scripts/build_pilot.py', 'scripts/preflight_archive.py',
    'scripts/build_tool_interface_pilot.py',
    'experiments/measured-smoke-2026-10-21/manifest.json',
    'experiments/measured-smoke-2026-10-21/checkpoint_recovery_with_hygiene_gate.json',
    'experiments/tool-interface-pilot-v1.json',
    'data/pilots/tool-interface-v1/tools_only/agent.yaml',
    'data/pilots/tool-interface-v1/tools_only/eval_config.yaml',
    'data/pilots/tool-interface-v1/guided_edits/agent.yaml',
    'data/pilots/tool-interface-v1/guided_edits/eval_config.yaml',
    'research/frozen-screening-v2-findings.md',
    'research/agent-literature.md',
    'data/official/HARNESS_README.md',
)


def build(output):
    payload = {name: base64.b64encode((ROOT / name).read_bytes()).decode()
               for name in FILES}
    payload['scripts/__init__.py'] = ''
    packed = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    encoded = base64.b64encode(packed).decode()
    chunks = tuple(encoded[i:i + 4096] for i in range(0, len(encoded), 4096))
    chunk_literals = '\n'.join('    ' + repr(chunk) + ',' for chunk in chunks)
    pack_hash = hashlib.sha256(packed).hexdigest()
    parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    old = json.loads((ROOT / 'notebooks/official-smoke-2026-10-21.ipynb').read_bytes())
    bootstrap = ''.join(old['cells'][2]['source'])
    cells = [
        cell('markdown', '''# Gemma 4: does the edit interface change agent behavior?

The completed six-task screen resolved 0/6 tasks in both policies. Several
traces never produced a source edit; others used fragile shell substitutions.
The official harness also exposes `read_file` and `edit_file`, which our screen
did not declare. This notebook tests that interface on two **already inspected**
public training tasks. It is an adaptive diagnostic, not a held-out comparison.

The first arm changes only tool availability from the exact measured hygiene
policy. The second adds a focused edit/check rule while keeping the model and
tool set fixed. Both use Gemma 4 12B, the same five-minute and 40-call limits,
and the same attached official resources. The prior three-tool run is historical
context; fixed arm order is a confound. Keep all failed and empty patches.

The motivation is the [SWE-agent ACI study](https://arxiv.org/html/2405.15793v3)
and our [trace audit](https://github.com/ShubhiDixit09/kaggle_gemma/blob/main/research/frozen-screening-v2-findings.md).
Those papers do not establish a Gemma gain. Attribution for the pinned Python
3.12 bootstrap: [Ryan Holbrook's official starter](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent).

Run with **GPU L4 x4**, original Python 3.12 environment, internet disabled,
the competition dataset, Metric wheelhouse and 12B quantized Gemma V2 attached.
Save & Run All commits durable output. These cells do not submit to the
competition.
'''),
        cell('code', f'''import base64, gzip, hashlib, json, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

assert sys.version_info[:2] == (3, 12)
packed = base64.b64decode(''.join((
{chunk_literals}
)))
observed_pack_hash = hashlib.sha256(packed).hexdigest()
print('SOURCE_PACK_OBSERVED', len(packed), observed_pack_hash, flush=True)
assert observed_pack_hash == {pack_hash!r}, (observed_pack_hash, {pack_hash!r})
RUN_ROOT = Path('/kaggle/working') / ('gemma-tool-interface-v1-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
PROJECT = RUN_ROOT / 'project'
PROJECT.mkdir(parents=True, exist_ok=False)
embedded = json.loads(gzip.decompress(packed))
source_hashes = {{}}
for name, value in embedded.items():
    relative = Path(name)
    assert not relative.is_absolute() and '..' not in relative.parts
    target = PROJECT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    content = base64.b64decode(value)
    target.write_bytes(content)
    source_hashes[name] = hashlib.sha256(content).hexdigest()
sys.path.insert(0, str(PROJECT))
(RUN_ROOT / 'embedded-sources.json').write_text(json.dumps({{'git_parent_at_build':{parent!r}, 'pack_sha256':{pack_hash!r}, 'files':source_hashes}}, indent=2))
print('SOURCE_PACK_READY', len(source_hashes), {pack_hash!r}, flush=True)
'''),
        cell('markdown', '## Pinned official bootstrap\n\nUse only the attached wheelhouse and model.\n'),
        cell('code', bootstrap),
        cell('code', '''import importlib.metadata, shutil
from adk_submission import validate_directory
from adk_submission.discovery import discover_declared_models
from scripts import kaggle_smoke as smoke
from scripts.experiment_backup import snapshot_run

smoke.WORK = RUN_ROOT / 'artifacts'
protocol = json.loads((PROJECT / 'experiments/tool-interface-pilot-v1.json').read_bytes())
agents = {}
for name in protocol['arm_order']:
    agent = smoke.WORK / name
    shutil.copytree(PROJECT / 'data/pilots/tool-interface-v1' / name, agent)
    validate_directory(agent)
    assert discover_declared_models(agent) == {smoke.MODEL}
    digest = hashlib.sha256((agent / 'agent.yaml').read_bytes()).hexdigest()
    assert digest == protocol['arms'][name]['agent_sha256'], (name, digest)
    agents[name] = agent
    print('OFFICIAL_AGENT_VALIDATED', name, digest, flush=True)
packages = {p:importlib.metadata.version(p) for p in ('swegemma','adk-submission','adk-eval-core','vllm','transformers')}
run_manifest = {'protocol':protocol, 'packages':packages, 'status':'prepared'}
(RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest, indent=2))
BACKUP = Path('/kaggle/working/gemma-tool-interface-latest.zip')
def checkpoint(row=None):
    saved = snapshot_run(RUN_ROOT, BACKUP)
    print('CHECKPOINT_BACKUP', json.dumps(saved), flush=True)
checkpoint()
'''),
        cell('markdown', '''## Two-arm diagnostic

Four evaluations can take 20 minutes plus model startup and verification.
Every completed task writes its journal and patch before the ZIP checkpoint.
'''),
        cell('code', '''server = None
try:
    server, models, adapters, startup_seconds = smoke.serve(agents['tools_only'])
    print('VLLM_READY', startup_seconds, flush=True)
    run_manifest.update(status='running', startup_seconds=startup_seconds)
    (RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest, indent=2))
    checkpoint()
    summaries = {}
    for name in protocol['arm_order']:
        print('ARM_STARTED', name, protocol['task_ids'], flush=True)
        summaries[name] = await smoke.evaluate_suite(agents[name], models, adapters,
            protocol['task_ids'], on_task=checkpoint)
        checkpoint()
    comparison = {'task_ids':protocol['task_ids'],
        'arms':{name:{'resolved':sum(r['resolved'] is True for r in summary['results']),
                      'evaluation_errors':sum(r['resolved'] is None for r in summary['results']),
                      'total':len(summary['results'])} for name, summary in summaries.items()},
        'scope':'Adaptive public-training diagnostic; no held-out or leaderboard claim'}
    (RUN_ROOT / 'comparison.json').write_text(json.dumps(comparison, indent=2))
    run_manifest['status'] = 'completed'
    print('TOOL_INTERFACE_RESULT', json.dumps(comparison), flush=True)
except BaseException as exc:
    run_manifest.update(status='interrupted_or_failed', error_type=type(exc).__name__)
    raise
finally:
    (RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest, indent=2))
    try:
        checkpoint()
    finally:
        stop = getattr(server, 'stop', None)
        if callable(stop):
            stop()
print('DOWNLOAD_FROM_KAGGLE_OUTPUT', BACKUP.name, flush=True)
'''),
        cell('markdown', '''## Reading the result

Compare actual `edit_file` calls, product-source patch shape, syntax checks and
official resolution. A success on the near-literal Requests issue tests whether
the agent acts, not whether it can infer a hidden fix. Preserve the archive and
executed notebook before changing the policy or choosing new frozen tasks.
'''),
    ]
    notebook = {'cells':cells, 'metadata':old['metadata'], 'nbformat':4, 'nbformat_minor':4}
    output = Path(output)
    with output.open('xb') as stream:
        stream.write((json.dumps(notebook, indent=1) + '\n').encode())
    return {'path':str(output), 'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'source_pack_sha256':pack_hash, 'cells':len(cells)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2))
