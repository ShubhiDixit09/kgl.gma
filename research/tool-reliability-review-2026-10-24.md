# Tool reliability and stronger baselines — 24 October 2026

## Decision

The completed 12B arm of V14 resolves 1/6 under environment V3, with three empty patches. Its other two failed patches change only a reproducer or a workspace `.netrc`. Its successful Rich patch also includes output artifacts. Repeated hygiene instructions have not produced reliable source repair. The 31B server now starts successfully in 313.389 seconds; repair outcomes remain pending. Neither this startup nor a schema-valid prompt establishes a competitive agent.

Keep the model-only comparison running unchanged. In a separate experiment, compare the existing concise 31B policy with exactly that policy plus bounded recovery from malformed edit calls. This tests an externally motivated failure mode; our V14 scalar logs do not establish parser errors as the cause of our failures. Inspect actual traces before making that diagnosis.

## Newly read primary participant studies

### Teacher comparison on 124 locally calibrated tasks

[Ruijie Zhu, discussion 747168](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747168), main post and comments read in Chrome. The author reports 54/124 and 53/123 for repeated 31B runs, versus 58/124 and 59/123 for two teacher models. Nineteen of 123 task outcomes flipped across the Gemma repeats. The 73/123 union is an oracle upper bound across four runs, not a deployable selector's score.

The 25-minute cap, 50 calls, older swegemma 0.2.7 and author-corrected environments differ materially from our scorer and submission budget. The study cannot prove an intrinsic model ceiling or that fine-tuning is useless. It does show why a small local prompt gain cannot be trusted without repetition. Its reported edit-call corruption around docstrings motivates an admissible prompt fallback; changing the host parser is outside our submission surface.

### Thinking, tools and runtime ablations on 129 tasks

[Ayush Thakur, discussion 746250](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250), full post and comments read. A controlled reference used temperature 0.2, 4096 thinking tokens and summaries enabled. Disabling thinking fell from 48 to 23 resolved tasks; hiding summaries fell from 51 to 35 in the reported matched comparison. These are single-run author results, not our reproduction. Keep thinking and summaries enabled; do not infer that 4096 is necessarily better than our 2048 under a five-minute limit.

The author reports a 55-to-48 change when repeating the same selected configuration. Adding an analyzer changed 50 to 51 and does not justify a more complex architecture. Halving calls from 50 to 25 reduced runtime but lost 14 repairs. Thus fewer calls, lower tokens and cleaner intermediate metrics are not sufficient acceptance criteria. Empty semantic graph searches also concern that particular integration; they do not prove all graph-based localization is ineffective.

### Runtime calibration and empty prompts

[Follow-up discussion 747857](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747857), full main post read. Removing concurrent load from the author's B40 server reversed an earlier hardware conversion. Count the actual serving workload and distinguish prompt-plus-completion throughput from decode speed. Their 5.5-minute Kaggle cap is a chosen operating point, not an official rule.

The follow-up's shorter-cap paired comparison gave an exact McNemar p of 0.58. Its 150-second timeout prompt pair resolved 44 versus 43 but had two versus eight test-patch conflicts. Empty prompts saved tokens without demonstrating better repair quality. This supports keeping a concise integrity/finalization instruction rather than deleting all instructions. The author's timeout comparisons do not justify changing our command timeout, verification timeout or total budget in the prompt-only recovery test.

## Maintainer documentation cross-check

[mini-SWE-agent v2 migration](https://mini-swe-agent.com/latest/advanced/v2_migration/) documents native tool calling as the new default; older text-block extraction is a different interface. The [SWE-bench Verified methodology](https://www.swebench.com/verified) explicitly warns that v1 and v2 results need not be comparable. Some FAQ/search excerpts still describe the older interface. Do not copy legacy completion markers or assume fenced shell text executes in this competition. Our agent must call the official tools, and finish through submit_patch.

No external prompt, model output, dataset or implementation from these sources was imported. These are design references, with source-specific environments and sampling uncertainty retained.

## Frozen experiment

- Control: exact existing concise policy, SHA256 `2fe28be523d3ce03b0457cc6a68f9c2776017c8ffa747d8aba2c886d345ea3b8`.
- Candidate: same policy plus native-call reminder, one shorter edit retry, then a guarded Python replacement through run_command; SHA256 `ccd32ee854518e5f315aa748f78a426c111d89648699762fac7dad08d7a4e6eb`.
- Same 31B base, five tools, seed 17, temperature 0.2, thinking 2048 with summaries, 8192 output tokens, five minutes, 40 calls, 60 turns, 90-second actor commands, 300-second local verification.
- Same environment V3 and all six inspected task IDs. Two reference-failing tasks remain explicitly uncalibrated and in the denominator.
- One server shared sequentially by both arms, fixed control-first order. This reduces startup cost but does not remove order, cache or stochastic effects. No repeated-seed or transfer result is yet established.
- No arbitrary parser patches, hidden answers, protected-test edits, certificate bypasses or per-task gold-derived fixes.

## Acceptance and next research

Track resolved tasks, total time, empty/source/scratch-only patches, rejected edit calls, repeated malformed calls and whether fallback actually executes. A regex diagnosis alone cannot establish why an edit failed. Preserve raw traces privately and export scalar summaries. Do not call lower retry counts a repair gain if resolution falls. If the pair appears better, repeat with reversed order/seeds and test untouched repositories before promotion.

The longer-term work is still a repository-disjoint, execution-verified training pilot with correct native tool formatting. The existing SWE-smith/SWE-Gym research notes already explain data diversity, success-selection bias, licensing and overlap checks. More reading or a larger dataset is not itself evidence of a better agent; require a measured base-versus-adapter comparison within the same runtime envelope.
