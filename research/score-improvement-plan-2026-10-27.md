# Plan to improve hidden-task repair performance — 27 October 2026

Status: researched execution plan, not a score forecast. Last independently verified public score in this project is 0.15; the newer concise entry was last observed running. The requested threshold is >0.22, but no method or local benchmark can guarantee it. Keep the repository and all experimental notebooks private. Do not submit during this work.

## Decision

Optimize the number of evidence-supported source repairs completed inside the budget. Retain the concise 31B/512 agent as the control, run the existing frozen retrieval contrast, then select the next intervention from measured failure stages. Add repository-disjoint evaluation before promoting an agent or training an adapter. Do not treat a larger tool list, more deliberation, file recall or a nonempty diff as repair accuracy.

The most important external evidence is the organizer statement that public development repositories are absent from the hidden test set [S1]. Familiar-repository development remains useful for mechanics, but it cannot establish hidden-repository generalization.

## What our own records establish

| Observation | Implication, with limits |
|---|---|
| Corrected rescoring: 10/24 for each saved policy; reference 20/24, empty 0/24 | These are unchanged-patch local results, not fresh generation or a leaderboard estimate. Environment repair increased measured passes. |
| Original 48 actors: 33 lasted >=295s; 11 empty patches | Budget pressure and empty outputs are concrete opportunities. Near-cap duration alone does not identify a timeout cause. |
| Thirteen traces lack regex-detected edit intent; zero resolved | Investigate source access and actual changed bytes. Three nevertheless contain nonempty diffs, so the regex is imperfect. |
| Nineteen explicit edit errors in seven actors; two actors still resolved | Editing reliability is testable, but these associations do not prove it is the dominant cause. |
| Evidence-led candidate 3/8 vs baseline 4/8 | More procedural instructions have not demonstrated improvement. |
| Corrected policies share seven successes and have three unique successes each | Their union is 13/24: an ORACLE diagnostic upper bound for choosing between those two saved patches, not an achievable selector score. There may be value in alternatives only if visible tests can select correctly. |
| 512 vs 2048 thinking: 4/12 vs 3/12 | Too little paired evidence to infer a reliable reasoning-budget winner. |
| Retrieval and verified editing passed scripted-model official-runner fixtures | Integration evidence only. Real Gemma repair benefit is unmeasured. |
| User screenshot shows nonempty preflight code and Version 2 running | Import path is now plausible; saved-version hash, completion and JSON receipt remain unverified. Do not repeat the disproven empty Version 1 success claim. |

Evidence files: results/failure-funnel-rates-2026-10-27.json, results/failure-funnel-recovered-2026-10-27.json, results/confirmation-budget-diagnosis-2026-10-25.json, results/corrected-policy-comparison-v4-2026-10-25.json, results/evidence-led-completed-2026-10-26.json.

## Relevant research and how to adapt it

| Source | Useful finding | Budget-compatible decision |
|---|---|---|
| Agentless [S4] | Separate localization, edits and execution-based patch selection. Its reproduction tests can be misleading. | Return compact symbols/ranges; check existing tests and issue-specific behavior. Do not implement its many-sample pipeline unchanged. |
| FastContext [S5] | Exploration can be isolated and returned as concise file/line evidence. Benefits vary across main agents. | Our stdlib context helper is the first cheap contrast. A trained explorer is a later hypothesis, not a permitted drop-in foreign model. |
| Cost-inefficient coding-agent behaviors [S6] | Structure-aware retrieval sometimes increases total cost; carefully designed skills can reduce repeated work. | Retrieval must REPLACE reads, not add another mandatory search layer. Measure all wall time and context returned. |
| TestPrune [S7] | Relevant regression subsets support both reproduction and patch selection. | Select focused existing tests using symbols/imports; do not run expensive coverage collection by default. |
| Scaling Test-Time Compute [S8] | Compact records of prior hypotheses and failures help selection/reuse. | Preserve one patch and a short evidence record before at most one justified alternative. No unrestricted tournament inside five minutes. |
| SWE-smith [S9] and SWE-Gym [S10] | Executable tasks and successful trajectories can train engineering behavior. | Train only after exact serving compatibility, metadata, format and repository-split gates. Published gains on other models do not predict Gemma gains. |
| Public competition implementations [S11–S13] | Reports show regressions, malformed edits, serving-stack mismatches and score variation despite substantial engineering. | Use them to design tests, not as verified winning recipes. Do not copy an old claim that thinking budgets are ignored into our pinned stack. |

No external implementation was copied in this research pass. Research method descriptions and proposed adaptations are distinct.

## Experiment order and decisions

### E0 — finish the real CPU receipt, then qualify exact runtime

Retrieve Version 2 of gemma-repair-inputs-cpu-check. Verify saved source against the immutable file, application stdout and repair-input-preflight.json. Use scripts/verify_notebook_execution.py; a successful notebook badge is insufficient.

