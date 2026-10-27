"""Build a self-contained, hash-checked browser transfer of the frozen pair.

Only three archived documentation files are omitted from its source snapshot.
All executable modules, historical configuration files, and the experiment body
remain byte-identical. This changes transport, not either experimental arm.
"""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
OMIT = {'data/official/HARNESS_README.md', 'research/agent-literature.md',
        'research/frozen-screening-v2-findings.md'}


def build():
    notebook = json.loads((ROOT / 'notebooks/retrieval-skill-pair-v1-2026-10-26.ipynb').read_text())
    cells = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    tree = ast.parse(cells[0])
    packed_assignment = next(n for n in tree.body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'packed' for t in n.targets))
    packed = base64.b64decode(''.join(ast.literal_eval(packed_assignment.value.args[0].args[0])))
    old_hash = hashlib.sha256(packed).hexdigest()
    original = json.loads(gzip.decompress(packed))
    if not OMIT.issubset(original):
        raise ValueError('Unexpected frozen source snapshot')
    retained = {k: v for k, v in original.items() if k not in OMIT}
    # Check no retained Python module references an omitted documentation path.
    for name, value in retained.items():
        if name.endswith('.py'):
            source = base64.b64decode(value).decode()
            compile(source, name, 'exec')
            if any(path in source for path in OMIT):
                raise ValueError('Runtime code references omitted documentation')
    new_pack = gzip.compress(json.dumps(retained, sort_keys=True).encode(), mtime=0)
    new_hash = hashlib.sha256(new_pack).hexdigest()
    lines = cells[0].splitlines(keepends=True)
    first = packed_assignment.lineno - 1
    last = packed_assignment.end_lineno
    replacement = 'packed = base64.b64decode(' + repr(base64.b64encode(new_pack).decode()) + ')\n'
    bootstrap = (''.join(lines[:first]) + replacement + ''.join(lines[last:])).replace(old_hash, new_hash)
    core = '\n\n'.join([bootstrap, cells[1], cells[2],
        'import asyncio\nprobe_report=asyncio.run(run_probe(DATA,RUN_ROOT,agents,PROTOCOL,EXPOSED))\n'])
    compile(core, '<compact-retrieval-core>', 'exec')
    payload = base64.b64encode(zlib.compress(core.encode(), 9)).decode()
    digest = hashlib.sha256(core.encode()).hexdigest()
    wrapper = ('# Frozen private retrieval comparison; original starter attribution is retained in the source repository.\n'
        'import base64, hashlib, zlib\n'
        'experiment_source = zlib.decompress(base64.b64decode(' + repr(payload) + '))\n'
        f'assert len(experiment_source) == {len(core.encode())}\n'
        f'assert hashlib.sha256(experiment_source).hexdigest() == {digest!r}\n'
        "print('EXACT_COMPACT_EXPERIMENT_VERIFIED', len(experiment_source), hashlib.sha256(experiment_source).hexdigest(), flush=True)\n"
        "exec(compile(experiment_source.decode('utf-8'), '<frozen-private-retrieval-pair>', 'exec'))\n")
    compile(wrapper, '<compact-retrieval-wrapper>', 'exec')
    assert zlib.decompress(base64.b64decode(payload)).decode() == core
    # Exercise the bootstrap in an isolated directory, without serving a model.
    with tempfile.TemporaryDirectory() as directory:
        sandbox_bootstrap = bootstrap.replace("Path('/kaggle/working')", repr(Path(directory)))
        namespace = {'PosixPath': Path}
        exec(compile(sandbox_bootstrap, '<bootstrap-check>', 'exec'), namespace)
        project = namespace['PROJECT']
        for name, value in retained.items():
            assert (project / name).read_bytes() == base64.b64decode(value)
    target = ROOT / 'notebooks/retrieval-skill-pair-v1-compact.py'
    target.write_text(wrapper)
    receipt = {'status': 'built_bootstrap_verified_not_run',
        'scope': 'Transport only; no change to candidate, baseline, controls, task selection, generation or evaluation settings.',
        'wrapper_sha256': hashlib.sha256(wrapper.encode()).hexdigest(),
        'wrapper_bytes': len(wrapper.encode()), 'core_sha256': digest,
        'core_bytes': len(core.encode()), 'frozen_body_sha256': hashlib.sha256(cells[2].encode()).hexdigest(),
        'source_pack_sha256': new_hash, 'omitted_documentation': sorted(OMIT),
        'retained_files_sha256': {k: hashlib.sha256(base64.b64decode(v)).hexdigest() for k, v in retained.items()},
        'bootstrap_files_verified': len(retained)}
    target.with_suffix('.source.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    print(json.dumps(build(), indent=2))
