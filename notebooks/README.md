# Notebooks and run records

## Environment V3 calibration and matched model run — 24 October 2026

[V13](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361774217) completed in 336.6 seconds: reference patches pass 4/6, empty patches pass 0/6. The explicit local source-layout correction now wraps actor and scorer subprocess calls. Requests imports from each snapshot's `workspace/src/requests`; `requests_7205` passes its reference control. `fastapi_14266` and `requests_6757` remain uncalibrated. [Scalar outcomes and import provenance](../results/environment-v3-controls-2026-10-24.json). All 60 local CPU tests pass. This is evaluation calibration, not agent accuracy or proof of hidden Docker equivalence.

[V14](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361776511) is running the [matched 12B/31B comparison](model-comparison-v2-environment-v3-2026-10-24.ipynb) on four L4 GPUs. Both exact configurations passed official validation; the source pack and explicit environment identity were logged, and initial backup ZIPs were written. Model startup and task outcomes are pending. Policy, task order, seed and budgets are held fixed; model size changes. All six inspected development tasks remain in the denominator, with two reference-failing tasks flagged. No official leaderboard submission or score is established. Historical notebook versions remain immutable.

## Evaluation provenance diagnosis — 24 October 2026

Versions 9–12 inspected the actual official wheel, captured private verification output, and tested an explicit local environment correction. [V10](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361765827) reproduced 3/6 reference passes and officially validated both 31B declarations without loading weights. [V11](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361769669) confirmed Requests resolves to global dist-packages and that the official editable/dependency installers return immediately in subprocess mode. [V12](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361771307) adds a repository's src directory to scoring PYTHONPATH: the requests_7205 reference passes, while its empty control still fails. [Full focused record](../results/source-layout-control-v2-2026-10-24.json).

This is a scorer-only local environment correction, not an agent gain or hidden-Docker parity claim. Revalidate the full task suite and align actor imports before running the [prepared matched model comparison](model-comparison-v1-2026-10-24.ipynb). Missing inline_snapshot/httpbin and an expired certificate remain diagnosed limitations. Private test logs and reference patches stay out of GitHub. All 56 CPU tests pass.

## Fresh guarded-tools screen — completed 24 October 2026

[Version 6](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361572156) completed in 3,839.5 seconds. Both frozen agents resolved 1/6, on `rich_3905`; nine of twelve patches were empty. The guarded arm also included an unsuccessful scratch-only patch on `fastapi_11194`. No resolution improvement was measured. [Full rendered rows and archive audit status](../results/frozen-guarded-tools-v3-kaggle-run-2026-10-24.json).

The [corrected runnable notebook](frozen-guarded-tools-v3-2026-10-24.ipynb) and [CPU packaging check](../scripts/preflight_frozen_notebook.py) preserve both agent hashes. The [archive auditor](../scripts/audit_guarded_suite.py) verifies policy, budget, embedded source and patch identities and keeps missing outcomes in the denominator. All 49 CPU tests passed after these additions. The [reference-patch preflight](../scripts/gold_preflight.py) is scorer-only, uses no model, and must stay out of actor packs; [Version 8](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361692557) reported all twelve controls: references passed on `fastapi_11194`, `rich_3063`, and `rich_3905`, and failed on `fastapi_14266`, `requests_7205`, and `requests_6757`. All empty patches failed. [Full control record](../results/gold-preflight-2026-10-24.json). The draft selected the original environment, while the viewer labels it Latest Container Image; recorded Python is 3.12.13. CPU/GPU image equivalence is unproven. Version 7 failed before controls on a missing GPU diagnostic binary; Version 8 guards that probe. Failed positive controls require diagnosis, not retroactive task exclusion.

## Edit-interface pilot, 22 October

`tool-interface-pilot-v1-2026-10-22-r1.ipynb` is a self-contained offline
diagnostic built by `scripts/build_tool_interface_notebook.py`. It carries the
exact two agent configs, protocol, source code and the traced reason for this
test. The first arm adds the official guarded `read_file` and `edit_file`
tools to the measured hygiene policy. The second keeps those tools and changes
only the edit/check instructions. Both revisit `requests_7433` and `rich_3894`,
which were already inspected in the six-task screen. Arm order is fixed; this
is an adaptive public-training pilot, not independent validation.

