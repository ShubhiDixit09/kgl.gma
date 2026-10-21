# Archived experiments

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
