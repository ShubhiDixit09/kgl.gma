"""Conservative ZIP envelope checks; NOT the official YAML/compiler validator."""
import argparse
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOTS = {"agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"}
EXTENSIONS = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
MAX_BYTES = 3 * 1024**3


def check_archive(path):
    errors = []
    names = set()
    total = count = yaml_count = 0
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name = entry.filename
            parts = name.rstrip("/").split("/")
            if (
                not name or name.startswith("/") or "\\" in name or ":" in name
                or any(part in ("", ".", "..") for part in parts)
                or any(ord(char) < 32 for char in name)
            ):
                errors.append(f"Unsafe archive path: {name!r}")
            if name in names:
                errors.append(f"Duplicate member: {name}")
            names.add(name)
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode):
                errors.append(f"Symlink forbidden: {name}")
            if entry.flag_bits & 1:
                errors.append(f"Encrypted member: {name}")
            if entry.is_dir():
                continue
            count += 1
            total += entry.file_size
            extension = PurePosixPath(name).suffix.lower()
            if extension not in EXTENSIONS:
                errors.append(f"Unsupported extension: {name}")
            if extension in {".yaml", ".yml"}:
                yaml_count += 1
                if entry.file_size > 50 * 1024**2:
                    errors.append(f"YAML exceeds 50 MiB: {name}")
        actual_roots = ROOTS.intersection(
            entry.filename for entry in archive.infolist() if not entry.is_dir()
        )
        if len(actual_roots) != 1:
            errors.append("Require exactly one recognized root agent config")
        if total >= MAX_BYTES:
            errors.append("Unpacked submission must be below 3 GiB")
        if count > 10_000 or yaml_count > 1_000:
            errors.append("File-count or YAML-count limit exceeded")
        # Read CRCs only after bounding decompressed bytes and rejecting paths.
        if not errors:
            bad = archive.testzip()
            if bad:
                errors.append(f"CRC failure: {bad}")
    return {"files": count, "unpacked_bytes": total, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    result = check_archive(args.archive)
    print(result)
    print("Still required: official schema, includes, skills, model and runtime validation.")
    raise SystemExit(1 if result["errors"] else 0)


if __name__ == "__main__":
    main()
