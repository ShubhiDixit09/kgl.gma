"""Inventory local reference PDFs and extract text for reproducible review.

The source PDFs and extracted text remain local. Only the manifest is versioned.
Requires pypdf. Run from the repository root.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "tmp" / "notes"
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(root.glob("*.pdf"), key=lambda p: (p.stat().st_ctime_ns, p.name), reverse=True)
    entries = []
    for index, path in enumerate(files):
        reader = PdfReader(path)
        pages = [page.extract_text() or "" for page in reader.pages]
        text_path = out / (path.stem + ".txt")
        text_path.write_text("\n\n".join(f"=== PAGE {i + 1} ===\n{text}" for i, text in enumerate(pages)), encoding="utf-8")
        stat = path.stat()
        entries.append({
            "file": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": stat.st_size,
            "pages": len(pages),
            "text_characters": sum(map(len, pages)),
            "created_utc": datetime.fromtimestamp(stat.st_ctime, timezone.utc).isoformat(),
            "modified_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            "priority_latest_four": index < 4,
            "review_status": "text_extracted_not_yet_read",
        })
        print(json.dumps({"file": path.name, "pages": len(pages), "chars": sum(map(len, pages)), "priority": index < 4}))
    (root / "research").mkdir(exist_ok=True)
    (root / "research" / "local-notes-manifest.json").write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
