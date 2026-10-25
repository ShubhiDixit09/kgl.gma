# Evidence-driven improvement plan

Status: hypotheses and evaluation design, not measured score gains. Keep the current competition submission unchanged. The eight-task evidence-led screen previously recorded as queued was found to be serialized notebook JSON presented as a Python Script. Stop that version; do not count it as an actor experiment. Use the verified script exporter and remote source readback before spending GPU time.

## What the observations actually support

The completed 12-task development pair is 4/12 versus 3/12 (512 versus 2048 thinking tokens). Only three tasks are discordant: two favor 512 and one favors 2048. Actor time totals are approximately 61 minutes per arm. Neither a better reasoning policy nor faster throughput is established. Reference controls pass 10/12; retain both failed controls in the main denominator and report the calibrated subset separately. A gold-patch control is an environment check, not the achievable ceiling of a model.

The earlier 48-trace audit found 149 extra submit calls in nine traces, all returning ok, with no edit_file calls after first submit and one observed patch size per submitting trace. This supports testing terminal behavior for efficiency. It does not establish that removing those calls fixes more issues. Equal patch size is not proof of byte-identical patch content; command-based edits also require separate inspection.

## Research synthesis and limits

1. **SWE-agent (NeurIPS 2024): interfaces matter.** Its agent-computer interface changes how models navigate, edit, and observe execution. Transferable idea: reduce ambiguity in tool feedback and avoid repeated truncated reads. Its reported benchmark results do not predict Gemma's competition score. https://papers.nips.cc/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html
2. **SWE-smith (2025): diagnose where trajectories fail.** The paper reports localization/reproduction stalls and repetitive actions in its trained 32B model; 53% of its failures are associated with limits. This independently motivates our stage-specific analysis. Its public task/trajectory resources are a candidate training source, subject to competition rules, licensing, overlap, and tool-format review. Do not feed benchmark solutions to the actor. https://arxiv.org/html/2504.21798v1
3. **Agentless (FSE 2025): localization, small repair candidates, execution-based selection.** It separates file/function/edit localization and uses regression and generated reproducer tests. Crucial caveat: many tests reproducing the original issue still fail to validate a correct developer patch. Therefore a self-generated failing test is supporting evidence, not an oracle. Its many-sample recipe does not fit our current five-minute cap unchanged. https://arxiv.org/html/2407.01489v2
4. **SWE-Search (ICLR 2025): backtracking can help, but costs compute.** Borrow bounded alternatives at a diagnosed dead end; do not port a full tree search into our deadline-constrained runner before throughput is measured. https://arxiv.org/abs/2410.20285
5. **mini-SWE-agent: keep a strong simple control.** Its official implementation is a useful harness/interface reference, not evidence that replacing the competition harness automatically helps. https://mini-swe-agent.com/latest/

The relevant ML principles are split integrity, error analysis, orthogonal interventions, and distribution shift. Weight decay, dropout, and Adam do not fix agent control flow unless weights are actually trained. A familiar-repository public panel cannot measure hidden-repository generalization.

## Ranked work, with decisions rather than a prompt sweep

| Priority | Intervention | Diagnostic and decision |
|---|---|---|
| 0 | Executable-source and environment gate | Compile exported script, verify remote source exactly, run import/config validation without a model, then reference/empty controls. Stop on wrong format, changed model/config hashes, or unusable controls. |
| 1 | Separate localization from edit quality | On a fixed diagnostic panel compare normal context with evaluator-supplied *source-file paths only* from developer patches. This is explicitly an offline oracle diagnostic, never a submission feature or held-out score. A substantial gap prioritizes retrieval; a small gap prioritizes repair/verification. Keep gold files and diagnostic outputs outside actor packages. |
| 2 | Bounded retrieval tool | Prototype lexical identifier retrieval plus Python AST signatures, bounded snippets, caller/test references, explicit truncation and next ranges. No external embeddings or index over future history. Test recall/context size offline, then compare with the current tools using the same model and budget. |
| 3 | Evidence-led repair | Finish the already frozen baseline-versus-evidence-led contrast after the source-format gate. No extra terminal instruction in this experiment: isolate one factor. Track first source edit, empty patches, malformed calls, repeated calls, validation outcomes, and wall time as well as resolution. |
| 4 | Verified candidate preservation and one bounded alternative | Save the current candidate before another attempt. Switch hypotheses only after a failed targeted test or repeated no-progress evidence and with enough remaining time for verification. Preserve the last candidate passing known regressions. Never use hidden scorer tests to select among candidates. |
| 5 | Targeted LoRA rather than bulk finetuning | Only after failure analysis: select reproducible successful trajectories, normalize tool schemas to the official SDK, remove reference/test leakage, split by repository, and verify license/rules. Start with short tool-recovery/localization examples. Retain a no-adapter control; require startup, memory, latency and unseen-repository gains. No adapter training has been launched. |

## Distinctive design hypothesis

A compact repair agent should carry an evidence ledger instead of a longer free-form plan: issue claim, source location and file digest, proposed invariant, baseline test result, edit, post-edit result, and known verification gaps. Keep it in /tmp, out of the patch. Each next action must resolve an explicit missing item. Retrieval returns enough context to justify an edit; verification checks the invariant and a nearby counterexample. This is a design hypothesis assembled from the failure evidence and literature, not a published method or proven score gain.

Use a conservative state sequence: locate → explain one failing behavior → make a supported source edit → run focused existing tests/counterexample → inspect diff → submit once → finish. Phase limits are soft and must be measured; never force an unsupported edit merely to beat a timer. A custom tool or callback must be checked against the pinned SDK before packaging. Prompt text alone cannot guarantee termination or budget enforcement.

## Evaluation and compute discipline

- Separate a repeatedly inspected diagnostic panel, a repository-held-out development panel, and a locked final confirmation panel. Freeze repository splits and exact hashes before outcomes. Exclude all known exposures; do not call a panel pretraining-clean.
- Start with eight paired tasks to reject operational failures, not to announce a winner. Counterbalance arm order and share the same model server. Keep every selected task, error, timeout and failed control.
- Advance only one candidate at a time. A screening pass means no additional environment failures and a plausible paired gain tied to the intended mechanism; it triggers a larger independent test, not submission.
- Confirm on at least 24 fresh tasks across additional repositories if available. Report paired wins/losses, exact uncertainty, empty patches, runtime including setup and verification, and regressions. A small uncertain difference means inconclusive, not automatic promotion. Expand the fixed panel only under a prespecified rule and remaining quota.
- Measure actual official-configuration end-to-end throughput. Current local actor times do not include all hidden scoring overhead; project conservatively against the official wall limit after verifying it from current rules.
- Do not launch broad temperature/budget/model/LoRA sweeps. Every run gets a hypothesis, changed factor, primary metric, stopping rule, hashes, and a cost ceiling first.

## Immediate next actions

1. Cancel malformed queued version and record the reason honestly.
2. Use scripts/build_verified_kaggle_script.py to produce Python, not notebook JSON. Read back the saved remote source before any run.
3. Finish the frozen evidence-led contrast; stage the evaluator-only localization diagnostic next.
4. Use the diagnosis to choose retrieval tooling or repair-data training. Avoid simultaneous changes and avoid claiming victory from familiar-task gains.
