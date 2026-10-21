# First falsifiable experiments

The first operational experiment has now been measured. Later experiments remain
plans until their frozen evaluations are run. Local CPU checks validate data
preparation and the ZIP envelope; only the result explicitly recorded below used
the official inference and grading stack.

## What the first audit established

The downloaded public manifest contains 129 unique task IDs and 127 distinct
repository/base-commit pairs. Two pairs of tasks share snapshots; splitting each
task independently could place the same code state in training and development.
Our deterministic pilot groups those snapshots, giving 107 training and 22
development tasks. This is a within-repository pilot, not a generalization claim.

| Repository | Tasks |
|---|---:|
| FastAPI | 67 |
| Rich | 48 |
| Requests | 13 |
| HTTPX | 1 |

Source manifest SHA256:
`e4b3fd60f69dbc2b9213e54eeb9636db78aefe92c1d06269d73d9f5f8f3c8ad6`.

The local split file remains with the competition data. Its deterministic recipe
is versioned in `scripts/prepare_tasks.py`. Do not tune on the development tasks
and then continue describing them as untouched. Grouped snapshots still permit
related issues and historical model contamination; a fresh licensed repository
set will be needed for stronger claims.

## Experiment 0: operational feasibility

Use a small fixed training-only smoke set. Run the official sample, then the
generated bash-tool baseline. Confirm schema compilation, model loading, tool
calls, patch capture and official grading. Record startup, sandbox setup and
agent time separately. Confirm no gold patch or test patch is accessible from
the agent's filesystem or context.

`scripts/build_pilot.py` generates paired draft agents with the same base model,
tools, sampling and budgets. Its default 12B choice is a profiling candidate,
not an empirically selected best model. Compare other allowed bases separately.
The five-minute task cap is also a pilot setting: 120 serial tasks would consume
ten hours of agent time, leaving only two hours for setup and other overhead.
Neither that arithmetic nor concurrent execution guarantees the 12-hour limit.

### 21 October official-stack measurement

The host starter ran Python 3.12.13 on four L4 GPUs with the 12B allowed base.
Cold vLLM startup took 519.655 seconds. Three sequential runs used the same public
training task (`rich_2725`), seed, temperature, model, 40-tool limit, five-minute
limit, and official evaluator. The latter two policies were designed after reading
the preceding failure, so this is adaptive development rather than a randomized or
unbiased comparison.

| Policy | Resolved | Exit | Tools | Seconds | Changed paths |
|---|---:|---:|---:|---:|---|
| Minimal baseline | no | 1 | 40 | 316.422 | `rich/table.py` |
| Checkpoint/recovery | yes | 0 | 32 | 303.259 | `fix_table.py`, `rich/table.py` |
| Recovery + hygiene gate | yes | 0 | 37 | 303.257 | `rich/table.py` |

The first agent found the relevant block early but exhausted its budget repairing
malformed reproducers and a broad `sed` edit. The recovery policy produced the
correct source change but leaked its editing helper into the patch. The hygiene gate
removed that artifact and retained a passing source-only patch. This establishes a
real failure mechanism and an operational candidate policy on one case; it does not
estimate average resolution rate. Freeze the candidate before the next multi-task
evaluation and count every failure, timeout, and invalid patch.

The machine-readable record, exact configuration hashes, patch hashes, package
versions, and limitations are in
`results/official-smoke-2026-10-21.json`. Notebook stdout redirection did not capture
the harness's Rich console, so the empty transcript hashes were rejected as trace
evidence rather than presented as logs.

Before inspecting any further task statements, a six-task repository-stratified
training suite was frozen in `experiments/frozen-suite-v2.json`. It excludes the
development split and `rich_2725`, uses distinct repository snapshots, and compares
the hygiene-gated policy with and without qualified evidence under equal budgets.
All six tasks in both arms must be retained. This is a screening suite, not enough
independent tasks for a robust performance estimate.

## Experiment 1: qualified evidence versus ordinary repair

**Provenance correction, 22 October 2026:** the condensed COMMON instruction in
the first builder revision was not byte-identical to the measured hygiene policy.
Use `python -m scripts.build_pilot --measured-baseline --output <new-directory>`
for the frozen screening suite. Its baseline config SHA256 is
`1d8aee5b7d656dd8fefe5355d04bb7a284769a457c94bbcbc2001af99e0bcb91`.
`kaggle_smoke.prepare_agent('baseline')` and
`kaggle_smoke.prepare_agent('qualified_evidence')` use the same recovered config.
Include the versioned experiments/measured-smoke-2026-10-21 directory when copying
the repo into an offline notebook. Config recovery verifies against the original
notebook result hashes. It does not recover kernel state or missing trace files.

Change only the prompt intervention: an issue-grounded behavioral claim, a
baseline-qualified frozen reproducer when cheap, and one valid neighboring case.
Both arms get identical tool, time and token caps. Extra tests must fit within
those caps. Neither arm sees gold; only the separate official scorer does.

This is a baseline for the research hypotheses, not a new algorithm. ExecCritic,
TestGRAD and related work already motivate independent or discriminating tests.
A prompt comparison alone cannot establish those papers' mechanisms.

Record for every task and seed:

- Resolved boolean from the official grader; valid unsuccessful and failed runs.
- Elapsed setup/inference/grading time separately; input/output tokens, tool calls.
- Reproducer attempted, clean baseline assertion failure versus setup failure,
  repeated stability, source of expected behavior and collateral-test outcome.
- Patch size, source paths changed, truncation, compaction and timeout indicators.

Report paired wins/losses and resolution differences, repository-specific results,
and paired uncertainty intervals. With only 22 development tasks, even one task
changes the score by 4.55 percentage points. Do not interpret small differences
as robust gains. Repeated seeds do not create new independent issue instances.

## Experiment 2: isolate candidate selection

If generation has sufficient oracle coverage, freeze an equal-budget candidate
pool. Compare existing-test selection, independent frozen generated tests,
disagreement-targeted tests, and validity/invariance qualification. Keep candidate
order randomized and tests/candidates/costs logged. Label correctness using the
offline official scorer, never a model's opinion.

Measure false rejection of correct patches and selection regret relative to
oracle candidate coverage. This distinguishes "better candidate generation" from
"better verification." Disable hard rejection when uncertain tests harm selection.

## Local commands

Run from the repository root with Python 3.10+:

```powershell
python -m unittest discover -s tests -v
python scripts/prepare_tasks.py data/official/tasks.jsonl --output data/prepared/pilot-v1
python -m scripts.build_pilot --output data/pilots/v1
python scripts/preflight_archive.py data/pilots/v1/baseline.zip
```

Output directories must be new to prevent silent experiment-input replacement.
Keep the original manifest mounted only in the scorer. The allowlisted
`observations.jsonl` is for our runner; it is not a replacement for the complete
manifest the official evaluator requires.

ZIP checks do not validate YAML schemas, include recursion, skill constraints,
single-model consistency or runtime behavior. Run the official validator before
upload. No paid compute or competition submission has been initiated.

## Recovery research follow-up

The 22 October [research extension](../research/recovery-research-2026-10-22.md)
reviews nine additional primary papers and documents close overlap with
buggy-state replay, error lifecycles and dependency-guided memory rollback.
The [factorial recovery design](../experiments/recovery-factorial-v1.json) is
design-only. It does not replace or change the frozen six-task screening suite.
Its checkpoint comparison requires a verified continuation interface and a
separate end-to-end deployment evaluation before it could support a claim.
