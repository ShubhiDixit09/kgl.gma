# Gemma 4 Developer Agent Research

Research and implementation workspace for [Google's Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent).

**Status, 22 October 2026:** the official Python 3.12/L4 harness has been run with
the allowed 12B Gemma base. A fixed-budget baseline failed one training task; an
adaptive checkpoint-and-hygiene policy then resolved it with only the intended
source file in the patch. This is a development result on one public task, not a
held-out competition score. No model has been trained and no competition submission
has been made by this project.

The committed Kaggle Version 2 is now running the frozen six-task, two-policy
comparison with the new research-informed evidence instruction. Model startup and
both official configuration validations passed; final outcomes are pending. A
separate CPU recovery lab now implements observation/claim support bookkeeping,
including stale support propagation and independent alternatives. Its constructed
case and six focused checks passed locally and in a committed Kaggle CPU run.
The downloaded output archive passed all 56 payload hash checks. No Gemma
improvement is inferred from this instrumentation check.

## Start here

- [Reviewer research guide, bibliography and claim-to-evidence map](research/reviewer-guide.md)
- [Competition rules and submission guide](docs/competition-guide.md)
- [Software engineering agent evidence review](research/agent-literature.md)
- [Verification and compute allocation review](research/verification-literature.md)
- [Preservation conditions and causal debugging](research/causal-verification-extensions.md)
- [Budget, failure recovery and context evidence](research/budget-and-context-extensions.md)
- [New recovery research: workspace restoration and claim retraction](research/recovery-research-2026-10-22.md)
- [Gemma and direct competition prior art](research/gemma-and-competition-prior-art.md)
- [Local notes: concepts, corrections and experiments](research/local-notes-synthesis.md)
- [Local PDF inventory](research/local-notes-manifest.json)
- [Experiment protocol and local commands](docs/experiment-protocol.md)
- [Revision-scoped execution helper](docs/evidence-helper.md)
- [Official-stack recovery notes](docs/runtime-recovery.md)
- [First official-stack measurement](results/official-smoke-2026-10-21.json)
- [Frozen six-task follow-up suite](experiments/frozen-suite-v2.json)
- [Exact recovered smoke configurations](experiments/measured-smoke-2026-10-21/manifest.json)
- [Clean Kaggle screening notebook](notebooks/frozen-screening-v2-2026-10-22-r1.ipynb)
- [Committed Kaggle screening run record](results/frozen-screening-v2-kaggle-run-2026-10-22.json)
- [New recovery support instrument and experimental boundary](docs/support-ledger.md)
- [CPU recovery research notebook](notebooks/recovery-ledger-lab-2026-10-22.ipynb)
- [Completed Kaggle recovery lab and verified backup record](results/recovery-ledger-lab-kaggle-2026-10-22.json)

Our target is a reproducible improvement in repository repair under the actual runtime and submission constraints. A mechanism is a hypothesis until an ablation beats credible baselines with equal compute on unseen tasks.

## Deadlines

| Milestone | UTC | India (IST) |
|---|---|---|
| Optional paper submission | 12 Nov 2026, 23:59 | 13 Nov 2026, 05:29 |
| Main entry and team merger | 25 Nov 2026, 23:59 | 26 Nov 2026, 05:29 |
| Main final submission | 2 Dec 2026, 23:59 | 3 Dec 2026, 05:29 |

The hosts can revise dates. The competition website is authoritative.

## Repository practice

- Commit and push each completed research or implementation milestone.
- Record source versions, exact configurations, task split hashes, seeds and budgets.
- Separate discovery-only search results from sources actually read.
- Keep local reference PDFs, extracted text, competition data, credentials and model weights out of Git.
- Keep gold patches and grading tests separate from all production agent observations.
- The repository is private; code sharing outside the registered team is governed by the competition rules.

The scripts require Python. PDF cataloguing additionally requires `pypdf`. Public rule recovery uses Python's standard library; its internal Kaggle read-only endpoints can change.
