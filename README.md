# Gemma 4: repair, validation and recovery

Experiments for the [Gemma 4 Developer Agent competition](https://www.kaggle.com/competitions/gemma-4-developer-agent).

The starting point was a failure on `rich_2725`. The agent found the relevant
code, damaged it with a broad edit, then spent its remaining budget trying to
repair the resulting mess. A checkpoint policy recovered the fix but left a
helper script in the patch. Adding a final diff check removed that script and
kept the passing source change.

That case led to the current question: **when an agent undoes an edit, which of
its conclusions should it reconsider?** Restoring a file does not necessarily
correct a plan based on the discarded version. The next experiments separate
workspace restoration from explicit retraction of those conclusions.

## Latest checkpoint — 24 October 2026

The fresh six-task comparison completed in Kaggle Version 6: **1/6 resolved in both arms**, on the same Rich task, with **9/12 empty patches**. Guarded edit tools showed no resolution gain. All twelve rendered rows and the remaining archive-audit limit are in the [run record](results/frozen-guarded-tools-v3-kaggle-run-2026-10-24.json). The [competitive review](research/competitive-review-2026-10-24.md) compares public entries, model evidence, training methods and evaluator-calibration risks. The completed [CPU reference controls](results/gold-preflight-2026-10-24.json) passed only **3/6 reference patches**; all six empty patches failed. Diagnose these failures before further policy tuning. CPU/GPU image equivalence is not established, and the frozen actor denominator stays unchanged. A [31B prompt-only pair](experiments/concise-policy-pair-v1/manifest.json) is prepared but not validated or run.

## Experiments

Snapshot: 23 October 2026. No model training or competition submission yet.

| Experiment | Observations | Record |
|---|---|---|
| Initial 12B smoke, four L4s | Three adaptive runs on `rich_2725`: baseline failed; recovery passed; recovery with a final diff check passed with only `rich/table.py` changed | [Results](results/official-smoke-2026-10-21.json) |
| Six-task screen | Complete paired comparison: 0/6 resolved in each arm. The downloaded archive and all 89 payload hashes were verified. Trace review points to missed edits, malformed patches and absent test runs | [Findings](research/frozen-screening-v2-findings.md), [verified rows](results/frozen-screening-v2-verified-2026-10-22.json) |
| Edit-interface pilot | Pinned Python 3.12 Version 3 completed: guarded tools alone resolved 1/2 previously inspected training tasks; adding edit/check instructions resolved 0/2, with two empty patches after timeouts. A Kaggle CPU audit verified 38 transferred payloads and four task traces; the raw ZIP and three omitted bytecode files remain unaudited | [Frozen protocol](experiments/tool-interface-pilot-v1.json), [run record](results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json) |
| Recovery support ledger | Six checks and a constructed corruption/restoration case passed on Kaggle CPU in 28.6s. Downloaded archive verified against all 56 member hashes | [Lab record](results/recovery-ledger-lab-kaggle-2026-10-22.json) |

The smoke runs all used one training task, with each policy informed by the
previous failure. The CPU lab checks bookkeeping with manually declared support
links. Neither establishes a repair improvement on unseen tasks. The six-task
screen did not improve resolution. The recovery intervention is still a proposal. The edit-interface pilot suggests
that exposing guarded tools can produce a valid repair on one familiar task,
while the additional instruction did not help on these two runs. This is an
adaptive diagnostic with fixed arm order, not an estimate of general performance.
Kaggle's dataset copy passed checks for its 38 transferred payloads and all four
journals/traces. It omitted three bytecode files and the original ZIP, so the
41-member archive digest remains unverified. This transfer limit need not block
freezing a fresh task set; preserve it in any claim about archive integrity.

## Reading the project

- [Research notes and papers](research/README.md): findings, limitations and the decisions they led to.
- [Experiment protocol](docs/experiment-protocol.md): task split, controls, budgets and commands.
- [Notebooks and saved runs](notebooks/README.md): runnable files, executed exports and backup hashes.
- [Recovery ledger](docs/support-ledger.md): what the instrument checks and what it cannot infer.
- [Competition guide](docs/competition-guide.md) and [runtime notes](docs/runtime-recovery.md): submission requirements and the working Kaggle environment.

The research index includes the [local ML/DL note synthesis](research/local-notes-synthesis.md)
and [PDF inventory](research/local-notes-manifest.json). The original notes stay local.

## Run locally

Python 3.10+ is sufficient for the CPU checks:

```text
python -m unittest discover -s tests -v
python -m scripts.recovery_ledger_lab
python -m scripts.build_source_register --check
```

The official GPU runner needs the pinned Kaggle environment described in the
runtime notes. Keep competition inputs, scorer answers, model weights and
credentials outside Git. The repository is private; reviewer access needs to be
arranged through a permitted competition channel.

## Dates

| Milestone | UTC | India (IST) |
|---|---|---|
| Optional paper submission | 12 Nov 2026, 23:59 | 13 Nov 2026, 05:29 |
| Main entry and team merger | 25 Nov 2026, 23:59 | 26 Nov 2026, 05:29 |
| Main final submission | 2 Dec 2026, 23:59 | 3 Dec 2026, 05:29 |

Check the competition website for any changes to these dates.
