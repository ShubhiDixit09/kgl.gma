"""Verify a downloaded screening checkpoint without extracting or executing it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def audit(path):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open('rb') as source:
        while chunk := source.read(65536):
            digest.update(chunk)
    expected = json.loads((ROOT / 'experiments/frozen-suite-v2-bindings.json').read_bytes())
    suite = json.loads((ROOT / 'experiments/frozen-suite-v2.json').read_bytes())
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive members')
        if any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):
            raise ValueError('Unsafe archive member name')
        if sum(info.file_size for info in archive.infolist()) > 513 * 1024**2:
            raise ValueError('Oversized experiment archive')
        manifest = json.loads(archive.read('SNAPSHOT.json'))
        if set(names) != set(manifest['files']) | {'SNAPSHOT.json'}:
            raise ValueError('Snapshot inventory mismatch')
        for name, item in manifest['files'].items():
            member_hash, size = hashlib.sha256(), 0
            with archive.open(name) as stream:
                while chunk := stream.read(65536):
                    member_hash.update(chunk)
                    size += len(chunk)
            if member_hash.hexdigest() != item['sha256'] or size != item['bytes']:
                raise ValueError(f'Snapshot payload mismatch: {name}')
        arms = {}
        for arm in ('baseline', 'qualified_evidence'):
            agent = archive.read(f'artifacts/{arm}/agent.yaml')
            if hashlib.sha256(agent).hexdigest() != expected[arm + '_agent_sha256']:
                raise ValueError(f'Unexpected {arm} policy')
            journal_path = f'artifacts/suite-{arm}.jsonl'
            rows = []
            if journal_path in names:
                journal = [json.loads(line) for line in archive.read(journal_path).decode().splitlines()]
                if journal[0]['task_ids'] != suite['task_ids']:
                    raise ValueError('Unexpected task list')
                if journal[0]['agent_config_sha256'] != expected[arm + '_agent_sha256']:
                    raise ValueError('Journal policy identity differs')
                rows = [row for row in journal if row['event'] == 'task_finished']
                if [row['task_id'] for row in rows] != suite['task_ids'][:len(rows)]:
                    raise ValueError('Completed tasks are not a prefix of the frozen suite')
            for row in rows:
                patch_path = f"artifacts/results/{arm}/patches/{row['task_id']}.patch"
                if row.get('execution_status') == 'completed':
                    patch = archive.read(patch_path)
                    if hashlib.sha256(patch).hexdigest() != row['patch_sha256']:
                        raise ValueError('Generated patch identity differs')
            arms[arm] = {'recorded_tasks':len(rows),
                         'resolved':sum(row.get('resolved') is True for row in rows),
                         'evaluation_errors':sum(row.get('resolved') is None for row in rows),
                         'rows':rows}
        run = json.loads(archive.read('run-manifest.json'))
        source = json.loads(archive.read('embedded-sources.json'))
    return {'archive_sha256':digest.hexdigest(), 'files_verified':len(manifest['files']),
            'run_status':run['status'], 'source_pack_sha256':source['pack_sha256'],
            'complete_task_accounting':all(v['recorded_tasks'] == len(suite['task_ids']) for v in arms.values()),
            'arms':arms, 'scope':'Artifact integrity and public training screening; not proof of patch correctness or isolation'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive), indent=2))
