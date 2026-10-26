# Research decisions, 26 October 2026

Current signed-in Kaggle submission check: **0.15**, the first 31B five-tool baseline. This is the public score; the private score is unknown. The new helper's 13/25 all-file localization hits are a separate development diagnostic, not 52% repair accuracy.

## Primary sources and what transfers

- [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent): a small shell-oriented interface and linear history are strong baselines. Its advertised results use different models/settings; they are not Gemma competition predictions. Retain the measured concise baseline as control rather than assuming a more complex scaffold wins.
- [DeskCheck](https://arxiv.org/html/2610.23782v1): simulate the relevant execution path, then audit the patch against issue requirements. Adaptation hypothesis: one bounded path/requirement check when source is already located. Its full multi-stage approach and larger token usage do not automatically fit our five-minute envelope. No paper-specific score is claimed for our agent.
- [RETRACE](https://arxiv.org/html/2608.08950v1): infer the problem a patch actually solves, then compare it with the requested behavior. Potential bounded review: inspect a compact diff before revisiting the issue, detect a mismatch, and allow one targeted repair. It needs an independent context to preserve the intended separation; simply adding more self-review prose is not the same method.
- [Scaling Test-Time Compute for Agentic Coding](https://arxiv.org/html/2604.16529v1): compact summaries can preserve useful hypotheses and failure evidence across attempts. Full tournaments multiply model work. Adaptation hypothesis: preserve one tested patch and a short failure ledger before a bounded alternate attempt. Do not destroy a working patch based on an unsupported critique. Extra compute must fit the same total inference envelope.
- [IssueLoc-Bench author analysis](https://mohammadnouralawad.wordpress.com/2026/10/10/cost-effective-repository-exploration-agentic-issue-localization/): measure exploration separately and distinguish a ranked starting point from a strict file gate. Our retrieval remains a soft handoff with an escape route to normal browsing. Historical reference-file labels are incomplete descriptions of valid repairs; missing them is not proof that a generated patch is wrong. Alternative-model cost results do not justify mixing models in this competition.

## Competition implementations inspected

- [happyc0der/gemma-swe-agent](https://github.com/happyc0der/gemma-swe-agent): its README reports many real experiments, small score fluctuations, prompt regressions, silent no-op fix scripts, stale follow-up edits and repeated malformed edits. These are author-reported findings under older harness/model-serving setups, not independently reproduced here. They motivate an edit-interface experiment, not copying its winning score or prompt. No source code was copied.
- [Gosling-dude/gemma4-developer-agent](https://github.com/Gosling-dude/gemma4-developer-agent): useful SDK fixture, navigation and test-discovery design. It explicitly says real Gemma performance was unmeasured. Its historical claim that thinking budgets are not enforced conflicts with our pinned-stack HTTP test; do not import it into our current configuration. No source code was copied.

## Concrete implementation and test order

1. **Retrieval access:** existing candidate, hash-frozen. Real SDK compile and fixture execution first, then eight fresh metadata-selected paired repair tasks. Exclude 61 known actor exposures and the 25-task localization panel. Keep all errors/control failures in the primary denominator.
2. **Verified line editing:** new standalone prototype `agent_tools/verified_line_edit.py`. Replace a freshly read inclusive line range only when the entire source hash matches; reject no-ops, stale inputs, invalid Python and protected/out-of-scope paths. Report actual before/after hashes. This tests whether avoiding duplicate old-string copying and silent writes helps. Parsing is not behavioral verification. Atomic replacement is preceded by an optimistic hash check, not an OS-level compare-and-swap.
3. **Bounded patch audit:** stage only after the above access changes have separate results. Check source/patch behavior against explicit issue cases; one repair attempt, preserving previous verified bytes. Our evidence-led prompt lost 3/8 versus 4/8, so more review instructions are not presumed helpful.
4. **Training:** use failure classes and publicly accessible, license-compatible data only after inference/interface measurements. Avoid training on the evaluation panel or targeting hidden instances. Do not call external models in submitted inference: the competition runs offline with one allowed Gemma base throughout the agent tree.

## Rules checked in the signed-in competition UI

[Overview and harness rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview): 12-hour total inference budget including sandbox setup and excluding patch verification; skills share the persistent sandbox and central budget; all agents use the same supported Gemma base; L4 sessions have no internet. Current support includes 31B, 12B, E4B and E2B.

[Rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules): one competition submission per day, up to two final selections. External development data/tools are allowed subject to accessibility, cost and licensing conditions. These permissions do not turn external APIs into allowed online inference tools. Keep Competition Data out of the public repository. Any reused implementation needs a compatible license and attribution. Our new helpers are independently written.

No new leaderboard submission follows merely from a paper idea, unit-test pass or localization improvement. Prepare the best valid measured candidate and review its exact archive before the user's final competition Submit action.
