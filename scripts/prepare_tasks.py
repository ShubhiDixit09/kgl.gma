"""Audit public tasks and export allowlisted observations for a local runner.

Outputs remain local. The official grader still needs the original full manifest.
This is a data boundary, not a sandbox: never mount the source manifest in an agent.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re


OBSERVATION_FIELDS = (
    "instance_id", "repo", "base_commit", "problem_statement", "hints_text"
)


def prepare(rows):
    observations = []
    seen = set()
    groups = defaultdict(list)
    repos = Counter()
    for row in rows:
        task_id = row.get("instance_id")
        if not isinstance(task_id, str) or not task_id or task_id in seen:
            raise ValueError("Missing or duplicate instance_id")
        seen.add(task_id)
        for key in ("repo", "base_commit", "problem_statement"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"{task_id}: missing/non-string {key}")
        if not re.fullmatch(r"[0-9a-f]{40}", row["base_commit"]):
            raise ValueError(f"{task_id}: invalid base_commit")
        if not isinstance(row.get("hints_text", ""), str):
            raise ValueError(f"{task_id}: non-string hints_text")
        # An allowlist prevents new scorer fields silently crossing the boundary.
        observations.append({key: row.get(key, "") for key in OBSERVATION_FIELDS})
        groups[(row["repo"], row["base_commit"])].append(task_id)
        repos[row["repo"]] += 1
    if not observations:
        raise ValueError("Empty task manifest")
    # A deterministic pilot split; related snapshots never cross partitions.
    # This is within-repository validation, NOT unseen-repository evaluation.
    split = {"train": [], "development": []}
    for (repo, commit), ids in sorted(groups.items()):
        digest = hashlib.sha256(f"gemma-pilot-v1:{repo}:{commit}".encode()).digest()
        partition = "development" if int.from_bytes(digest[:8], "big") % 5 == 0 else "train"
        split[partition].extend(sorted(ids))
    for ids in split.values():
        ids.sort()
    audit = {
        "task_count": len(observations),
        "repository_counts": dict(sorted(repos.items())),
        "unique_repository_base_commits": len(groups),
        "shared_snapshot_group_sizes": sorted(
            len(ids) for ids in groups.values() if len(ids) > 1
        ),
        "pilot_split_counts": {key: len(ids) for key, ids in split.items()},
        "observation_fields": list(OBSERVATION_FIELDS),
        "limitations": [
            "Allowlisting removes gold fields, not potential answer clues in issue/hints.",
            "Snapshot grouping does not remove related issues or historical contamination.",
            "Pilot split is within repositories; report held-out repository results separately.",
            "One HTTPX task cannot support a reliable repository-level estimate.",
            "Agent process must not have filesystem access to the original scorer manifest.",
        ],
    }
    return observations, split, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.tasks.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    observations, split, audit = prepare(rows)
    audit["source_sha256"] = hashlib.sha256(raw).hexdigest()
    # Refuse overwrite so a prior experiment's inputs cannot change silently.
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "observations.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in observations),
        encoding="utf-8",
    )
    for name, value in (("pilot_split.json", split), ("audit.json", audit)):
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
