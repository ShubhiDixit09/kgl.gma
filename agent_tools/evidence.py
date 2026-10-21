"""Revision-scoped execution observations for an experimental repair agent.

Matching hashes mean only that declared files are unchanged. They do not prove
dependency completeness, a valid test oracle, or patch correctness. Store records
outside /workspace so scratch evidence never enters the submitted patch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time


def fingerprint(root, files, byte_limit=32 * 1024**2):
    root = Path(root).resolve()
    result = {}
    remaining = byte_limit
    for name in sorted(set(files)):
        path = root / name
        resolved = path.resolve()
        if path.is_absolute() and Path(name).is_absolute():
            raise ValueError('Scope paths must be relative')
        if '..' in Path(name).parts or not resolved.is_relative_to(root):
            raise ValueError('Scope escapes repository')
        if path.is_symlink():
            raise ValueError('Symlink scope is ambiguous')
        if not path.exists():
            result[name] = {'state': 'missing'}
            continue
        if not path.is_file():
            raise ValueError('Scope must name files')
        size = path.stat().st_size
        remaining -= size
        if remaining < 0:
            raise ValueError('Fingerprint byte budget exceeded; narrow scope')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            while chunk := stream.read(65536):
                digest.update(chunk)
        result[name] = {'state': 'file', 'sha256': digest.hexdigest(), 'bytes': size}
    if not result:
        raise ValueError('An empty scope cannot validate an observation')
    return result


def artifact_fingerprint(artifacts):
    result = {}
    remaining = 32 * 1024**2
    for artifact in sorted({str(Path(p).absolute()) for p in artifacts}):
        path = Path(artifact)
        entry = fingerprint(path.parent, [path.name], byte_limit=remaining)[path.name]
        remaining -= entry.get('bytes', 0)
        result[artifact] = entry
    return result


def read_output(stream):
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(max(0, size - 1500))
    tail = stream.read(1500).decode('utf-8', errors='replace')
    stream.seek(0)
    digest = hashlib.sha256(stream.read(1024**2)).hexdigest() if size <= 1024**2 else None
    return size, digest, tail


def observe(root, files, command, *, timeout=10, repeats=2, artifacts=()):
    started = time.monotonic()
    if not 1 <= repeats <= 3 or not 0 < timeout <= 30:
        raise ValueError('Require repeats 1..3 and timeout (0,30] seconds')
    if not command or not all(isinstance(arg, str) for arg in command):
        raise ValueError('Command must be a nonempty argv list')
    before = fingerprint(root, files)
    artifacts_before = artifact_fingerprint(artifacts)
    runs = []
    execution_seconds = 0
    for _ in range(repeats):
        execution_started = time.monotonic()
        try:
            # Spool to files so a verbose probe cannot exhaust process RAM.
            # Runtime/disk containment still belongs to the harness sandbox.
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                run = subprocess.run(command, cwd=root, stdout=stdout, stderr=stderr, timeout=timeout)
                out_size, out_digest, out_tail = read_output(stdout)
                err_size, err_digest, err_tail = read_output(stderr)
            overflow = out_size > 1024**2 or err_size > 1024**2
            runs.append({
                'status': 'output_limit' if overflow else 'exited', 'exit_code': run.returncode,
                'stdout_sha256': out_digest, 'stderr_sha256': err_digest,
                'stdout_bytes': out_size, 'stderr_bytes': err_size,
                'stdout_tail': out_tail, 'stderr_tail': err_tail,
            })
        except subprocess.TimeoutExpired:
            runs.append({'status': 'timeout', 'exit_code': None})
        execution_seconds += time.monotonic() - execution_started
    after = fingerprint(root, files)
    artifacts_after = artifact_fingerprint(artifacts)
    signatures = {(r['status'], r['exit_code'], r.get('stdout_sha256'), r.get('stderr_sha256')) for r in runs}
    return {
        'schema_version': 2, 'scope': before, 'scope_type': 'explicit_files_only',
        'artifacts': artifacts_before, 'artifact_coverage': 'caller_declared_only',
        'command': command, 'runs': runs, 'elapsed_seconds': time.monotonic() - started,
        'execution_and_output_seconds': execution_seconds,
        'source_endpoints_equal': before == after,
        'artifact_endpoints_equal': artifacts_before == artifacts_after,
        'repeat_stability': 'unmeasured' if repeats == 1 or any(r['status'] != 'exited' for r in runs) else ('stable' if len(signatures) == 1 else 'unstable'),
        'semantic_verdict': 'unresolved',
        'limits': 'Endpoint equality cannot detect temporary mutations restored before hashing. No oracle adjudication, transitive dependency or non-file state guarantee.',
    }


def freshness(root, record):
    actual = fingerprint(root, record['scope'])
    changed = [name for name, expected in record['scope'].items() if actual[name] != expected]
    actual_artifacts = artifact_fingerprint(record['artifacts'])
    changed_artifacts = [name for name, expected in record['artifacts'].items() if actual_artifacts[name] != expected]
    return {
        'declared_files_unchanged': not changed,
        'changed_files': changed,
        'changed_artifacts': changed_artifacts,
        'record_matches_declared_inputs': not changed and not changed_artifacts and record['source_endpoints_equal'] and record['artifact_endpoints_equal'],
        'semantic_verdict': 'unresolved',
        'limits': 'Freshness applies only to declared files; recheck environment and dependencies.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--record', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--files', nargs='+')
    parser.add_argument('--artifacts', nargs='+', default=[])
    parser.add_argument('--timeout', type=float, default=10)
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.check:
        print(json.dumps(freshness(args.root, json.loads(args.record.read_text())), indent=2))
        return
    if args.record.resolve().is_relative_to(args.root.resolve()):
        parser.error('Evidence record must live outside the repository')
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    record = observe(args.root, args.files or [], command, timeout=args.timeout, repeats=args.repeats, artifacts=args.artifacts)
    with args.record.open('x', encoding='utf-8') as output:
        json.dump(record, output, indent=2)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
