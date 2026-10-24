# Competitive review — 24 October 2026

## Decision

The current 12B workflow is an operational baseline, not a competitive result.
The completed fresh screen resolved **1/6 in both arms**, on the same task;
**9/12 patches were empty**. Exposing guarded editing tools did not improve
resolution. The [run record](../results/frozen-guarded-tools-v3-kaggle-run-2026-10-24.json)
contains every rendered task row. Its raw archive is not independently audited yet.

The next investment should establish reliable scoring and a strong 31B baseline.
A more complicated workflow is justified only after it beats those controls.
A separate E4B training experiment may address the new small-model award, but
requires evidence about edit quality and training cost.

## Competition evidence that changes the plan

These reports were read in Chrome. Participant results are author reports, not
our reproductions or evidence about which hidden repositories are used.

| Source | Observation and limitation | Consequence |
|---|---|---|
| [Kirchner: local gold-patch calibration](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751487) and [executed notebook](https://www.kaggle.com/code/zbigniewkirchner/gemma-4-agent-do-gold-patches-pass-locally) | Reports 52/129 passing reference patches in a plain notebook versus 127/129 after calibration. The notebook changes dependency selection and adds task-specific fixes; some were chosen using gold outcomes. It explicitly does not establish an exact match to the hidden scorer. | First run reference patches through our unchanged evaluator. Keep any later calibrated diagnostic separate from the frozen run. Never copy task-specific gold-derived environment choices into the agent. |
| [Gluzdov: model comparison](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/750974) | Reports 31B solving 9 and 11 of 31 tasks, compared with four for 12B; E4B solved zero. Additional reasoning and a 12B reviewer did not help in those tests. Main timing is on A100; an L4 comment uses unequal call caps. | Reproduce a model-only comparison on our hardware. Decode speed is not task throughput: record total generated tokens, patch yield and wall time. |
| [Rodrigues: public entry](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751973) | Reports tied 28/74 local configurations receiving different leaderboard scores, and a locally winning change transferring poorly. Best reported public score is 0.17. This is a useful baseline and failure record, not the leading system. | Add evaluation on other repositories and repeat runs. Do not optimize solely against a tiny public slice. |
| [Current scorer questions](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/752017) | Questions about charged time and compaction remain unanswered in the read thread. A participant reports a global timeout consuming a submission slot with no score. | Treat scorer equivalence as unresolved. Measure startup/setup/tool/inference costs separately and preserve runtime margin. |
| [Host: small-model award](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/751104) | Additional $10,000 for the highest-ranking eligible E2B/E4B entry. It must be one of the two selected final submissions; the same deadlines apply. | Keep this path separate from the 31B main-performance baseline. Do not assume 12B qualifies. |

The public GitHub entry was inspected at commit
[`e96bc9b`](https://github.com/rodriguescarson/gemma-swe-agent/tree/e96bc9b038287a1416ef146612168b6248c548a4).
Selected prompt/config and environment code were read. Its staged locator/fixer/
verifier configuration means that decomposition alone is already direct
competition prior art. Its repair ablation reports a failed compliance check and
an inconclusive result. No code from that entry has been imported into our agent.

## Stronger performance reference and budget confounds

The live [public leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard)
was inspected in Chrome on 24 October: the top four displayed 0.24, with
0.22 displayed at ranks 5–15. These rounded scores on the public half of the
test set are not comparable to our six-task development screen. A published
0.17 or 0.18 entry is a reproducible public baseline, not the performance ceiling.

[Budget-Fit Single Agent V5](https://www.kaggle.com/code/verracodeguacas/gemma-4-agent-budget-fit-single-agent?scriptVersionId=355310852)
was read through its rendered code, settings, outputs and score panel. It uses
31B, eight minutes, 28 calls, 80 turns, a 240-second command timeout, and
8,192 output tokens with 4,096 thinking tokens. Its displayed public score is
0.18. The author reports that many successful patches arrive after four minutes,
and that late exploration is usually unproductive. Those are observational
associations, not a controlled demonstration that forcing an early edit helps.
The notebook packages a submission on CPU in 25 seconds; that runtime does not
measure the agent or establish local repair accuracy.

Our baseline already has 8,192 output tokens. A direct adoption would still
change model, prompt, tools, thinking budget, time, calls, turns and verification
settings at once. First preserve a model-only pair. Next compare budget arms
under a fixed model and policy, and report differing resource allowances rather
than calling an eight-minute arm an equal-budget improvement. Keep grader
verification limits fixed across policy arms: changing a setting that also affects
verification can turn a measurement change into a false actor improvement.
The [executed official-wheel inspection](../results/harness-inspection-2026-10-24.json)
now resolves this for swegemma 0.2.11: scoring uses the separate verification timeout
when supplied, and falls back to the command timeout only when absent. Our
verification timeout is 300 seconds, so a 90-second actor command cap does not
explain these reference failures. Other harness versions may differ.

The concise-policy candidate should remove repeated process instructions and
repeated per-edit hygiene overhead, retain source integrity and a final diff
check, and avoid forcing unsupported guesses merely to reduce empty patches.
Whether this helps remains an experiment. Resolution, total wall time, and
source-patch correctness take priority over intermediate compliance metrics.

## Relevant methods, with limits of transfer

### Editing and context

[SWE-agent's ACI documentation](https://swe-agent.com/1.0/background/aci/)
connects concise navigation and edit feedback with reliable tool use. However,
[mini-SWE-agent](https://mini-swe-agent.com/latest/) demonstrates that a strong
model can also work through a minimal bash interface. These sources do not imply
that adding more tools improves every model. Our frozen comparison now supplies
a direct counterexample to assuming such a gain for this 12B policy.

[SWE-Edit](https://arxiv.org/html/2604.26102v2), methods, results and ablations
reviewed: separates viewing, reasoning and editing, and trains an adaptive editor.
Its main comparison reports +2.1 percentage points in resolution and reduced
inference cost. The default system mixes model roles; its trained editor is
Qwen3-8B. Neither configuration transfers directly to this competition's single
allowed base-model requirement. The editor benchmark's reported correlation uses
only four model points. An admissible experiment would use the same Gemma base
for every role and compare full history against a compact handoff while keeping
all other role prompts and budgets fixed. That is a hypothesis, not a new result.

### Validation and selecting attempts

[Agentless](https://arxiv.org/html/2407.01489v2), localization/repair/validation
sections reviewed: separates retrieval, candidate generation and testing. It
checks generated reproducers on the original source and falls back when an
imperfect generated oracle rejects every candidate. Its implementation samples
many patches and tests, so its reported performance cannot be treated as a
single five-minute Gemma attempt. The useful transferable principle is to
separate assertion failures from setup errors and preserve unchanged test
expectations across a candidate comparison.

[SWE-Replay](https://arxiv.org/abs/2601.22129), abstract reviewed: reuses earlier
trajectories and branches at selected intermediate steps without a value model.
[Scaling Test-Time Compute for Agentic Coding](https://arxiv.org/abs/2604.16529),
abstract reviewed: uses structured rollout summaries for selection and refinement.
Both are close prior art for restarting with a compact summary. Full methods
were not available in the attempted HTML reads. A runtime-feasible alternative
here must count prefix work and continuation overhead and explain how it selects
a patch without grader answers. Best-of-two with an oracle is only an upper bound.

[Google's budget-aware agent study](https://research.google/pubs/cost-effective-agent-test-time-scaling/),
abstract reviewed: accounts for both tokens and tools when allocating exploration.
Its search-agent setting is not an execution-tested software-repair result.
For this project, keep the real measured cost rather than transferring its gains.

### Training, rather than accumulating prompts

[SWE-smith](https://arxiv.org/html/2504.21798v1), methods, data ablations and
training appendix reviewed: trains on successful execution-verified trajectories
from diverse generated bugs. Its recipe caps repeated trajectories per task;
its analyses warn against overrepresenting easy repeated successes and revealing
evaluation tests in task prompts. The published training uses full fine-tuning
on multiple H100s, so it is not evidence that the same recipe fits our L4 quota.
Use its data diversity and verification principles for an affordable adapter
pilot, with explicit tool-format conversion and repository separation.

[SWE-Gym](https://arxiv.org/html/2412.21139v1), sections 3 and 4.1 now
reviewed in addition to the publication abstract: uses successful trajectories
for actor training and balanced successful/failed trajectories for a learned
verifier. Its own OpenHands self-improvement experiment got worse when adding
on-policy successes, while instance capping helped in a different scaffold.
Thus more self-generated successful data is not automatically useful. Its
Pass@K oracle bound exceeds the actually selected Best@K result; a verifier
still makes selection errors. The actor is evaluated with up to 100 turns,
not our five-minute limit. Track empty patches and loops as diagnostics, while
optimizing resolution: their table includes a 32B setting where resolution
improves despite more empty patches.

[SWE-RL](https://arxiv.org/html/2502.18449v1), reward/training/evaluation sections
reviewed: optimizes a format-checked patch-similarity reward with GRPO. The
published evaluation generates hundreds of candidates and reranks with many
reproduction tests. This is materially different from our constrained agent
runtime. String similarity is not equivalent to semantic repair correctness,
and large-scale GRPO is a poor first use of an uncalibrated local evaluator.

## Data availability checked through Hugging Face

| Dataset | Recorded card information | Use and outstanding checks |
|---|---|---|
| [SWE-bench/SWE-smith-py](https://huggingface.co/datasets/SWE-bench/SWE-smith-py) | Card: 50,908 tasks / 131 repositories; MIT metadata. Language-specific successor to the archived monolithic collection. | Candidate external training environments. Freeze a revision and check repository licenses, snapshot availability and overlaps before selection. |
| [SWE-bench/SWE-smith-trajectories](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories) | Card: 5,017 trajectories generated with Claude 3.7; MIT metadata. The paper reports 5,016 training points, so preserve version/count distinctions. | Candidate demonstrations. Inspect actual schema and teacher-output terms, remove evaluation overlaps, translate and replay tool actions. No data downloaded or trained yet. |
| [SWE-Gym/SWE-Gym](https://huggingface.co/datasets/SWE-Gym/SWE-Gym) | Card: 2,438 tasks from 11 Python repositories; MIT metadata. | Candidate real-issue environments. Dataset metadata does not settle every repository or teacher license. |

## Experiment order and acceptance gates

1. **Recover and audit the frozen screen.** Preserve all twelve task outcomes,
   raw traces, policy hashes and patches. Report its tie, timeouts and empty
   patches; do not retrofit its task set or claim an improvement.
2. **Calibrate the evaluator on CPU.** Score the six frozen reference patches
   using the unchanged environment and a negative control. Record package,
   Python, harness, snapshot and wheel identities. Do not alter source or
   protected tests. If positive controls fail, distinguish setup from assertion
   failures and document a new environment version before rescore comparisons.
3. **Run the strong model baseline.** Same policy, tasks, total budget and serving
   hardware; change only 12B to 31B. Then test at least one established public
   configuration under the same scoring environment. Model choice and prompt
   choice require separate ablations.
4. **Evaluate transfer.** Build a repository-disjoint suite with executable
   positive controls before tuning. Group related snapshots/issues; exclude
   shared repositories from training and model selection. Retain ungradable
   tasks in the accounting and document exclusion reasons before outcomes.
5. **Test one mechanism.** Conditional on traces: compact edit context for
   exploration failures, or fixed-oracle checkpoint selection for edit-induced
   regressions. Compare against a simple restart/checkpoint control. Measure
   whether the mechanism actually fires and follows its intended behavior.
6. **Small-model adapter pilot.** Use a bounded, diverse set of verified
   trajectories, correct Gemma tool syntax and assistant-token loss masking.
   Compare untrained base and adapter on untouched repositories. Profile adapter
   loading and 32K serving first. Scale only after a reliable held-out gain.

## A defensible research question

A promising question is whether restarting an editor with **only currently
supported evidence** improves repair more than a generic summary or ordinary
checkpoint recovery. Existing literature already covers summaries, rollback,
editing specialists and trajectory reuse. The proposed distinction is the
measured interaction between workspace state and the claims retained during
continuation. It needs natural failure incidence, a matched-message control,
shared total budget, and an ablation of source restoration versus claim
retraction. Our existing ledger checks declared file identity, not the truth of
claims or a complete dependency graph. Missing support edges must remain a
reported limitation. Novelty and a performance gain remain unestablished.

The practical fallback is a well-calibrated 31B agent with a concise policy.
A complex mechanism that loses to that baseline should be removed.

## Executed calibration and import provenance

The [CPU diagnostic rerun](../results/gold-diagnostics-validation-2026-10-24.json)
reproduced 3/6 passing references and 0/6 empty controls. Both 31B declarations
passed official schema and model discovery, without weight loading. The
[private-log diagnosis](../results/reference-failure-diagnosis-2026-10-24.json)
found a missing `inline_snapshot` dependency for FastAPI, a netrc assertion
failure for one Requests task, and recursive httpbin fixture errors plus an
expired mTLS certificate for the other. An assertion failure is not automatically
an environment failure; its cause remains unproven.

A Requests traceback resolves product code under global dist-packages, while
its tests come from the extracted repository. A scorer-only import probe is
being run before the unchanged pytest command to establish which source is
actually loaded. Do not change protected tests, bypass certificates, tune
per-task dependencies from reference answers, or discard failed tasks to raise
a score. Establish source provenance before spending GPU time on a new comparison.
