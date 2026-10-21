"""Build a self-contained CPU notebook for recovery instrumentation, not model evaluation."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path

from scripts.build_screening_notebook import FILES, ROOT, cell


EXTRA = (
    'agent_tools/evidence.py', 'agent_tools/support_ledger.py',
    'tests/test_support_ledger.py', 'scripts/recovery_ledger_lab.py',
    'docs/support-ledger.md', 'scripts/audit_screening_backup.py',
)


def build(output):
    payload = {name: base64.b64encode((ROOT / name).read_bytes()).decode()
               for name in dict.fromkeys(FILES + EXTRA)}
    payload.update({'agent_tools/__init__.py': '', 'scripts/__init__.py': '',
                    'tests/__init__.py': ''})
    packed = gzip.compress(json.dumps(payload, sort_keys=True).encode(), mtime=0)
    pack_hash = hashlib.sha256(packed).hexdigest()
    cells = [cell('markdown', '''# Gemma recovery research: what survives an undone edit?

This CPU notebook implements and checks **support bookkeeping** for a recovery
study. It is a new research companion to our active frozen six-task Gemma screen,
not a rerun of the original smoke. **No model or benchmark is evaluated here.**

The question: restoring source bytes need not retract conclusions derived from
the discarded code. Can a cheap, explicit support record identify what needs
review while preserving independently supported observations?

Research grounding:

- [Validation Evidence in LLM Repair Agents](https://arxiv.org/html/2607.28871v1):
  stronger-looking validation need not yield better final repair success.
- [TrajDebug](https://arxiv.org/html/2608.06346v1): errors have surviving
  consequences and recovery costs; diagnosis is not itself a deployment solution.
- [Dependency-Guided Rollback Repair](https://arxiv.org/html/2608.10502v1): support
  invalidation and selective replay are prior art, with provenance assumptions.
- [Poison Valleys](https://arxiv.org/html/2610.21514): controlled incorrect plans
  can damage results; its constructed tasks do not estimate natural incidence.

The embedded reviewer guide, claim map, bibliography and original source ledgers
retain reading depth and limitations. No algorithmic novelty or improvement is
established by this lab. No extra GPU session or competition submission is needed.

Run All on **CPU**, with **Internet off**. No attached inputs, credentials, model
weights, external packages or competition answers are required.
'''), cell('code', f'''import base64, gzip, hashlib, json, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

packed = base64.b64decode({base64.b64encode(packed).decode()!r})
assert hashlib.sha256(packed).hexdigest() == {pack_hash!r}
base = Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd() / 'tmp'
base.mkdir(parents=True, exist_ok=True)
RUN_ROOT = base / ('recovery-ledger-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
PROJECT = RUN_ROOT / 'project'
PROJECT.mkdir(parents=True, exist_ok=False)
identities = {{}}
for name, value in json.loads(gzip.decompress(packed)).items():
    relative = Path(name)
    assert not relative.is_absolute() and '..' not in relative.parts
    content = base64.b64decode(value)
    target = PROJECT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    identities[name] = hashlib.sha256(content).hexdigest()
sys.path.insert(0, str(PROJECT))
(RUN_ROOT / 'embedded-sources.json').write_text(json.dumps({{'pack_sha256':{pack_hash!r}, 'files':identities}}, indent=2), encoding='utf-8')
print('RECOVERY_LAB_SOURCE_PACK', len(identities), {pack_hash!r})
'''), cell('markdown', '''## Check the instrument before using it

These tests cover stale-input propagation, independent alternative support,
permanent revocations, unknown scopes, conjunctions, empty support, cycles and
read-only assessment. Passing them establishes bookkeeping properties, not the
quality of a model's declared claims or support edges.
'''), cell('code', '''import importlib.util, io, unittest

spec = importlib.util.spec_from_file_location('recovery_support_checks', PROJECT / 'tests/test_support_ledger.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
stream = io.StringIO()
checked = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(checks))
test_log = stream.getvalue()
print(test_log)
(RUN_ROOT / 'instrument-tests.txt').write_text(test_log, encoding='utf-8')
test_summary = {'tests':checked.testsRun, 'failures':len(checked.failures), 'errors':len(checked.errors)}
assert checked.wasSuccessful(), test_summary
'''), cell('markdown', '''## Constructed corruption and exact restoration

The next cell creates a tiny module, deliberately introduces a syntax error,
records the compilation failure, then restores the original bytes. The recorded
error and dependent next-action claim should require review; the separately
supported contract fixture should survive. Claim text and support links are
hand-declared. This is an instrument check, not an estimate of natural failures,
an automatic trigger, a Gemma continuation, or a repair effect.
'''), cell('code', '''from scripts.recovery_ledger_lab import demonstrate
from scripts.experiment_backup import snapshot_run

demonstration = demonstrate()
(RUN_ROOT / 'constructed-case.json').write_text(json.dumps(demonstration, indent=2), encoding='utf-8')
summary = {'status':'completed', 'scope':demonstration['scope'],
    'instrument_tests':test_summary,
    'source_restored_byte_for_byte':demonstration['source_restored_byte_for_byte'],
    'claims_requiring_review':demonstration['restored_assessment']['claims_requiring_review'],
    'independent_contract_status':demonstration['restored_assessment']['nodes']['contract']['status'],
    'semantic_verdict':'unresolved', 'Gemma_evaluations':0}
(RUN_ROOT / 'lab-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary, indent=2))
backup = snapshot_run(RUN_ROOT, base / 'recovery-ledger-lab.zip')
print('RECOVERY_LAB_BACKUP', json.dumps(backup))
'''), cell('markdown', '''## What would count as progress toward the competition?

Keep the separately running frozen six-task baseline/evidence comparison intact.
Next measure natural edit-induced failures and the cost/coverage of this ledger
on a fresh training slice, in shadow mode without changing the actor's decisions.
Unknown edges and untriggered tasks remain in the accounting.

The proposed factorial study separates workspace restoration from explicit claim
retraction, adds an attention-matched control, and charges detection, recording,
replay and restoration to the same task budget. It remains **unexecuted**. This
notebook does not implement its four interventions or a deployed skill/controller.
Conditional checkpoint recovery cannot replace final end-to-end resolution.

Inspect `project/docs/support-ledger.md`, the full recovery review, and
`project/experiments/recovery-factorial-v1.json` in `recovery-ledger-lab.zip`.
The archive also carries the reviewer bibliography and source ledgers. A passing
constructed case justifies testing the instrument on real trajectories; it does
not justify a claim that our entry is stronger yet.
''')]
    notebook = {'cells': cells, 'metadata': {
        'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
        'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    with Path(output).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(notebook, stream, indent=1)
        stream.write('\n')
    print(json.dumps({'notebook': str(output), 'pack_sha256': pack_hash,
                      'files': len(payload), 'cells': len(cells)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    build(parser.parse_args().output)
