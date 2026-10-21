# Budget, failure recovery and context: research extensions

Research date: 21 October 2026. TinyFish surfaced/fetched **52 unique source URLs** across five searches and one six-URL fetch batch. Relevant methods/results were read in **three papers, one author repository README and one author engineering article**; one OpenReview fetch returned only a browser-verification page. All other discovery hits remain unreviewed. These are author results, not our measurements. Sources are recorded in `sources-budget-context.json`.

## Findings that change the design

| Primary source | What the inspected evidence supports | What it does not establish |
|---|---|---|
| [The Complexity Trap, v3](https://arxiv.org/html/2508.21433v3), [author implementation](https://github.com/JetBrains-Research/the-complexity-trap) | SWE-agent/SWE-bench Verified comparisons across five model configurations show observation masking is a strong efficiency baseline against LLM summaries. Qwen3-Coder-480B: raw 53.4%/$1.29, masking 54.8%/$0.61, summary 53.8%/$0.64. Summaries can elongate trajectories; Gemini Flash nonthinking averages 52 turns with summary versus 44 with masking. A hybrid improves cost in a 50-task study, but naive hybrid hyperparameters degrade efficiency. | No Gemma or competition result. Runtime used H200 hardware and 122K–1M contexts. Gemini Flash thinking actually loses 4.0 points with masking and 9.0 points with summary versus raw, with paired intervals excluding zero. The paper's broad prose about no degradation must be read alongside these exceptions. Dollar costs and cached-prompt economics cannot be copied to four L4s. |
| [Decision-Aware Memory Cards / CICL, v4](https://arxiv.org/html/2606.08151v4) | Context-ranking utility combines estimated action shift, outcome uplift, necessity, negative transfer and cost. Memory cards explicitly store trigger, evidence, action hint, failure-if-ignored and scope. On 50 Verified retrieval tasks, direct Qwen3.6-Plus judgments improve hit@1 0.58→0.78 and MRR@10 0.634→0.790; R@10 remains approximately unchanged (0.716→0.714). | This is retrieval, not end-to-end repair. Deterministic causal ranking is worse than BM25 (MRR 0.314 versus 0.634). Counterfactual labels are judge/simulator estimates, not identified causal effects. Fixed hand-set weights have not received random/equal-weight sweeps. Synthetic ranker agreement does not establish reliable Gemma decisions. |
| [SWE-Protégé](https://arxiv.org/html/2602.22124), inspected current served full text | SFT plus short RL trains a 7B student to detect stalls, seek expert guidance and follow through. Reported 42.4% Verified Pass@1 uses Opus 4.1 expert assistance. Long loops (>10) fall from 31.0% post-SFT to 0.8% post-RL. Loop-aggressive training alone brings only marginal accuracy improvement; gains emerge with follow-through shaping. Fixed-interval/random expert calls underperform learned calls despite comparable/more advice. | Frontier-expert inference violates our single-base deployment rule. Their same-family trained experts lose much of the gain (17.0% with 7B expert; 20.8% with 32B expert under the same student). This is not evidence that same-model self-critique recovers frontier expertise. Experiments use eight A100/H100 80GB GPUs, full SFT, 75 steps/$2 and up to six expert calls. LoRA/QLoRA underperform full SFT in their reported protocol. |
| [Anthropic context-engineering article](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Author engineering guidance: retrieve details just in time; persist compact notes; preserve decisions/unresolved bugs through compaction; remove redundant tool output. Useful design context. | An engineering account, not a controlled Gemma repair ablation. It supplies no competition score or guarantee that a particular memory format helps. |

The CICL paper contains especially useful negative results: at a 120-token RepoBench-R budget, memory cards obtain simulated success 0.06 versus generic extractive summaries 0.11. Card compression saves tokens when selected IDs are held fixed, but changing text costs before selection also changes which IDs fit. These are different interventions and must be evaluated separately. Its stale-context stress tests still select stale units on 68.8–70.8% of tasks, although gold ranks earlier. Do not claim typed cards solve staleness.

## A more precise research target

The unresolved interaction worth measuring is **whether a compact record remains valid after repository edits and whether the agent acts on it**. A beautifully compressed but stale test observation can falsely validate a later patch. A correct diagnostic recommendation can also fail because the model never executes it. These are distinct failure modes.

This is a synthesis of the papers, not an originality claim. Context utility, typed memory, loop detection, reflection and checkpoints are already prior art. The proposed contribution would need to be a controlled empirical finding about state validity and follow-through under this harness.

### A bounded evidence capsule

Use one small JSON artifact in `/tmp` per task, accessible through the existing execution tool. Keep only:

- Current source-tree or relevant-file content hashes, patch revision, observed command, exit category and evidence path.
- One or two active hypotheses with issue/source support and unresolved ambiguity.
- A pending diagnostic commitment: intended action, what result would support each hypothesis, completion status and next unresolved decision.
- Relevant budget snapshot. Keep time/command counters factual; do not turn model confidence into a calibrated probability.

Each observation has an explicit scope. An observation about a function is invalidated when its file hash changes. A runtime result can depend on many imported modules and environment variables: hash scope limited to the edited function is insufficient. Start conservatively with a repository-source fingerprint and explicit environment/dependency fingerprint, or mark scope unknown. When state changes, stale observations may remain as history but cannot be cited as current validation. Re-reading evidence must be charged to the same budget.

This can run in a sandboxed Python skill or through `run_command`; no custom host entrypoint is implied. It does not require controlling the harness's compaction callback. A prompt can ask the model to consult the capsule after compaction or before finalization; whether that happens reliably is itself measurable. Scratch state must remain under `/tmp` so it does not enter the submitted patch.

Limitations: hashing the entire repository on every call can waste CPU and miss non-file state; timestamp-only checks are unsafe; a passed test may be irrelevant; honest recording still does not establish an expected output. Capsule validity is a necessary data-integrity property, not a correctness proof.

## Experiment A: equal-cost compaction continuation

Collect training-only baseline trajectories with genuine compaction events. At a fixed checkpoint, restore the same repository and environment state and branch using the same model, seed schedule, remaining time, candidate patch and recent tool tail.

| Arm | Intervention | Purpose |
|---|---|---|
| Official baseline | Current harness behavior, no added capsule | Actual deployment reference |
| Generic notes | Same maximum note length and note-update opportunities | Controls for extra memory and tokens |
| Versioned evidence | Facts plus revision/scope validity and pending commitment | Proposed combined mechanism |
| No invalidation | Identical schema but permits old evidence to remain current | Isolates stale-evidence handling |
| Shuffled validity | Same number of invalidation events at matched checkpoints, wrong associations | Tests whether useful scope matching matters |
| No follow-through field | Validity preserved, pending actions omitted | Separates remembering evidence from executing a decision |

The branch runner is an **offline experiment**, unless the official API exposes replay/continuation. It must not be presented as a submission implementation. Follow with an end-to-end prompt/skill comparison using the unmodified official evaluator.

Measure official task resolution, false current-validation claims after edits, repeated failed commands, time to complete a stated diagnostic, reread tokens, compaction events, and full GPU/CPU wall time. A shorter trajectory without higher success can be merely early abandonment. Include successful repeated inspections as negatives so loop detection cannot win by suppressing all exploration. Match note token ceilings; report actual tokens and time as well as caps.

Do not introduce artificial harmful context into leaderboard tasks. Controlled stale observations may be injected only in separately labeled offline stress tests. For ordinary tasks, use naturally stale evidence arising from edits.

## Experiment B: measure action value before training a controller

The local ML notes motivate information gain and MDPs, but a textual agent observes a partial state and sparse/noisy reward. Start with one intervention decision on a fixed checkpoint: continue the current diagnostic, inspect a missing dependency, perform one boundary test, or finalize. Randomize the chosen action across paired restored states when feasible, then allow the same continuation budget.

Estimate action value from *downstream resolution difference per measured cost*, with uncertainty. Do not label a test useful because it changed a model's answer. Do not train a policy on hindsight-selected successful actions without propensity/provenance records; that confounds action quality with task ease. A simple held-out logistic/ranking baseline should precede RL.

Stop if a fixed workflow matches the adaptive policy at equal time, if repository transfer disappears, or if interventions improve capsule diagnostics without improving repair. The 22-task pilot cannot support a large parameter search or strong subgroup claims.

## Training and deployment compatibility gates

1. **Expert guidance:** training-only teachers may provide labeled examples if licenses/competition terms allow, but deployed calls must remain on the allowed shared Gemma base. Do not retain an uncallable `ask_expert` action in student demonstrations.
2. **Gold provenance:** SWE-Protégé's training teacher sees a gold solution and is told not to reveal it. That is privileged supervision; its text can still encode localization/repair knowledge. Keep it training-only, preserve provenance, and never include evaluation gold in agent-visible capsules.
3. **Behavioral reward:** their stall penalty collapses grep/find/view into one navigation class. That can penalize necessary systematic inspection. Prefer progress-conditioned indicators and test false alarms before shaping rewards.
4. **Reward mismatch:** a textual similarity fallback to the developer patch can penalize valid alternative repairs. Use it only as an explicitly labeled training heuristic, with executable correctness kept separate.
5. **Quantization/adapters:** an NF4 QLoRA demonstration is not a guarantee of compatibility with the competition's QAT W4A16 target. Pin base/tokenizer/chat-template/module mapping, validate a tiny adapter in the official serving stack, and check tool-call formatting before scaling.
6. **Compaction distribution:** train/evaluate with the same observation truncation and reasoning-retention behavior as the official runtime. Record masked tokens and never supervise on imagined tool outputs.

## What this pass did not establish

The fifth search located a survey of on-policy distillation, not a new primary tool-distillation experiment. It remains discovery-only. The OpenReview result titled “Causal Decomposition of LLM Agent Failure via Oracle-...” was blocked by browser verification; its methods/results are not used. No paper novelty, Gemma score, runtime gain, training result or paid compute was produced here.

