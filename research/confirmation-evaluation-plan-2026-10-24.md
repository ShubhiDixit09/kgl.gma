# Verify improvement beyond the repeatedly inspected six tasks

The current improvement hypothesis is that the existing concise 31B policy reaches useful source edits more reliably and sooner than the existing verbose 31B policy. This is a prompt comparison, not a new architecture or a claim of novelty. The V18 concise control completed all six tasks and repaired `fastapi_11194`, `rich_3905` and `requests_7205` (3/6). The earlier V14 verbose arm repaired the latter two (2/6). These are development observations from different runs, not a concurrent verbose/concise causal comparison. The full V18 recovery comparison is still incomplete.

Repeated failures still produce scratch-only patches. Adding more emphatic instructions to the same tasks is weak evidence of progress: older policies already requested early edits and budget checks. The immediate next step is a larger frozen comparison of the two existing policies, before choosing another mechanism or training objective.

## Frozen panel

Version 20 completed metadata-only selection on CPU in 24.6 seconds, before reference calibration. `experiments/confirmation-panel-v1/manifest.json` fixes the 24 task IDs, selector seed, metadata identity and known exposure exclusions. It selects eight tasks per eligible repository: FastAPI, Rich and Requests. Thirteen known inspected IDs are excluded. Selection uses no problem statements, reference patches, protected tests or repair outcomes.

The remaining source data has no tasks from a repository outside the known exposed repositories. This panel therefore tests task variation within familiar repositories. It does not establish repository transfer or absence of model pretraining contamination. The exposure registry is explicit but not certified exhaustive.

## Calibration before interpretation

Version 21 runs all 48 empty/reference controls on CPU using the existing V3 subprocess environment. The only changes from the prior calibration notebook are the task list and its identity binding, output prefix, and scalar console logging. The environment, reference-patch path, verifier and timeouts stay unchanged. Private diagnostic text remains in private output and must never enter an actor archive.

Do not replace a failed reference control with another task. Keep all 24 in the primary model denominator; report the reference-passing subset separately. Missing results remain unknown. An empty control may bypass parts of verification, and passing references do not prove parity with the hidden Docker scorer.

## Exact policy comparison, prepared but not launched

`notebooks/confirmation-policy-pair-v1-2026-10-24.ipynb` and `experiments/confirmation-panel-v1/policy-protocol.json` bind:

- Verbose 31B: `d5eeed34526faa4dfff7d2f12fd87986f60727a738de6d50bdffc2ac1477cd6b`.
- Concise 31B: `2fe28be523d3ce03b0457cc6a68f9c2776017c8ffa747d8aba2c886d345ea3b8`.
- Identical evaluation bytes: `0dcc4dcdbe0463e0ad3c26a2697d8e2a4ad04b866468b9bbd01e07240d666649`.

Only instructions differ. The builder checks every other agent field and the exact evaluation bytes. Both policies have already passed official validation in earlier runs. The notebook retains the existing source pack and V3 environment byte-for-byte, uses one shared 31B server, and records each arm separately. All four generated cells compile, and the archive auditor successfully reads the new bindings.

Use five minutes, 40 calls, 60 turns and 90-second actor commands per task, with separate 300-second local verification. Maximum nominal actor time is four hours across 48 runs; local verification and setup add wall time. Recheck remaining L4 quota before launching. Review current V18 and calibration results first, and avoid a duplicate interactive GPU session.

Fixed verbose-first arm order, one seed, familiar repositories and correlated tasks limit inference. Report the paired task outcomes, missing results, empty patches and recorded duration/calls. A lower retry count or shorter run is not by itself a repair gain. Do not add the two policies' successes as if an oracle ensemble were a runnable submission.

## After this panel

Do not tune a policy using confirmation failures and continue calling the same tasks untouched. Once used, add them to the exposure registry. If concise survives this comparison, prepare its exact archive as a separate candidate; do not silently replace the validated V19 baseline. If it fails, diagnose source-edit versus verification failures before adding stages, tools or training. Longer prompts and larger models are hypotheses whose added cost must earn more resolved tasks.

No official leaderboard submission or score is established by this work. The public-sharing/license approval remains a separate submission-readiness item; it does not block these authorized private experiments.
