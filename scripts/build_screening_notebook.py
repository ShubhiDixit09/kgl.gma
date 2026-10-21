"""Build an offline, self-contained Kaggle notebook for the frozen screening suite."""
import argparse
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    'scripts/build_pilot.py', 'scripts/preflight_archive.py',
    'scripts/kaggle_smoke.py', 'scripts/experiment_backup.py',
    'experiments/frozen-suite-v2.json', 'experiments/frozen-suite-v2-bindings.json',
    'experiments/recovery-factorial-v1.json',
    'experiments/measured-smoke-2026-10-21/manifest.json',
    'experiments/measured-smoke-2026-10-21/minimal_baseline.json',
    'experiments/measured-smoke-2026-10-21/checkpoint_recovery.json',
    'experiments/measured-smoke-2026-10-21/checkpoint_recovery_with_hygiene_gate.json',
    'research/reviewer-guide.md', 'research/claim-evidence-map.md',
    'research/bibliography.md', 'research/source-register.json',
    'research/agent-literature.md', 'research/verification-literature.md',
    'research/causal-verification-extensions.md', 'research/budget-and-context-extensions.md',
    'research/gemma-and-competition-prior-art.md', 'research/recovery-research-2026-10-22.md',
    'research/local-notes-synthesis.md', 'research/local-notes-manifest.json',
    'research/sources-agents.json', 'research/sources-budget-context.json',
    'research/sources-causal-verification.json', 'research/sources-gemma.json',
    'research/sources-recovery-2026-10-22.json',
    'docs/competition-guide.md', 'docs/evidence-helper.md', 'docs/experiment-protocol.md',
    'docs/runtime-recovery.md',
    'results/official-smoke-2026-10-21.json', 'notebooks/README.md',
    'notebooks/official-smoke-2026-10-21.ipynb', 'scripts/build_source_register.py',
)


def cell(kind, source):
    value = {'cell_type': kind, 'metadata': {}, 'source': source.splitlines(keepends=True)}
    if kind == 'code':
        ast.parse(source)  # Syntax check only; top-level await is retained for Jupyter.
        value.update(execution_count=None, outputs=[])
    return value


