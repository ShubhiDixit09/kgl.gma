"""Snapshot only a named experiment directory, with hashes of archived bytes."""
import hashlib
import json
import os
from pathlib import Path
import zipfile


def snapshot_run(root, destination, *, byte_limit=512 * 1024**2):
    root = Path(root).resolve(strict=True)
    destination = Path(destination).absolute()
    if destination.resolve().is_relative_to(root):
        raise ValueError('The archive must be outside the experiment directory')
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + '.part')
    entries, total, owns_temporary = {}, 0, False
    try:
        archive = zipfile.ZipFile(temporary, 'x', compression=zipfile.ZIP_DEFLATED)
        owns_temporary = True
        with archive:
            for path in sorted(root.rglob('*')):
                if path.is_symlink():
                    raise ValueError('Experiment snapshot cannot follow symlinks')
                if not path.is_file():
                    continue
                name = path.relative_to(root).as_posix()
                if name == 'SNAPSHOT.json':
                    raise ValueError('Reserved snapshot manifest name')
                digest, size = hashlib.sha256(), 0
                with path.open('rb') as source, archive.open(name, 'w') as output:
                    while chunk := source.read(65536):
                        total += len(chunk)
                        if total > byte_limit:
                            raise ValueError('Experiment snapshot exceeds its byte budget')
                        digest.update(chunk)
                        size += len(chunk)
                        output.write(chunk)
                entries[name] = {'sha256': digest.hexdigest(), 'bytes': size}
            archive.writestr('SNAPSHOT.json', json.dumps({
                'files': entries,
                'scope': 'Exact copied bytes, not an atomic filesystem snapshot or kernel backup',
            }, indent=2))
        os.replace(temporary, destination)
    finally:
        if owns_temporary and temporary.exists():
            temporary.unlink()
    digest = hashlib.sha256()
    with destination.open('rb') as source:
        while chunk := source.read(65536):
            digest.update(chunk)
    return {'path': str(destination), 'sha256': digest.hexdigest(),
            'bytes': destination.stat().st_size, 'files': len(entries)}
