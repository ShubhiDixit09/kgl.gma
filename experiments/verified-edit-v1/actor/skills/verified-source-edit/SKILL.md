---
name: verified-source-edit
description: Read tracked Python implementation lines and make a verified line-range edit when exact old-string replacements are awkward or stale. Reject no-op, stale-source and invalid-syntax edits.
---

Call `run_skill_script` with `skill_name="verified-source-edit"`,
`file_path="scripts/verified_line_edit.py"`, and a list of `args` strings.

1. Read the exact source range with args `--root`, the observed absolute Git
   repository root, `--path`, the relative Python implementation path,
   `--view`, `--start-line`, the first line, `--end-line`, the last line.
   Bounds are inclusive and 1-indexed; request at most 100 lines. Inspect
   `is_truncated` and obtain the `sha256` from this same read.
2. Replace the intended range with the same root/path, `--expected-sha256`, that
   full file hash, `--start-line`, `--end-line`, and `--new-text`, the replacement.
   Pass numeric argument values as strings. Include indentation and line breaks.
   `--dry-run` checks a candidate but does not apply it.
3. Confirm `applied=true` and distinct before/after hashes before claiming an
   edit occurred. `NO_CHANGE`, `STALE_SOURCE` or `INVALID_SYNTAX` means no edit.
   Reread and reconsider; never blindly resend rejected arguments. Test behavior
   with existing focused tests and inspect the final diff before submission.

This helper edits only existing tracked Python implementation files. It excludes
tests, grading assets, symlinks and vendor trees. Python parsing checks syntax,
not correctness. Do not loosen tests or guess an edit just to produce a patch.
Skill execution starts in a temporary directory; `.` is not the target root.
