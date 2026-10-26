---
name: bounded-repo-context
description: Locate current repository source, definitions and text references when issue identifiers need context. Use for initial localization or a stalled narrow search.
---

Use `run_skill_script` with `skill_name="bounded-repo-context"`,
`file_path="scripts/retrieve_context.py"` and an `args` list:
`["--root", "/absolute/repository/root", "--query", "issue identifiers", "--top-k", "6"]`.

Pass the observed absolute Git repository root. Skill scripts run from a temporary
directory, so `.` is not the target repository. Get the root with `run_command`
and `git rev-parse --show-toplevel` if it is not already known.

Use identifiers or a concise issue description; do not pass patches, test labels
or grading metadata. Read candidate source and its relevant caller before editing.
Scores are lexical hints, not evidence that a file needs changing. Check truncation
and incomplete-scan flags. If results are unhelpful, use one narrower query or the
ordinary repository tools; avoid repeated broad retrieval. Reread after edits;
hashes describe only the bytes read during that call. The helper changes no files.
