# Research decisions after runtime qualification

The exact retrieval and verified-edit actors passed the released runner on an
authored synthetic fixture (Kaggle 362633773). This is integration evidence, not
Gemma repair accuracy. The 512-token competition entry 362626831 is accepted and
was still `Notebook Running` at the latest authenticated check. The last scored
entry is 0.15. Neither 0.22 nor a retrieval gain has been established.

## Sources inspected and transfer limits

- [Agentless, v1](https://arxiv.org/html/2407.01489v1): staged localization and
  repair simplify the action space. Its external SWE-bench Lite numbers are not
  our Gemma numbers. Keep normal repository search as the control and measure
  whether optional retrieval produces additional correct patches. Do not infer
  repair accuracy from file recall, or copy benchmark answer patches.
- [mini-SWE-agent control flow](https://github.com/SWE-agent/mini-swe-agent/blob/main/docs/advanced/control_flow.md):
  completion is an explicit exit transition. Our official runner instead expects
  a successful `submit_patch` followed by final text. Keep the existing terminal
  submit candidate as a separate efficiency experiment; importing another
  scaffold's magic shell marker would not terminate our ADK runner.
- [Scaling Test-Time Compute for Agentic Coding](https://arxiv.org/html/2604.16529v1):
  compact rollout summaries preserve useful hypotheses for selection and reuse.
  Full parallel tournaments are a poor first fit for our five-minute issue
  envelope. A bounded future adaptation is to preserve one tested candidate and
  a compact failure ledger before one justified alternative. Test under equal
  wall budgets, including the time spent constructing the ledger.
- [CodeRescue](https://arxiv.org/html/2607.19338v1): reflect, replan and escalation
  differ in cost and conditional utility. Its experiments use code-generation
  benchmarks and different cheap/strong model pairs, not this offline repository
  repair stack. We cannot transfer its routing scores or use mixed external
  models during competition inference. The useful hypothesis is to condition a
  bounded retry on concrete execution evidence, not add another mandatory
  reasoning loop. Conformal expected-cost control does not guarantee solve rate.
- [SWE-smith](https://arxiv.org/abs/2504.21798): executable task synthesis and
  trajectories support real post-training. No dataset bytes or trajectory
  licenses were audited in this continuation. Any training launch remains gated
  on asset-level licensing, repository split, overlap audit and an exact-model
  adapter application contrast. A successful adapter load is insufficient.

No implementation was copied from these sources. Our helpers remain independently
written. Paper results do not establish our score or competition feasibility.

## Implementation completed in this continuation

Added a standalone CPU attachment preflight. It checks Python 3.12, the frozen
task manifest, competition mount layout, official wheelhouse presence, pinned
31B model config and referenced shard presence, all frozen compatibility wheel
hashes, and acquired-wheel consistency against its attached manifest. It reports
all failed groups without installing packages, loading a model or reading issue,
patch, test or snapshot contents. Model weight bytes are not authenticated by a
presence check; acquired manifest identity is recorded but not independently
authenticated. Four authored-fixture tests cover corruption, missing mounts,
read-only behavior and manifest path containment.

This addresses the observed empty-input editor and avoids blindly repeating a
GPU launch. It does not replace reference/empty controls, SDK qualification,
GPU-quota checks or the actual paired repair comparison.

## Ranked execution queue

1. Clean private comparison copy; verify mounted calibration output and numeric
   quota; run attachment preflight on CPU.
2. Run the existing frozen retrieval pair: eight new metadata-selected tasks,
   same 31B/512, same limits, counterbalanced order, reference/empty controls.
   Preserve errors and failed controls in the primary denominator.
3. If integration and repair results justify it, confirm the unchanged candidate
   on a separate larger panel. Do not retune on consumed tasks.
4. Test verified editing independently; do not bundle retrieval, editing and
   recovery changes into an uninterpretable contrast.
5. Test terminal completion for saved time and resolution; repeated submissions
   are not by themselves evidence of lost repairs.
6. Only then implement bounded evidence-based recovery or train a narrow adapter
   against a quantified residual failure class.

A new competition entry is not justified merely by these engineering checks.
Preserve the original scored archive and current in-flight concise entry.
