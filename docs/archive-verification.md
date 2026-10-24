# Verifying model and recovery experiment archives

Use the exact notebook that launched the run as the second argument:

```bash
python -m scripts.audit_policy_experiment /path/to/gemma-model-comparison-v1-latest.zip notebooks/model-comparison-v2-environment-v3-2026-10-24.ipynb
python -m scripts.audit_policy_experiment /path/to/gemma-tool-recovery-v1-latest.zip notebooks/tool-recovery-pair-v1-2026-10-24.ipynb
```

The auditor parses literal bindings in the notebook; it does not execute cells, recorded commands or archive code. It checks every snapshot payload, the embedded source inventory and bytes, the runner-only environment source and identity, exact policy/evaluation config bytes, task order, journal policy binding, and patch hashes and character counts.

An interrupted checkpoint is accepted as incomplete, with unknown/missing outcomes retained in the planned six-task denominator. A run claiming completion with missing task rows is rejected. Exported rows use a scalar-field allowlist; private verification text and command contents are omitted.

The tests include self-consistent snapshots whose policy, environment or patch was changed, duplicated task rows, and false completion claims. Both frozen notebook formats are exercised. All 62 local tests passed after this addition.

These tests use synthetic archive fixtures. They do not audit the actual V14 raw ZIP. No actual model-comparison or recovery archive has been independently transferred and checked by this auditor yet. Exact bytes alone also do not prove the semantic correctness of a repair, grader parity, isolation, or a hidden leaderboard score.

Preserve the raw ZIP privately, compare its digest with Kaggle's final checkpoint, run the auditor against the launch notebook, then publish only the scalar audit report. A later notebook revision must not silently replace the notebook identity that generated an earlier run.

## Notebook-output pinning check (24 October 2026)

The UI Add Notebook Output workflow was tested with the V14 notebook URL including scriptVersionId. It attached V20's latest completed output instead. A separate CPU check verified the transferred confirmation-panel JSON identity, but neither requested experiment ZIP was present. See results/notebook-input-pinning-audit-2026-10-24.json. Do not assume a version in the search URL pins the attached notebook output; verify the actual files and digest before claiming an archive audit. The browser's file-link download helper also could not resolve a URL from Kaggle's selected ZIP download control. Raw V14/V18 audit status remains pending.