Two versions of a newly created Kaggle notebook failed before the bootstrap:
[Version 1](https://www.kaggle.com/code/shubhidixit06/gemma-4-edit-interface-pilot?scriptVersionId=361024579)
and [Version 2](https://www.kaggle.com/code/shubhidixit06/gemma-4-edit-interface-pilot?scriptVersionId=361025502)
both stopped at the first cell's Python 3.12 assertion. The first traceback
included a long encoded line after the failing assertion, which initially
obscured the cause. The revision splits that line into 4,096-character chunks
and logs the digest before checking it, but the new notebook's original
environment used Python 3.13.15 according to the exported notebook metadata.
Neither run evaluated a
model or task.

The failed executed exports are saved as
`tool-interface-v1-failed-kaggle-361024579.ipynb` (SHA256
`3095e789f33d28b31627a23627ddd8433a3e8eb188eb312d9e1fb69ee4e8de58`)
and `tool-interface-v2-failed-kaggle-361025502.ipynb` (SHA256
`aca3e007ddf93eddc2293a11333cf590ced6ec3fd9cb031cb0457061ffa66da2`).

The same revision was imported into the already proven notebook with the
explicit 1 July 2026 Python 3.12 pin. Kaggle accepted it as that notebook's
Version 3, named `Pinned 3.12 edit-interface pilot`, on four L4 GPUs, with
internet off and the competition, wheelhouse and quantized 12B Gemma V2 inputs
attached. The [current Version 3](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361025846)
and the [run record](../results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json)
tracks completion and artifact verification. The revision's SHA256 at import
was `34192173b1dd126027208642d0a25fac38bbf667f3830792983d6e1194b123e5`;
the embedded source-pack SHA256 was
`74107389402d7aaacb683233e57e77de1944bcfc11e541ccfd7ca19c68ab7af3`.
Version 3 completed successfully on Kaggle in 1,599.7 seconds. The rendered
notebook reports 1/2 resolved for `tools_only` and 0/2 for `guided_edits`.
`tools_only` made nonempty source patches on both tasks; `rich_3894` resolved.
`guided_edits` used all 40 calls and the five-minute limit on both tasks,
leaving empty patches. These are already-inspected public training tasks in a
fixed arm order; no held-out improvement is implied. The [run record](../results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json)
contains all four rendered rows and patch hashes.

The Output tab exposes `gemma-tool-interface-latest.zip` (174,505 bytes), and
the final notebook output prints SHA256
`bfff1e0e83a943f1862d6cd164116866566f452757340e5bd012600de2023042`.
The original archive bytes were not transferred. Kaggle copied its expanded
output into a [private dataset](https://www.kaggle.com/datasets/shubhidixit06/gemma-edit-interface-v3-audit-source).
A separate [CPU audit Version 1](https://www.kaggle.com/code/shubhidixit06/gemma-edit-interface-version-3-archive-audit?scriptVersionId=361506073)
completed successfully: 38 transferred payloads passed size/SHA-256 checks,
both agent identities and all four task journals, patches and traces were
checked. The dataset omitted three Python bytecode files and the raw ZIP.
The [partial audit record](../results/tool-interface-pilot-v1-partial-audit-2026-10-23.json)
gives exact tool counts and test invocations. The original 41-member archive
and ZIP digest remain unaudited; `python -m scripts.audit_tool_interface_backup
<gemma-tool-interface-latest.zip>` needs the raw archive. Preserve Version 3.

On 23 October, [Version 4](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361498758) was Quick Saved as `Pilot results and audit checkpoint`. It adds a Markdown result and audit checkpoint to the Kaggle notebook without rerunning the GPU experiment. Version 3 remains the executed evidence; Version 4's quick save is not a new model evaluation.

## Frozen guarded-tools screen, 23 October

A [CPU selector notebook Version 1](https://www.kaggle.com/code/shubhidixit06/gemma-fresh-task-freeze?scriptVersionId=361508322)
froze [six fresh public-training tasks](../experiments/frozen-guarded-tools-suite-v3.json)
from distinct repository snapshots, two each from FastAPI, Rich and Requests.
It excluded all seven previously inspected task IDs before their new issue
statements were read. The paired agents are the exact measured three-tool
hygiene policy and the unchanged five-tool guarded policy from the pilot.

The pinned notebook's [Version 5](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=361511102),
`Frozen guarded-tools suite V3`, was launched with Save & Run All on four L4
GPUs, original Python 3.12 environment and internet disabled. It runs all six
tasks per arm in fixed order with the same model, seed and task limits.
Version 5 failed during setup after 97.0 seconds with
`ModuleNotFoundError: scripts.preflight_archive`: the bundled
`build_pilot.py` imports a helper that was not in the embedded source pack.
**Zero tasks ran** and there is no policy result. The [attempt record](../results/frozen-guarded-tools-v3-kaggle-attempt-2026-10-23.json)
includes the error and exact correction. Keep the task set and agent hashes
frozen for a corrected run; do not count Version 5 as a failed repair.
The version-specific `gemma-guarded-suite-v3-latest.zip` name protects the
earlier pilot archive.

## Recovery support lab, 22 October

`recovery-ledger-lab-2026-10-22.ipynb` runs the support ledger's six checks and a
small corruption/restoration example. Build it with
`scripts/build_recovery_lab_notebook.py`. It carries its source and research notes,
and needs only CPU and the Python standard library.

After restoring the example's exact source bytes, the old syntax-failure claim
and dependent next-action claim require review, while independent contract support
survives. This is bookkeeping validation with manually declared support edges.
No model acts, no context is erased, and the four-arm recovery experiment remains
unexecuted. See `docs/support-ledger.md` for limitations and the next measurement.

The lab is separate from the Version 2 GPU screen, whose tasks and policies stay
fixed. Local execution and the saved Kaggle run are recorded independently.

Kaggle Version 1 of the private companion completed successfully in **28.6s on
CPU**, run ID **360897385**. All six instrument checks passed. The executed export
is `recovery-ledger-lab-2026-10-22-executed.ipynb`; its SHA256 is
`3adf5f8c6431e7b2b85bd427e92d652bb0b2450585183e4cda84046573863dea`.
The output archive was downloaded through Kaggle's full-output export. Its digest
matched the kernel's printed digest and every one of its 56 payload members
matched `SNAPSHOT.json`. The raw ZIP is retained locally under ignored
`results/raw/`; the compact verified record is
`results/recovery-ledger-lab-kaggle-2026-10-22.json`.

Cloud copy:
https://www.kaggle.com/code/shubhidixit06/gemma-research-recovery-support-lab?scriptVersionId=360897385

## Frozen screening notebook, 22 October

`frozen-screening-v2-2026-10-22-r1.ipynb` runs the two-policy comparison on six
fixed tasks. `scripts/build_screening_notebook.py` bundles the exact policies,
task manifest, source and research records into eight cells. The offline kernel
needs no GitHub credentials. The first cell verifies the source-pack hash.

The comparison is the frozen baseline versus the same policy plus qualified
evidence; it does not implement the untested factorial recovery proposal.
Each task flushes its journal/patch before a hashed ZIP checkpoint is refreshed.
The ZIP preserves copied files and their hashes. It cannot resume a process or
guarantee that Kaggle has retained outputs before the committed run finishes.

Use the existing compatible notebook with its three required input resources,
original 1 July environment (Python 3.12), four L4 GPUs and internet disabled.
Import the new file, save a version, and use Save & Run All for the screening run.
Keep the earlier version intact; do not Run All the old exploratory archive.

The file without `-r1` is the first import candidate, retained for provenance.
Revision 1 includes the prior smoke archive and remaining reviewer-guide targets
in its offline source pack, and records interrupted/failed execution explicitly.
An imported draft and a completed cloud run are separate records.

Kaggle accepted the current revision as **Version 2**, run ID **360894035**, named
`2026-10-22 frozen six-task comparison` using Save & Run All on four L4 GPUs.
The run completed successfully after 3,670.8 seconds. Both arms resolved 0/6
tasks. The original smoke remains Version 1 (360802424). Final observations and
artifact identities are in `results/frozen-screening-v2-kaggle-run-2026-10-22.json`;
the full audited rows and trace diagnostics are in
`results/frozen-screening-v2-verified-2026-10-22.json`.
The live version is
https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=360894035

The completed notebook export is
`frozen-screening-v2-2026-10-22-executed.ipynb`, SHA256
`7a03403904a062e586a2109ac5c375cfa337a54bcb7c80bf2937355f209759f8`.
Kaggle's full-output ZIP was downloaded. Its nested `gemma-screening-latest.zip`
has SHA256 `223fd24b0f9827ab0350f0b2ffd82eec1d3cd01403640ad189df0c1925b9f75a`,
matching the final kernel checkpoint. It is retained locally under ignored
`results/raw/`. Run
`python -m scripts.audit_screening_backup <archive.zip>` to verify the member
hashes, frozen policies, task order and patch hashes without extraction or
execution. The audit verified all 89 payloads and complete task accounting.

## Original smoke archive

`official-smoke-2026-10-21.ipynb` is the unmodified Kaggle Download Notebook
export: 21 cells, 11 containing outputs. It preserves the exploratory cells,
including failed setup attempts. It is an archive, not a clean Run All workflow.
Do not rerun the archive end-to-end: it contains duplicate server startup cells.

Cloud copy: https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke

On 21 October 2026, Quick Save completed and the cloud page showed Private,
Version 1 of 1, run ID 360802424. Version name:
`2026-10-21 preserved three-run smoke`.

Export SHA256: `0c448888dca30a5000d145ee4acecfa1eb09ee975f95ec1b778b166787f84980`.
The source notebook is a fork of Ryan Holbrook's official starter; its original
attribution is retained in the notebook and on Kaggle.

Run `python scripts/audit_notebook_backup.py notebooks/official-smoke-2026-10-21.ipynb`
to check all three saved result records without executing any notebook code.

The exact measured agent configs are recovered in
`experiments/measured-smoke-2026-10-21/`. Run
`python -m scripts.recover_smoke_configs notebooks/official-smoke-2026-10-21.ipynb`
to verify that all three configs reproduce their recorded hashes. The parser
reads only a restricted set of literal assignments; it never executes cells.
The later condensed COMMON prompt is an unmeasured variant, not the successful
smoke policy. `build_pilot --measured-baseline` and `kaggle_smoke.prepare_agent()`
now use the recovered hygiene policy for the follow-up comparison.

## Scope and gaps

The original export retains result summaries and rendered agent traces. Its
standalone `/kaggle/working` files were not recovered: the Output tab listed no
files when inspected. Quick Save preserved the cells, not the session filesystem
or kernel state. No training was run, so there are no trained weights to recover.

Subsequent runs save results and patches after each task. Download and verify
artifacts before stopping a session, and keep the Kaggle version, local copy and
Git record together. Competition inputs, reference answers, credentials and
weights stay outside Git.