Expected source: 10620 bytes; SHA256 81537dcc8a4cc07b7c9e8fdce80b752ef89f050f3b258da2565a669edc3df707. Keep accelerator None. Missing mounts and Python mismatch are real blockers; do not weaken checks to turn them green. The Python 3.12 local binary-wheel stack is not proof of official Docker/Python 3.13 parity.

Check mounted task/SDK/model versions. If organizers changed inputs, preserve the old experiment and create a separately frozen update; never silently accept a different manifest. Acquire the exact wheelhouse, pinned 31B model and calibration output. Run one real-model tool/skill smoke only after inputs pass. Record actual helper invocation, changed source bytes, patch capture and grader behavior.

### E1 — complete the frozen retrieval experiment before designing another agent

Use notebooks/retrieval-skill-pair-v1-2026-10-26.py unchanged, SHA256 679082267d5b45c10fd7f6f70e2b60fe917732450fb2867a3f8fdc8775f818ce. Eight fresh metadata-selected paired tasks; same 31B, thinking512, seed17, temperature0.2 and 300-second task budget. Keep the counterbalanced arm order and reference/empty controls.

Primary outcome is resolved/planned, including errors and failed controls in the denominator. Also retain calibrated subset, unknowns, paired wins/losses, source-edit timing, helper use, empty diffs, edit errors, tool calls and total runtime. Source localization and useful context size are diagnostics.

A positive eight-task result only qualifies for confirmation. No promotion on one extra solve. If context grows or first edits become later without more repairs, stop expanding retrieval. If the skill is never invoked, classify adoption failure rather than claiming the retrieval algorithm was tested.

### E2 — test the next failure stage independently

If source is located but editing repeatedly fails, use the already qualified verified-edit candidate as a separate contrast against the same control. Its contract is a fresh file hash, a bounded line-range replacement, explicit stale/no-op rejection, and before/after hashes. Python parsing is only a syntax check. Preserve all baseline behaviors and budgets.

If actors already create sensible source patches but choose the wrong final patch, test bounded verification instead: one compact issue case plus the most relevant existing regression tests. Track setup errors separately. A missing dependency must not trigger a long infrastructure repair spiral. A generated test is useful only if it expresses the issue and fails for the intended reason on the original state; a merely failing script is not an oracle.

The existing terminal-submit variant is a separate efficiency contrast: successful submit followed by final text. Repeated successful submissions occur after a patch exists, so removing them does not by itself establish more correct repairs.

Do not bundle retrieval, editing, verification, terminal behavior, temperature and adapter changes into one screen.

### E3 — validate transfer on different repositories

Before a promotion decision, build an external 24-task confirmation panel from at least six executable Python repositories outside fastapi/fastapi, Textualize/rich, psf/requests and encode/httpx, with at most four tasks per repo. This is a PROPOSED panel; it has not been acquired or calibrated.

Choose by metadata and environment feasibility before observing actor outcomes; freeze IDs, base commits, source licenses, setup and controls. Prefer real issues with executable tests; do not fill the whole panel with easy synthetic mutations. Keep a separate known-repository development panel for debugging.

Maintain independent environments and grader tests that are never shown to the actor. Run reference and empty controls first, retain all planned tasks and report any broken controls explicitly. Use the same official agent/tools/model serving path where supported; record external-fixture adaptation and any Docker mismatch instead of claiming official hidden-set parity.

Freeze the candidate before confirmation. Compare matched tasks and wall budgets; report results by repository, regressions and unknown outcomes. Twenty-four tasks is an economical confirmation screen, NOT precise proof of a seven-point population improvement. Repository clustering and shared model behavior reduce effective sample size. If results are close, expand untouched repositories rather than retuning the inspected panel. A predeclared eight-task seed29 repeat can assess stochastic stability if quota permits; it is not an independent task panel.

### E4 — one controlled smaller-model challenge, only if useful

Organizer announcement [S2] adds 12B/E4B/E2B, but all agents within a submission must share one variant. Retain 31B as control. Our old six-task 12B/31B comparison is inconclusive.

If measured inference time prevents the better workflow from fitting, compare 12B with the same total wall budget on a fixed panel. First measure edit validity and resolved tasks, not token/s alone. One candidate can spend saved time on a bounded alternative, but that is a distinct contrast from changing only the model. Do not combine a 4B explorer with a 31B solver in a submission under the current same-variant rule.

### E5 — targeted post-training, conditional on executable serving

Start with a bounded audited slice rather than downloading every corpus:

- SWE-smith trajectories [S14]: first choice for explicit resolved labels; join authoritative repository identities and deduplicate alternate serializations.
- NVIDIA SWE-Hero [S15]: structured actions and repo/license fields are helpful. Its inspected card does not expose an explicit per-row resolved field; require an authoritative outcome join or re-execution before treating trajectories as successes.
- SWE-Gym OpenHands SFT [S16]: small candidate corpus, but the inspected message-only schema needs a repository/issue metadata join.

