# Archived experiments

## Recovery support lab, 22 October

`recovery-ledger-lab-2026-10-22.ipynb` is a self-contained seven-cell CPU companion,
built by `scripts/build_recovery_lab_notebook.py`. It embeds the research pack,
the observation/support instruments, six focused tests and a deliberately
constructed corruption/restoration example. Run All passed locally. It requires
no GPU, models, attached competition inputs, internet or third-party packages.

After restoring the example's exact source bytes, the old syntax-failure claim
and dependent next-action claim require review, while independent contract support
survives. This is bookkeeping validation with manually declared support edges.
No model acts, no context is erased, and the four-arm recovery experiment remains
unexecuted. See `docs/support-ledger.md` for limitations and the next measurement.

The running Version 2 screening notebook remains unchanged. The CPU companion is
a separate artifact so instrumentation development cannot alter that frozen run.
Cloud execution status must be recorded separately from the local Run All check.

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

`frozen-screening-v2-2026-10-22-r1.ipynb` is the current clean eight-cell notebook built by
`scripts/build_screening_notebook.py`. It embeds the allowed local source files,
exact measured policies, six-task manifest, reviewer bibliography and original
source ledgers, so the offline Kaggle kernel needs no private GitHub credentials.
The first cell checks the compressed source-pack digest before writing files.

The comparison is the frozen baseline versus the same policy plus qualified
evidence; it does not implement the untested factorial recovery proposal.
Each task flushes its journal/patch before a hashed ZIP checkpoint is refreshed.
The ZIP is a byte-verified artifact copy, not a process-state backup or proof that
Kaggle has retained cloud outputs before the committed run completes.

Use the existing compatible notebook with its three required input resources,
original 1 July environment (Python 3.12), four L4 GPUs and internet disabled.
Import the new file, save a version, and use Save & Run All for the screening run.
Keep the earlier version intact; do not Run All the old exploratory archive.

The file without `-r1` is the first import candidate, retained for provenance.
Revision 1 includes the prior smoke archive and remaining reviewer-guide targets
in its offline source pack, and records interrupted/failed execution explicitly.
Importing a notebook into the editor does not prove that a saved cloud version or
a GPU experiment has completed; record those confirmations separately.

Kaggle accepted the current revision as **Version 2**, run ID **360894035**, named
`2026-10-22 frozen six-task comparison` using Save & Run All on four L4 GPUs.
The original smoke remains Version 1 (360802424). Current observations and artifact
identities are in `results/frozen-screening-v2-kaggle-run-2026-10-22.json`.
The live version is
https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=360894035

After downloading `gemma-screening-latest.zip`, run
`python -m scripts.audit_screening_backup <archive.zip>` to verify the member
hashes, frozen policies, task order and available patch hashes without extraction
or execution. A valid partial archive remains an incomplete experiment.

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

The exported cell outputs contain the result summaries and rendered agent traces.
The stopped session's standalone `/kaggle/working` artifacts have NOT been verified
as saved: the cloud Output tab listed no files when inspected. Do not confuse a
Quick Save of cells with a backup of that filesystem, kernel variables, or `/tmp`.
No training was run, so there are no trained weights to recover.

For subsequent runs, persist results and patches after EACH task, export the
artifact directory while the session is still live, verify the downloaded hashes,
and only then stop the session. Retain a private Kaggle version plus a local copy
and a GitHub commit for each completed milestone. Keep competition input bundles,
reference answers, credentials and weights out of Git.
