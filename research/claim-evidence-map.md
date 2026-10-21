# Claim-to-evidence map

As of 22 October 2026. This map connects research decisions to primary sources
and our own artifacts. Numerical comparisons, settings and detailed limitations
remain in the linked synthesis. Proposed mechanisms have no measured gain yet.

| Claim or decision | Primary source / own artifact | What the evidence supports | Boundary for our project |
|---|---|---|---|
| Editing and observation interfaces deserve a controlled baseline | [SWE-agent](https://arxiv.org/html/2405.15793); [agent review](agent-literature.md) | Interface choices affected repair in the authors' tested model/scaffold | Does not establish the best interface for Gemma or a gain from our prompt |
| Candidate generation and candidate selection must be measured separately | [Agentless](https://arxiv.org/html/2407.01489v2), [SWE-Gym](https://arxiv.org/html/2412.21139v2); [agent review](agent-literature.md) | Correct-candidate coverage can exceed selected success | Selection cannot rescue a pool containing no correct patch; extra sampling must be charged |
| Generated tests can harm repair | [ExecCritic](https://arxiv.org/html/2609.09133v1); [verification review](verification-literature.md) | Test quality and role training materially affect outcomes in that setup | Its composed gain is not compute matched; independent prompts do not imply independent errors |
| Disagreement-targeted testing is an established baseline | [TestGRAD](https://arxiv.org/html/2610.10242v1); [verification review](verification-literature.md) | Optimized tests select among existing candidate patches | Selection over strong patch pools does not establish end-to-end single-Gemma repair within our time cap |
| Preservation conditions need a justified input domain | [Poracle](http://www.jooyongyi.com/papers/TOSEM23.pdf); [causal review](causal-verification-extensions.md) | Differential checks can exploit developer-supplied preservation conditions | Automatically inferred Gemma conditions do not inherit the paper's assumptions or precision guarantee |
| Simple context handling must be a baseline | [The Complexity Trap](https://arxiv.org/html/2508.21433v3); [budget/context review](budget-and-context-extensions.md) | Observation masking is competitive with summarization in tested configurations | Model-specific degradation and different context budgets prevent a universal ranking |
| Better-looking evidence need not improve final resolution | [Validation Evidence in LLM Repair Agents](https://arxiv.org/html/2607.28871v1); [recovery review](recovery-research-2026-10-22.md) | Buggy-state feedback improves evidence measures more clearly than repair success | Include an attention control and score final task resolution; gold replay remains offline |
| An error's surviving consequences matter for diagnosis | [TrajDebug](https://arxiv.org/html/2608.06346v1); [recovery review](recovery-research-2026-10-22.md) | Evidence-backed error-state tracking helps in the authors' diagnostic evaluation | A large separate critic and oracle-assisted reruns are not our submission implementation |
| A misconception in an implementation plan can be consequential | [Poison Valleys](https://arxiv.org/html/2610.21514); [recovery review](recovery-research-2026-10-22.md) | Controlled plan/hypothesis interventions affect generated code and violated obligations | Two synthetic extensions do not estimate natural failure prevalence; internal beliefs are not observed |
| Deleting a faulty memory can leave unsupported downstream state | [Dependency-Guided Rollback Repair](https://arxiv.org/html/2608.10502v1); [recovery review](recovery-research-2026-10-22.md) | Explicit dependencies support selective invalidation and replay | Assumes diagnosed faults and instrumented provenance; transfer to our repository agent is unmeasured |
| Small diffs or structured replacements do not guarantee semantic preservation | [If It's Not Buggy, Don't Fix It](https://arxiv.org/html/2609.10123); [recovery review](recovery-research-2026-10-22.md) | Iterative repair can damage correct programs and cycle | Blind single-file C++ repair differs from issue-driven Python repositories |
| Retaining an incumbent and stopping conservatively are prior art | [Verify, Repair, Repeat, or Stop?](https://arxiv.org/html/2607.17641); [recovery review](recovery-research-2026-10-22.md) | Calibrated stopping and guarded retention expose damage/cost trade-offs | Verifier independence, calibration and shifted distributions need separate checks |
| File hashes establish declared-input identity, not complete evidence validity | [Matoi](https://arxiv.org/html/2610.21394v1); [helper limits](../docs/evidence-helper.md) | Omitted dependencies and history-sensitive state limit evidence reuse | Authorization results are not repair results; our explicit-file helper has no complete dependency guarantee |
| Our official 12B runtime was exercised | [Smoke measurement](../results/official-smoke-2026-10-21.json), [notebook archive](../notebooks/README.md) | Three recorded runs on one public training task, with packages and limits | Adaptive same-task development; no held-out score, training result or leaderboard claim |
| The follow-up baseline matches the measured hygiene policy | [Recovered configs](../experiments/measured-smoke-2026-10-21/manifest.json), [bindings](../experiments/frozen-suite-v2-bindings.json) | All measured config hashes recovered; the paired builder changes only instruction | Local checks do not establish official compilation or a successful new run |
| Workspace restoration and claim retraction might interact | [Factorial design](../experiments/recovery-factorial-v1.json), informed by the recovery sources above | A falsifiable research question with explicit controls | Unexecuted hypothesis; algorithmic novelty and performance gain are unestablished |

The blocked ACM paper [Looping Is Not Reliability](https://dl.acm.org/doi/abs/10.1145/3843282.3844438)
is a close prior-art lead. Its full text remains unavailable in our record, so we
make no detailed claim about its findings and do not treat novelty as settled.

Official competition sources and their retrieval provenance are in the
[competition guide](../docs/competition-guide.md). Rules and permitted deployment
interfaces constrain the implementation; a paper's use of a tool or model is not
evidence that our competition permits it.