Use full immutable dataset revisions, per-repository terms and attribution, exact/near-duplicate checks, and whole-repository train/validation splits. Exclude our known development and confirmation repositories from training. Hidden repository identities are unknown, so this cannot prove hidden-set disjointness. Do not guess missing identities from arbitrary conversation text.

Target 500–2000 audited short successful episodes as a proposed first pilot, emphasizing finding relevant code, valid edits, correcting one tool error, focused tests and clean completion. This size is a planning cap, not a published optimum. Train assistant actions in the exact Gemma/ADK format. Do not relabel OpenHands tools into ADK by simple string substitution or truncate away the actual repair and successful completion. Keep malformed-call and no-op metrics separate from solve rate.

First prove one adapter changes the exact deployed model's behavior under a controlled adapter/no-adapter contrast, and that it warms up and stays within context/memory limits under the supported server. Loading successfully is insufficient; competition threads report both silent adapter and memory/queue problems [S17]. Do not budget a full RL run before a narrow SFT contrast produces a held-out repair gain. No training or paid teacher API run was started in this research pass.

## Candidate behavior worth testing after the isolated contrasts

Use compact evidence: file/range, relevant caller, issue requirement, current observed failure, test command and result. Keep at most one previous candidate patch. If a concrete test contradicts it, preserve those bytes before one targeted alternative. Choose using actor-visible evidence only; reference patches and grader tests remain evaluation-only.

Proposed time allocation for a separate future policy: roughly 60s localization, 135s repair, 75s focused verification/review, 30s finalization inside the existing 300s envelope. These are hypotheses, not forced premature edits or current frozen settings. If no justified edit exists, do not manufacture a diff. Measure timing before hard-coding phase limits.

Any helper output needs bounded excerpts, explicit truncation and a fallback to ordinary repository browsing. Existing graph tools may be used as soft candidates after a current-build CPU probe. Missing graph nodes, especially async functions in participant reports, make them unsuitable as the sole source of truth [S13].

## Compute and promotion policy

The official overall agent budget is 12 hours including sandbox setup, excluding patch grading [S3]. Local GPU quota includes all notebook activity, and L4x4 has a higher quota charge than older accelerators; inspect actual remaining quota before committing to runs. Do not infer quota from an old screenshot.

At five minutes per actor, E1's 16 actors cost at most 80 minutes of actor wall time; a 24-task pair costs at most 240 minutes. Model startup, controls, grading and notebook overhead are additional; the quota charge is additional to the wall-time estimate. Do not launch all experiments as a grid.

Ship only an artifact that:
1. passes exact archive/config/skill and runtime checks;
2. improves paired resolved counts with acceptable regressions on untouched confirmation repositories;
3. has no unresolved source-import, serving, adapter, context or budget problem;
4. retains a margin under the global runtime budget;
5. has preserved baseline and candidate artifacts and a reviewable report.

No local threshold guarantees >0.22 or a prize. A repeat public score is a noisy hidden-set observation, not a training reward. The immediate critical path is the real V2 preflight receipt, then E1, then a repository-disjoint confirmation of a genuinely promising candidate.

## Source register

[S1] Organizer response on public vs hidden repositories: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747248
[S2] Organizer smaller-model announcement: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748287
[S3] Official overview, scoring and budget: https://www.kaggle.com/competitions/gemma-4-developer-agent/overview
[S4] Agentless v2: https://arxiv.org/html/2407.01489v2
[S5] FastContext: https://arxiv.org/html/2606.14066v1
[S6] Cost-inefficient behaviors: https://arxiv.org/html/2609.30725v1
[S7] TestPrune: https://arxiv.org/html/2510.18270v1
[S8] Scaling test-time compute: https://arxiv.org/html/2604.16529v1
[S9] SWE-smith: https://arxiv.org/html/2504.21798v1
[S10] SWE-Gym: https://arxiv.org/abs/2412.21139
[S11] Measured participant implementation, author-reported: https://github.com/happyc0der/gemma-swe-agent
[S12] Unmeasured real-Gemma implementation, author-reported: https://github.com/Gosling-dude/gemma4-developer-agent
[S13] Participant tool replay/build-drift observations: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323
[S14] Dataset card: https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/blob/main/README.md
[S15] Dataset card: https://huggingface.co/datasets/nvidia/SWE-Hero-openhands-trajectories/blob/main/README.md
[S16] Dataset card: https://huggingface.co/datasets/SWE-Gym/OpenHands-SFT-Trajectories/blob/main/README.md
[S17] Participant adapter startup observations: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/749191
[S18] Participant reports of identical-artifact score variation: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/750350

Accessed 27 October 2026. Kaggle dynamic rule-page content was not fully retrievable in this pass; consult the signed-in current rules before packaging a new entry or external-data training. The official overview and organizer posts were retrieved through public primary-source search. Participant observations are not organizer confirmations. No winning solution, current rank, completed preflight or new leaderboard score was verified here.
