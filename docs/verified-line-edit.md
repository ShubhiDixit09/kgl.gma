# Verified source editing prototype

`agent_tools/verified_line_edit.py` is an independently written Python-only editor for an optional ADK skill. It targets two observed failure classes: tools/scripts that appear to finish without changing source, and retries based on a stale or poorly copied old-string block. It is not a measured repair improvement.

Read 1..100 numbered implementation lines with `--view`; the same byte read supplies the full file SHA-256. Then provide that hash, the inclusive 1-indexed line range and replacement text. The helper rejects stale hashes, no-ops, invalid ranges, invalid Python, oversized or empty files, untracked files, symlinks and test/vendor/grading paths. View output is capped at 12,000 serialized characters with truncation reported. It imports no repository code.

An edit returns `applied=true` only after writing different bytes. `--dry-run` parses the candidate and reports its hash while leaving source alone. A syntax-valid patch still needs focused behavioral tests. A stale rejection means reread/reconsider, not repeat the same call. File mode is preserved. The write uses a temporary file and atomic replacement, preceded by a fresh hash check; this is optimistic protection, not an OS-level compare-and-swap against arbitrary concurrent writers.

Example (values are task-local, not preset answers):

```bash
python verified_line_edit.py --root /repo --path package/module.py --view --start-line 20 --end-line 35
python verified_line_edit.py --root /repo --path package/module.py --expected-sha256 <fresh-file-hash> --start-line 25 --end-line 27 --new-text '<replacement Python lines>'
```

`scripts/build_verified_edit_candidate.py` stages exactly four actor files in `experiments/verified-edit-v1/actor`. It preserves the concise baseline's original instruction and adds only a short usage appendix plus the optional skill. Model, settings, tools and task envelope remain identical. This candidate intentionally contains no retrieval skill, so a future paired test can isolate the edit interface.

Tests exercise actual packaged CLI read/edit calls, source mutation, mode preservation, stale second edits, no-op/syntax rejection, dry runs, source scope and output bounds. The complete project suite passes 70 tests. Full SDK validation and a separate paired repair comparison remain required. Do not include evaluator labels, diagnostic task data or this research documentation in the actor ZIP.
