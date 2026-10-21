# Recovering from an agent's own mistakes

Research completed 22 October 2026. TinyFish supplied 144 unique URL strings across three search passes and a targeted follow-up (10 search calls). Nine papers were inspected in selected full-text methods/results/limitations sections. PDF/HTML aliases count separately as URLs; irrelevant search hits and blocked pages remain in the [source ledger](sources-recovery-2026-10-22.json). This is a focused extension of the existing literature reviews, not an exhaustive survey of all software repair. Chrome was used to verify the closest validation paper. Interrupted delegated searches are excluded from these counts because their ledgers were unavailable.

## Research decision

Our strongest concrete observation is still the failed `rich_2725` development run: the model identified a plausible defect, damaged surrounding code with an edit, and then reasoned about the damage as though it were part of the original problem. Later process prompts succeeded on that same task. This suggests a recovery bottleneck; it does not estimate its prevalence or the effect of a recovery method.

Investigate **whether repairing the workspace and explicitly retracting claims derived from the failed edit together improves continuation under Gemma's fixed budget**. Keep a simpler editing/checkpoint policy as the main baseline. This is a testable interaction hypothesis, not a claim that rollback, memory repair, or differential validation is new.

The distinction matters: a clean tree can coexist with a plan based on a discarded patch; a corrected plan can coexist with damaged files. A generic instruction to "reflect" does not record which state a claim actually described. Yet constructing a complete dependency graph could cost more than it saves. Begin with a small, explicit record at the first relevant edit, not a general graph-building architecture.

## What the closest papers establish

All numerical results below are the authors' reported measurements, not our reproduction. Different tasks, models, budgets and outcomes prevent direct ranking.

### 1. Buggy-state replay improves evidence more clearly than repair success

