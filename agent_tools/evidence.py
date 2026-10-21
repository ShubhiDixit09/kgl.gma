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


def observe(root, files, command, *, timeout=10, repeats=2):
    if not 1 <= repeats <= 3 or not 0 < timeout <= 30:
        raise ValueError('Require repeats 1..3 and timeout (0,30] seconds')
    if not command or not all(isinstance(arg, str) for arg in command):
        raise ValueError('Command must be a nonempty argv list')
    before = fingerprint(root, files)
    runs = []
    started = time.monotonic()
    for _ in range(repeats):
        try:
            # Spool to files so a verbose probe cannot exhaust process RAM.
            # Runtime/disk containment still belongs to the harness sandbox.
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                run = subprocess.run(command, cwd=root, stdout=stdout, stderr=stderr, timeout=timeout)
                stdout.seek(0)
                stderr.seek(0)
                out = stdout.read(1024**2 + 1)
                err = stderr.read(1024**2 + 1)
            overflow = len(out) > 1024**2 or len(err) > 1024**2
            runs.append({
                'status': 'output_limit' if overflow else 'exited', 'exit_code': run.returncode,
                'stdout_sha256': None if overflow else hashlib.sha256(out).hexdigest(),
                'stderr_sha256': None if overflow else hashlib.sha256(err).hexdigest(),
                'stdout_tail': out[-1500:].decode('utf-8', errors='replace'),
                'stderr_tail': err[-1500:].decode('utf-8', errors='replace'),
            })
        except subprocess.TimeoutExpired:
            runs.append({'status': 'timeout', 'exit_code': None})
    after = fingerprint(root, files)
    signatures = {(r['status'], r['exit_code'], r.get('stdout_sha256'), r.get('stderr_sha256')) for r in runs}
    return {
        'schema_version': 1, 'scope': before, 'scope_type': 'explicit_files_only',
        'command': command, 'runs': runs, 'elapsed_seconds': time.monotonic() - started,
        'scope_unchanged_during_execution': before == after,
        'repeat_stability': 'unmeasured' if repeats == 1 or any(r['status'] != 'exited' for r in runs) else ('stable' if len(signatures) == 1 else 'unstable'),
        'semantic_verdict': 'unresolved',
        'limits': 'No oracle adjudication; no transitive dependency or non-file state guarantee.',
    }


def freshness(root, record):
    actual = fingerprint(root, record['scope'])
    changed = [name for name, expected in record['scope'].items() if actual[name] != expected]
    return {
        'declared_files_unchanged': not changed,
        'changed_files': changed,
        'record_matches_declared_files': not changed and record['scope_unchanged_during_execution'],
        'semantic_verdict': 'unresolved',
        'limits': 'Freshness applies only to declared files; recheck environment and dependencies.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--record', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--files', nargs='+')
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
    record = observe(args.root, args.files or [], command, timeout=args.timeout, repeats=args.repeats)
    with args.record.open('x', encoding='utf-8') as output:
        json.dump(record, output, indent=2)
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
