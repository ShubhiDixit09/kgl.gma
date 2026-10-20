# Verification, test selection and compute allocation

As of 20 October 2026. Primary sources retrieved with TinyFish; relevant methods, evaluations and limitations inspected. These are published author results, not our reproduced measurements. Search-only sources are not treated as evidence.

## Closest prior art

| Work | What was established | What remains unresolved for this competition |
|---|---|---|
| [ExecCritic, September 2026](https://arxiv.org/html/2609.09133v1) | Separates independently generated tests from repair; qualifies clean baseline failures and freezes tests. With the same base repair agent, weak generated tests reduce resolution from 61.2% to 57.3%, while stronger tests raise it to 65.3%. Role-specific training composes to 72.6%. | The authors explicitly say the composed gain is not compute matched. A clean failure on the buggy repository does not establish a correct behavioral expectation. Separate roles do not make errors statistically independent. Reproduce a frozen-test baseline before claiming improvement. |
| [TestGRAD, October 2026](https://arxiv.org/html/2610.10242v1); [author page](https://www.jiayuanzhou.com/blog/testgrad/) | Optimizes tests to separate a fixed pool of patches; reuses test infrastructure, updates tests, and compresses repeated failure patterns. On 500 Verified tasks it reports 84.2% selected success from a four-agent pool whose best source scores 79.2%; strongest selection baseline scores 80.6%, oracle coverage 87.0%. | This is selection over existing strong leaderboard patches, not an end-to-end single-Gemma result. Reported selector overhead is 12.2–23.0 minutes and 670K–1.67M tokens per instance depending on optimizer. A differential result is not necessarily a valid oracle. Its full test CRUD mechanism cannot be assumed to survive this competition's protected-file stripping. |
| [SWE-Mutation, May 2026](https://arxiv.org/html/2605.22175v1) | Provides 2,636 mutations of 800 instances, including multiple languages; strong test generation remains weak at verifying reference correctness and detecting semantically harder mutants. DeepSeek V3.1's reported verification/detection rates are 10.20%/36.15%. | Mutation detection is not equivalent to selecting correct real repairs. Mutant construction, equivalence, valid inputs and reference-test quality affect the metric. Need benign transformations and real failed patches as controls, not just easy synthetic faults. |
| [AdverTest, February 2026 v1](https://arxiv.org/html/2602.08146v1) | Coevolves test and mutant generators. Evaluates real Java bugs from Defects4J and GrowingBugs, 247 defects and 727 methods in total. Mutation-guided testing is already established. | Evaluation has paired fixed/buggy versions; such privileged reference information cannot be used by our deployed agent. The Java results do not establish performance on Python repository repair or the competition's cost envelope. |
| [AI21 budget-aware execution, July 2026](https://www.ai21.com/blog/improving-best-of-n-with-budget-aware-execution-for-swe-agents/) | Trains Resolve-Now and Resolve-Later predictors using test outcomes, patch/search consistency, confidence and metadata. On a 123-issue SWE-rebench slice, reports up to 44% compute savings; sequential cascades impose 20–41% latency overhead. | Small split, proprietary models and orchestration; confidence does not transfer automatically to Gemma. Early stopping and marginal-gain allocation are already prior art. Cross-model cascades are incompatible with the single-base-model rule, but same-model candidate allocation remains testable. |
| [AI21 structured test-time compute, January 2026](https://www.ai21.com/blog/test-time-compute-swe-bench/) | Structured plans and explicit branching/selection are compared against a bash-only ReAct baseline. The report argues for managing value and cost at intermediate actions. | Primary industry report rather than a fully reproduced academic comparison. Some results are chart-only; no missing numerical values are inferred. General orchestration is not our novelty. |

The broader agent review adds [R2E-Gym](https://arxiv.org/html/2504.07164), [PatchDiff](https://arxiv.org/html/2503.15223v1), and [Rethinking the Value of Agent-Generated Tests](https://arxiv.org/html/2602.07900v2). Together they show that verification quality, candidate quality and extra compute must be separated. More tests, more agents, or more reasoning tokens do not by themselves establish better repair.

## Three different questions that must not be conflated

1. **Does this observation distinguish candidates?** A pass/fail vector can answer this without knowing which candidate is correct.
2. **Is the expected outcome warranted?** The issue, supported API semantics, existing invariants and legitimate input domain must support the assertion. A confidently generated expectation is not ground truth.
3. **Is this the best use of remaining time?** A valid discriminating test may still cost more than another localized candidate or a targeted existing regression test.

An optimizer that solves question 1 alone can prefer a highly discriminating but wrong test. A mutation-killing score can reward arbitrary rejection of valid behavior. An early-stopping model can become confidently wrong when moving to unseen repositories.

## Proposed research hypotheses, not novelty claims

### H1 — Qualification of behavioral evidence

Hold candidate patches fixed. Compare:

- ordinary pass-count selection;
- independent frozen reproducer tests, in the spirit of ExecCritic;
- disagreement-targeted tests, in the spirit of TestGRAD;
- the same tests plus explicit validity and invariance checks.

The last arm requires a stated issue clause, a justified expected result, correct baseline state, stable repeated execution, legitimate input, and a check for collateral rejection of permissible alternative implementations. Invalid execution and setup failures must be distinct from assertion failures.

**Primary outcome:** selected patch correctness using the official offline grader. **Secondary:** false rejection of correct candidates, ambiguity frequency, and full wall time. A drop in false rejection without improvement in selected success is informative but not a leaderboard gain.

A key ablation removes the invariance control while holding test count, candidates, model and token budget fixed. Another randomizes candidate order to detect selector position bias.

### H2 — Action choice under a fixed budget

Given a compact evidence state, choose among inspecting one missing dependency, reproducing behavior, testing a boundary, making another candidate, or finalizing. Compare against fixed stage budgets and a calibrated same-model early-stop baseline.

Do not initially claim a global task scheduler: the submission API must expose the required cross-task state before such a policy can be implemented. Within-task decisions can use the documented `get_status()` signals and sandboxed skill helpers.

The prediction target is incremental held-out resolution per elapsed second, not a self-reported confidence score. Build a conservative tabular/logistic baseline before training an RL policy. Off-policy evaluation of missing actions is not a causal estimate; randomized pilot action choices or paired rollouts are needed.

### H3 — Controlled perturbations of issue semantics

Create paired tasks where a minimal contract change changes the correct behavior while preserving most names and vocabulary; pair them with meaning-preserving paraphrases. The candidate system should change the repair for the former and preserve it for the latter.

This operationalizes the supplied counterfactual-learning notes. It does not establish that the model has learned causality. Each altered contract needs independently validated executable tests, and changed task difficulty can confound the comparison.

Use public training tasks or separately licensed repositories. Never manually alter or label hidden competition test records. Any gold-derived variants are offline training/evaluation resources, not runtime observations.

## Failure conditions and stopping rules

- If oracle candidate coverage is low, improve localization/generation before investing in a selector.
- If generated tests commonly reject correct alternatives, disable their hard-filter role; retain them as uncertain evidence.
- If short, fixed policies match adaptive policies at equal time, prefer the fixed policy.
- If the gain disappears on an unseen repository, do not publish it as general capability.
- If the helper cannot fit the official YAML/skill sandbox, reject it as a submission design even if it is useful offline.
- If training improves synthetic rewards but reduces real repair, stop training and inspect reward contamination.

Before making a novelty claim, compare implementation-level mechanisms with ExecCritic, TestGRAD, R2E-Gym, SWE-Replay, mutation-guided testing and the budget-aware classifiers. The likely contribution is a precise empirical finding and reproducible resource under a constrained local model, not the mere combination of those components.