[Validation Evidence in LLM Repair Agents, July 2026](https://arxiv.org/html/2607.28871v1) captures exact candidate states, extracts validation-only changes, and replays on buggy, candidate and developer-fixed versions. Its 110-task confirmatory study contains 643 completed rollouts and 3,730 events. Of positive comparable events, 46.0% do not discriminate the bug. Of buggy-fail/candidate-pass events, 26.9% also fail on the developer fix.

Online feedback uses only the buggy-state replay; gold is offline. Relative to an attention-matched reminder, feedback reduces evidence-inadequate closure by 7.79 percentage points, while official resolution changes by only +0.48 points, with an interval crossing zero. Incremental effects do not transfer clearly to the second model or constrained scaffold. Gold disagreement is itself imperfect evidence when multiple correct implementations exist.

**Consequence:** baseline/candidate replay and evidence roles are prior art. We need a reminder control and final resolution as the outcome. Better-looking validation is insufficient.

### 2. Diagnosing an error is different from diagnosing its surviving consequences

[TrajDebug, August 2026](https://arxiv.org/html/2608.06346v1) groups evidence-backed errors by violated reference and tracks whether they were resolved, remained active, or incurred recovery cost. Its new benchmark has 486 annotated failed trajectories, including 86 SWE-Bench Pro trajectories. With Qwen3-235B-A22B-Thinking, exact-step accuracy on the coding subset is 24.41%; removing state classification gives 16.28%.

The application uses GLM-5.1 as actor and a different, large diagnostic model. One scenario assumes an oracle failure label before rerunning the task; a separate memory-transfer scenario avoids per-instance oracle access. Diagnosis remains model-dependent, and missed early candidates propagate through the pipeline.

**Consequence:** error lifecycles and budget debt are established concepts. A lightweight deployable trigger must use public runtime evidence and the allowed Gemma base; the reported gains cannot justify a frontier-model critic at submission time.

### 3. A mistaken implementation plan can be more damaging than a mistaken explanation

[Poison Valleys, submitted 15 October 2026](https://arxiv.org/html/2610.21514) deliberately supplies incorrect mechanisms as hypothesis, plan, or both. Across 1,844 requests on two synthetic Python extensions, moving a misconception into the plan raises failure by 32.2 percentage points for PersistQueue and 28.9 for Dijkstra after matching the experimental mix.

The work separates final success from targeted obligations such as isolation, identity and origin-sensitive routing. These are two constructed tasks, not a natural-bug prevalence study. Assignment records what a model received, not what it internally believed; repair using obligation feedback remains untested there.

**Consequence:** rollback should be paired with checking the plan that produced the rejected change. We must measure naturally occurring failures separately from injected ones and avoid claiming that a model's quoted explanation reveals its internal cause.

### 4. Memory rollback already traces dependencies and preserves independent support

[Dependency-Guided Rollback Repair, August 2026](https://arxiv.org/html/2608.10502v1) deactivates faulty memories, invalidates unsupported descendants, and selectively replays answer-relevant steps. It assumes diagnosed faulty memory IDs and runtime-emitted provenance; missing dependencies are not inferred from arbitrary natural-language logs.

On 150 constructed tool-use cases, reported recovery is 85.3% versus 77.3% for an LLM repair baseline. Broad replay lowers recurrence from 26.6% to 7.1%, but raises mean calls from 5.70 to 24.01. The adapted 50-case memory stress test is not the full LongMemEval benchmark. External side effects require resettable or compensating interfaces.

**Consequence:** selective claim invalidation is prior art and has a recurrence/cost trade-off. Our unresolved problem is finding a useful trigger and sufficiently reliable support record in repository repair, within the actual deployment interface.

### 5. Structured edits alone do not guarantee preservation

[If It's Not Buggy, Don't Fix It, September 2026](https://arxiv.org/html/2609.10123) studies repeated repair with Gemini 2.5 Flash-Lite and Qwen2.5-7B-Instruct on 20 CodeContests+ problems, 40 C++ submissions per problem, up to 100 rounds. Search/replace blocks produce more damaging changes and cycles than whole-file edits in that setup. Invalid replacements become identity transitions.

The loop deliberately omits previous history and exact task goals, and programs are small. This does not establish that whole-repository rewrites are preferable for issue-driven Python repair. Activation steering changes both repair and damage rates; it is not a free improvement in correctness.

**Consequence:** include benign edits and already-correct cases when testing preservation. Do not assume a safer edit format solves semantic damage or that smaller diffs are automatically better.

### 6. Keeping an incumbent and deciding when to stop have substantive prior art

[Verify, Repair, Repeat, or Stop?, July 2026](https://arxiv.org/html/2607.17641) models the benefit of repairing invalid candidates against the risk of damaging valid ones. Its calibrated rule requires informative verifier signals; its guarded fallback retains an incumbent with a margin. Calibration uses cross-fitting and labeled transitions, and the analytic guarantee assumes conditional independence and suitable coverage.

The tests span reasoning, MBPP and function/tool calling; stress settings include deliberately harmful shifts. They are not repository repair. Several equations and numerical macros were missing from the retrieved HTML; no missing values are reconstructed here.

**Consequence:** keep-best and damage-aware stopping are baselines. Correlated Gemma-generated tests do not meet an independent-votes assumption merely because prompts differ. Prefer measured, conservative retention before a complex learned stopping model.

### 7. Production repair benefits from explicit ownership and repeatable interventions

[Backstitch, September 2026](https://arxiv.org/html/2609.27538) repairs request-context propagation using source localization, controlled traffic, bounded changes, checkpointed validation and owner review. Its source benchmark covers 78 confirmed target tuples across 14 services; reaching a repair location is explicitly distinguished from patch correctness. The production trend and deployment-aligned cohort support domain-specific operational value, not a randomized general repair result.

The system has extensive domain knowledge, dependency source access, deployment tools and human review. Those resources and its fleet-scale cost are absent from our competition sandbox.

**Consequence:** use a stable intervention tied to the same code and workload; preserve a focused obligation such as identity or ownership across an edit. Copying a multi-agent fleet architecture would not establish benefit under our budget.

### 8. Evidence reuse needs a justified dependency boundary

[Matoi, October 2026](https://arxiv.org/html/2610.21394v1), inspected only in sections 5, 7 and 22, studies selective revalidation for agent authorization. It separates evidence applicability from current authority and shows why omitted dependencies, races and history-sensitive state defeat simple digest reuse. Its strongest dependency arguments rely on finite semantics and explicit mediation.

This is authorization research, not a repair benchmark or a complete analyzer for arbitrary Python. Its limitations explicitly retain hidden effects and narrow external validity.

**Consequence:** our explicit-file hashes are an identity check, not complete dependency coverage. State restoration does not refund time, erase side effects or restore a previously valid inference automatically.

### 9. Tool-interface gains depend on both workload and agent

[When Does Restricting a Coding Agent to execute_code Help?, July 2026](https://arxiv.org/html/2607.10569) compares native, shell-only and code-only interfaces across computation and repository modification workloads. It attributes differences to editing friction, batching, output control and prolonged failed runs. Pass outcomes are statistically tied in its tested cells.

The Codex restriction is prompt-enforced rather than a hard tool allowlist, and the study tests two proprietary agent surfaces. Extracted numerical macros are incomplete, so no cost percentages are transcribed.

**Consequence:** measure editing reliability and full failed-run cost directly on Gemma. Tool changes can improve efficiency without improving problem-solving capability.

## Originality boundary and rejected shortcuts

We cannot present the following as inventions: frozen reproducers; original/candidate replay; typed evidence; checkpoint rollback; dependency-based memory invalidation; an incumbent patch; error-state tracking; or active test selection. The ACM paper [Looping Is Not Reliability: State-Bound Evidence and Typed Revision Contracts for Agentic Code Repair](https://dl.acm.org/doi/abs/10.1145/3843282.3844438) is especially close by title and search metadata. Full text was blocked. Its existence is an unresolved novelty check, not support for a detailed claim about its results. Two OpenReview causal-intervention papers also hit verification walls and remain unread.

The contribution we can currently justify pursuing is **a measured deployment-specific recovery intervention**, with a clear causal comparison, low runtime overhead, and an honest null-result path. A novel general algorithm has not been established by this search.

## Concrete mechanism to test

The [local ML/DL note synthesis](local-notes-synthesis.md) supplies starting ideas
about causal interventions, state representations and value of information. Here
they become observable controls: change workspace and recorded claims separately;
bind observations to an identified state; measure the incremental value of replay
after charging its cost. A drawn dependency graph alone establishes none of these.

At a consequential focused edit, retain a compact external record:

- exact before/after patch and declared source identities;
- the issue-supported obligation the edit is intended to satisfy;
- one unchanged validation command and its probe/fixture identity;
- observed outcomes and whether execution reached a behavioral assertion;
- a short claim used to choose the edit and its supporting observation;
- remaining time/tool budget and the next intended action.

On a new failure, first classify what is observable: syntax/setup failure, behavioral difference, unstable execution, or inconclusive comparison. A nonzero exit is not automatically a regression. When cheap, compare the same probe in isolated before/after states; keep imports, fixtures and environment fixed. Use change subtraction only as a diagnostic: restoring one hunk can change multiple interacting behaviors, and removing a necessary hunk can legitimately reintroduce the reported bug.

If the agent elects to undo a failed edit, name the claims whose supporting state disappeared, re-read the relevant source, and derive the next action from the surviving evidence. Preserve unrelated useful observations. If the dependency or expected behavior is uncertain, record uncertainty and avoid an automatic correctness verdict. All deployment actions must fit the official fixed tools or allowed sandbox skill interface; no unapproved host controller.

## Experiment ladder and rejection criteria

1. **Finish the already frozen six-task screening comparison first.** Use the exact recovered hygiene policy as the baseline and change only the evidence instruction. Preserve every timeout and failed run. The current condensed prompt is an unmeasured variant; do not attribute the smoke score to it.
2. **Instrument a fresh training slice without changing decisions.** Count naturally occurring edit-induced failures, mistaken blame, time to recovery, and recurrence after rollback. Record unknown labels. A synthetic challenge set may test the instrument but cannot estimate natural incidence.
3. **Run paired checkpoint continuations as an offline mechanism study.** Factor workspace restoration (off/on) and explicit claim retraction (off/on). Share the same actor, state prefix, probe observations, seeds and remaining budget. Add an attention-matched reminder to identify generic prompting effects. Use only public runtime evidence to choose the intervention; gold labels stay in the separate scorer.
4. **Evaluate full trajectories with a deployable trigger.** Checkpoint continuations measure conditional recovery; they cannot replace end-to-end resolution. Count detection, snapshots, replay, failed tests, extra tokens and restore time inside the same budget. A fixed cap and task-level paired analysis prevent “more compute” from becoming the explanation.
5. **Train only if the inference mechanism earns its cost.** Compare equal-size data using ordinary successful trajectories versus on-policy recovery pairs. Fault provenance and valid targets must be auditable; teacher size, licenses and output provenance remain separate from deployment legality.

Primary outcome is official final resolution on previously unseen tasks. Recovery success and evidence quality are secondary. Estimate the interaction as `(both - workspace-only) - (retraction-only - neither)` over paired task/checkpoint units. Repeated seeds and many checkpoints from one issue do not create independent tasks. Stratify by whether the trigger fires and report unconditional results so selective recovery cannot hide a low trigger rate.

Reject or simplify the method if self-induced failures are rare, its trigger mostly confuses inherited and induced faults, retraction loses useful context, restore/replay consumes the repair budget, or an ordinary checkpoint/editor baseline obtains the same gain. An improved evidence metric without better resolution or a justified cost reduction is a diagnostic result, not a stronger competition entry.

## Completed artifacts and remaining evidence

All three measured smoke agent configurations were recovered without executing notebook cells, and their bytes match the saved configuration hashes. The builder now offers `--measured-baseline`; its baseline matches the successful hygiene run exactly, and its evidence arm differs only in instruction. Twenty-three local tests pass, including recovery hashes and paired-config integrity. Git attributes preserve bytes across Windows checkout.

No new GPU trial, trained model, leaderboard result or competition submission is claimed in this milestone. The frozen six-task experiment remains pending. The prior smoke's successful patch still coincides with a harness timeout warning after `submit_patch`; termination semantics need investigation before treating that trace as reliable early completion.
