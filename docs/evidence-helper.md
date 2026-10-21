# Revision-scoped execution evidence

`agent_tools/evidence.py` is an experimental sandbox helper, not a patch scorer.
It records the command argv, repeated execution status, output digests and hashes
of explicitly declared source files and separately declared probe artifacts. A
later check detects edits, additions and deletions in those inputs. Changes that
persist until the endpoint hash are flagged; temporary edits restored before
hashing cannot be detected by this mechanism.

The distinction matters after context compaction: "a test passed" may refer to an
earlier patch. This helper provides factual revision bookkeeping. It cannot decide
whether the test expresses the intended behavior. Every semantic verdict remains
`unresolved`, even for a stable exit-zero command.

Example inside a task sandbox, with this script made available through an allowed
Python skill:

```bash
python /path/to/evidence.py --root /workspace --record /tmp/evidence-01.json --files library/core.py --artifacts /tmp/reproducer.py -- python /tmp/reproducer.py
python /path/to/evidence.py --root /workspace --record /tmp/evidence-01.json --check
```

Records must live outside the repository and are created exclusively; use a new
record path per observation. At most three repetitions and 30 seconds per command
are permitted. Output is spooled to temporary files; hashing reads at most one MiB
per stream, and a separate seek captures the true final 1,500 bytes. Overflow or
timeout prevents a stability claim. The enclosing
harness remains responsible for disk/process/resource containment.

The caller must declare the reproducer and any fixture/helper artifacts whose
identity matters. An unchanged command string does not freeze its implementation.
File-scope freshness does not cover undeclared imported dependencies, packages, environment
variables, files omitted from scope, external state or a valid behavioral oracle.
An unknown dependency scope must remain uncertain. Repetitions and hashing consume
the same task budget. A fresh failing assertion is an observation, not evidence
that the candidate is incorrect without justified expected behavior. Internal
elapsed time includes both endpoint hashes and the repeated commands; Python
startup, serialization and harness overhead must still be charged externally.

The closest research mechanisms and the proposed equal-cost controls are in
`research/budget-and-context-extensions.md`. The helper has unit checks for stale
content, scope mutations, added/deleted files, timeouts and invalid scopes. It has
not yet demonstrated a Gemma repair gain or been added to a competition bundle.