def build(output):
    payload = {name: base64.b64encode((ROOT / name).read_bytes()).decode() for name in FILES}
    payload['scripts/__init__.py'] = ''
    packed = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    encoded = base64.b64encode(packed).decode()
    pack_hash = hashlib.sha256(packed).hexdigest()
    parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    old = json.loads((ROOT / 'notebooks/official-smoke-2026-10-21.ipynb').read_bytes())
    bootstrap = ''.join(old['cells'][2]['source'])
    cells = [cell('markdown', '''# Gemma research: frozen six-task screening

This notebook compares the **exact measured hygiene policy** with the same policy
plus issue-grounded, baseline-qualified evidence. It runs six preselected public
training tasks in both arms, using the same 12B model and 5-minute/40-tool limits.
It is a screening experiment, not a held-out or leaderboard result.

Research motivation: [validation evidence](https://arxiv.org/html/2607.28871v1)
can improve without a detectable repair-success gain; [ExecCritic](https://arxiv.org/html/2609.09133v1)
shows that weak generated tests can harm repair. The comparison retains failures
and measures final resolution. The more ambitious workspace/claim-recovery design
remains unexecuted; this notebook does not claim to implement it.

The source pack contains the reviewer guide, bibliography, original ledgers and
claim-to-evidence map. These are written into the output artifacts for review.
Attribution: the pinned Python 3.12 bootstrap is retained from our archived fork
of [Ryan Holbrook's official starter](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent).

Required settings: **GPU L4 x4**, **Internet off**, **original pinned environment
(2026-07-01 / Python 3.12)**. Attach the competition data, Metric wheelhouse, and
Google's `gemma-4-12b-it-qat-w4a16-ct` version 2. Keep this research notebook private.
Prefer Save Version → Save & Run All for a durable committed run. No competition
submission is performed by these cells.
'''), cell('code', f'''import base64, gzip, hashlib, json, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

assert sys.version_info[:2] == (3, 12), 'Use the original pinned Python 3.12 environment'
packed = base64.b64decode({encoded!r})
assert hashlib.sha256(packed).hexdigest() == {pack_hash!r}
RUN_ROOT = Path('/kaggle/working') / ('gemma-screening-v2-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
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
'''), cell('markdown', '## Official pinned bootstrap\n\nFail early on incompatible Python; install only attached offline wheels.\n'),
        cell('code', bootstrap), cell('code', '''import importlib.metadata
from scripts import kaggle_smoke as smoke
from scripts.experiment_backup import snapshot_run

smoke.WORK = RUN_ROOT / 'artifacts'
suite = json.loads((PROJECT / 'experiments/frozen-suite-v2.json').read_bytes())
bindings = json.loads((PROJECT / 'experiments/frozen-suite-v2-bindings.json').read_bytes())
canonical = json.dumps(suite, sort_keys=True, separators=(',', ':')).encode()
assert hashlib.sha256(canonical).hexdigest() == bindings['suite_canonical_json_sha256']
agents = {name: smoke.prepare_agent(name) for name in ('baseline', 'qualified_evidence')}
for name, agent in agents.items():
    expected = bindings[name + '_agent_sha256']
    actual = hashlib.sha256((agent / 'agent.yaml').read_bytes()).hexdigest()
    assert actual == expected, (name, actual, expected)
    print('OFFICIAL_AGENT_VALIDATED', name, actual, flush=True)
packages = {p:importlib.metadata.version(p) for p in ('swegemma','adk-submission','adk-eval-core','vllm','transformers')}
run_manifest = {'suite':suite, 'bindings':bindings, 'packages':packages,
    'arm_order':['baseline','qualified_evidence'],
    'order_limitation':'Fixed arm order can confound environmental drift; this is a six-task screen.',
    'scope':'public_training_screen_not_held_out', 'status':'prepared'}
(RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest, indent=2))
BACKUP = Path('/kaggle/working/gemma-screening-latest.zip')
def checkpoint(row=None):
    saved = snapshot_run(RUN_ROOT, BACKUP)
    print('CHECKPOINT_BACKUP', json.dumps(saved), flush=True)
checkpoint()
'''), cell('markdown', '''## Run both frozen arms

Each completed task flushes its journal and exact patch before refreshing the
checkpoint ZIP. Errors remain distinct from scored failures. Existing results
are never overwritten inside a run. The twelve evaluations can take roughly an
hour plus model startup and grading; actual times are recorded. Archive creation
is included in total notebook wall time, separately from task inference limits.
'''), cell('code', '''server = None
try:
    server, models, adapters, startup_seconds = smoke.serve(agents['baseline'])
    print('VLLM_READY', startup_seconds, flush=True)
    run_manifest.update(status='running', startup_seconds=startup_seconds)
    (RUN_ROOT / 'run-manifest.json').write_text(json.dumps(run_manifest, indent=2))
    checkpoint()
    summaries = {}
    for name in run_manifest['arm_order']:
        print('ARM_STARTED', name, suite['task_ids'], flush=True)
        summaries[name] = await smoke.evaluate_suite(agents[name], models, adapters,
            suite['task_ids'], on_task=checkpoint)
        checkpoint()
    baseline = {r['task_id']:r for r in summaries['baseline']['results']}
    evidence = {r['task_id']:r for r in summaries['qualified_evidence']['results']}
    complete = [task for task in suite['task_ids'] if
        baseline[task]['resolved'] is not None and evidence[task]['resolved'] is not None]
    comparison = {'task_ids':suite['task_ids'], 'complete_pairs':len(complete),
        'evidence_only_wins':sum(evidence[t]['resolved'] and not baseline[t]['resolved'] for t in complete),
        'baseline_only_wins':sum(baseline[t]['resolved'] and not evidence[t]['resolved'] for t in complete),
        'arms':{name:{'resolved':sum(r['resolved'] is True for r in summary['results']),
                      'evaluation_errors':sum(r['resolved'] is None for r in summary['results']),
                      'total':len(summary['results'])} for name, summary in summaries.items()},
        'scope':'Six public training tasks; no robust performance or leaderboard claim'}
    (RUN_ROOT / 'comparison.json').write_text(json.dumps(comparison, indent=2))
    run_manifest['status'] = 'completed'
    print('FROZEN_SCREENING_RESULT', json.dumps(comparison), flush=True)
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
'''), cell('markdown', '''## Interpretation and recovery

Use `comparison.json`, both suite journals, exact patches/configs, package versions
and the source pack together. All task IDs were frozen before inspecting their
statements. Same-model seeds do not create independent tasks. The subprocess
development backend does not prove production Docker equivalence.

The latest ZIP contains a `SNAPSHOT.json` with hashes of the bytes actually copied.
It is a filesystem artifact backup, not a kernel or process snapshot. Kaggle must
finish and retain a committed version before cloud-output durability is confirmed.
Download the ZIP and the executed notebook, verify hashes, and push the audited
results to the private repository. Do not tune on this screen and call it held out.
''')]
    notebook = {'cells': cells, 'metadata': old['metadata'], 'nbformat':4, 'nbformat_minor':4}
    output = Path(output)
    with output.open('xb') as stream:
        stream.write((json.dumps(notebook, indent=1) + '\n').encode('utf-8'))
    return {'path':str(output), 'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'source_pack_sha256':pack_hash, 'cells':len(cells)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2))
