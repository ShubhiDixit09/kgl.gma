# Local notes: verified concepts, corrections, and research hypotheses

Reviewed 2026-10-20. **All extracted text of the four prioritized PDFs was read, including references: 79 PDF pages.** Six actual pages were rendered and visually inspected to check equations and important claims. Several equations missing from the text extraction are present in the original PDF; missing extraction is not evidence that the document omitted the mathematics.

These are useful course foundations. They are not evidence of a new software-agent method, and some statements need correction before being turned into experiments.

## Coverage and page map

Page numbers below mean the physical PDF page, starting at 1.

| Short name | Verified source | Pages read | Main material |
|---|---|---:|---|
| **UL/RL** | [PDF Textbook Creation Plan.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/PDF Textbook Creation Plan.pdf>) | 1–19 | K-means pp. 2–3; Gaussian anomaly detection pp. 3–6; PCA pp. 6–7; collaborative/content-based recommenders pp. 7–11; MDPs, Bellman targets, DQN, replay and Lunar Lander pp. 11–16; synthesis/references pp. 17–19. |
| **DL1** | [Deep Learning 1.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/Deep Learning 1.pdf>) | 1–21 | Logistic regression and cross-entropy pp. 2–4; computation graphs and gradients pp. 5–7; vectorization pp. 7–9; shallow/deep representations and initialization pp. 9–13; matrix shapes/backpropagation pp. 14–16; parameters/hyperparameters and optimization pp. 16–18; references pp. 19–21. |
| **DL2** | [Deep Learning 2.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/Deep Learning 2.pdf>) | 1–18 | Train/dev/test and error diagnostics pp. 1–4; regularization pp. 4–6; normalization, initialization and gradient checks pp. 6–8; mini-batches/momentum/RMSprop/Adam pp. 9–13; tuning pp. 14–15; batch normalization, softmax and TensorFlow pp. 15–17; references pp. 17–18. |
| **Advanced ML** | [PDF Notes for Machine Learning Course.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/PDF Notes for Machine Learning Course.pdf>) | 1–21 | Representations and forward propagation pp. 1–6; multiclass/multilabel and stable logits pp. 6–10; evaluation/error analysis pp. 11–14; trees, entropy, information gain and stopping pp. 14–16; bagging/random forests/boosting pp. 17–18; references pp. 19–21. |

Visual checks: UL/RL p. 12; DL1 pp. 7 and 13; DL2 p. 16; Advanced ML pp. 16 and 18. Temporary renders are under `tmp/pdfs/local-notes-review/`. This was a read-only review of the source PDFs.

I also inspected selected method/result pages in the three supplied research papers listed later. Their coverage is explicitly narrower than the complete four-note review.

## Competition constraints change how these ideas can be used

**Downloaded-harness clarification:** packaged helper files must use the allowed
extensions, so `.sh` files are rejected even though shell commands can be executed
through `run_command`. Use `.py` for packaged scripts. The similarity tool resolves
symbol-name queries against supplied vectors; it is not a free-text query encoder.

The official competition text recovered in this workspace states that every agent/subagent must share one of the four allowed Gemma 4 bases; different roles may use different permitted LoRA adapters. Submission configuration is declarative ADK, with harness tools, `agent_tool` subagents, and skills whose Python/bash scripts run through `run_skill_script` inside the persistent sandbox. Script execution shares filesystem state and consumes the central budget. The evaluation has a 12-hour overall generation/setup limit. These details are supported by the local copies of the [model/harness rules](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/tmp/official/text/gemma-4-developer-agent-pages-model-selection,-budget,-and-harness-rules.md>) and [evaluation](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/tmp/official/text/gemma-4-developer-agent-pages-evaluation.md>).

The [official data description](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/tmp/official/text/gemma-4-developer-agent-pages-data-description.md>) provides 129 development tasks from FastAPI, Rich, Requests and HTTPX, along with call/dependency graphs and 256-dimensional symbol embeddings. About 120 hidden tasks come from private repositories and are divided between public/private leaderboard splits. Therefore, the public tasks are a development resource, **not an untouched benchmark** once used for prompts, training, or model selection.

Consequences:

- A useful control policy must fit the permitted config, instructions, adapters and sandboxed skills. We cannot invent an alternative unrestricted submission runtime.
- The built-in `search_similar_code`, `get_code_neighbors`, and `get_code_subgraph` already supply semantic/structural retrieval. “Adding a code graph” is neither a contribution nor an implementation priority.
- Role specialization can vary adapter/prompt/tool permission, but cannot mix a large coder with a different small base.
- All exploratory tests, candidate checkpoints, scripts and adapter calls need cost accounting. The metric is task resolution under the shared limit; more internal activity is not success.
- Leave-one-repository-out development across four repositories is more informative about transfer than a random issue split alone, but four public repositories still cannot establish generalization to the private distribution.

## Concepts from these specific pages that earn an experiment

| Foundation in the notes | Exact transferable idea | Experiment in the allowed environment | What would invalidate the hypothesis? |
|---|---|---|---|
| **Advanced ML pp. 15–16:** entropy, weighted information gain, recursive stopping | Choose an observation that separates remaining explanations, then stop when another observation has low expected value. | A skill executes a bounded set of diagnostic probes that distinguish two candidate fixes or two fault locations. The agent must state what each outcome would imply before executing. Compare with equal-budget generic test generation and ordinary regression-only validation. | The probe splits candidates but has no justified correctness oracle; selected success does not rise; or its setup/runtime exceeds the value of generating another patch. |
| **Advanced ML pp. 17–18:** correlation limits bagging; random feature subsets diversify forests | Repeated model samples can share the same mistaken localization or assumption. Sampling more does not guarantee useful independent evidence. | Hold the base constant. Compare temperature-only sampling with evidence-conditioned alternatives: caller-side versus callee-side cause, boundary condition versus state interaction, and dependency-contract versus local-code explanation. Use one extra hypothesis at a time under budget. | Lexically diverse traces make the same semantic edit, or oracle candidate coverage rises while the selector cannot recover the correct one. |
| **DL2 pp. 3–4:** orthogonal diagnostic recipe | Separate failure causes before changing the system. | Freeze candidates to compare selectors; freeze selectors to compare localization; freeze model/config to compare context retrieval. Label environment failure, tool-format failure, localization failure, missing correct candidate, and selection failure separately. | Apparent gains disappear after equalizing candidates, time, or environment success; failure labels cannot be reproduced by another reviewer. |
| **DL2 pp. 2–3; Advanced ML pp. 11–12:** dev/test separation and repeated-selection bias | A public leaderboard and repeatedly inspected public issues become development feedback. | Version a locked local split before tuning. Use repository-held-out folds and an independent external/private-like executable set where licensing permits. Group near-duplicate commits and related bugs rather than splitting them across train/test. | Gains occur only on familiar repositories or inspected issues. A high training solve rate with poor held-out transfer does not justify more public-task tuning. |
| **Advanced ML p. 14:** inspect actual mistakes, then collect relevant data | Build a task curriculum from measured weaknesses, not a large arbitrary synthetic corpus. | If traces show incorrect exception scope or state handling, create validated training pairs for that failure family. Keep per-instance caps so repeatedly solved easy tasks cannot dominate a LoRA dataset. | The adapter improves synthetic reward but harms untouched real bugs, tool formatting, or already solved tasks. |
| **DL1 pp. 6–7 and 14–16:** computation graphs, local derivatives, explicit shape invariants | An executable dependency chain and invariants can make debugging more checkable. | Use the provided graph to map the changed function to immediate callers/callees. Ask for the smallest observable input/output contract at each boundary, then test the boundary that separates competing causes. This is code reasoning, not differentiating through the repository. | The static graph misses dynamic dispatch or includes irrelevant edges, increasing context without improving localization or tests. |
| **UL/RL pp. 2–3:** clustering; pp. 6–7: dimension reduction | Cluster failures or candidate behaviors to expose repeated patterns and avoid duplicate effort. | Offline, cluster trace features and manually audit clusters to design a small skill library. At inference, group candidates by observed test outcomes and normalized diffs with explicit uncertainty. Compare with simple exact-deduplication. | Geometric similarity groups semantically opposite patches; rare but critical distinctions disappear; preprocessing overhead has no measurable benefit. |
| **UL/RL pp. 7–11:** sparse factorization and dual-encoder matching | Retrieval matches a query to useful content using learned compatibility. | Start with the harness embeddings; compare plain top-k against a short semantic retrieval followed by one-hop graph expansion and requirement-specific reranking. Measure localized relevant code per context token. | Embedding cosine similarity misses a distant causal dependency; reranking only adds latency; gains depend on memorized public identifiers. |
| **UL/RL pp. 11–16:** delayed rewards, action choice, replay, terminal targets | Earlier diagnostic actions can affect eventual repair success; process data can train a policy. | Initially learn a small instruction decision rule from traces: reproduce, inspect a neighbor, edit, validate, or submit. Later, if justified, train a permitted adapter on validated task trajectories. Include observed history and remaining budget in the policy input. | The policy learns proxy rewards such as “more tests pass” while missing the actual issue; a short fixed workflow performs equally well; observed context is insufficient for a reliable state estimate. |
| **UL/RL pp. 3–6:** anomaly detection | Atypical trace behavior can flag stuck loops, repeated failed edits, or broken environments. | Use simple deterministic counters first: repeated command/output, identical diff, no new evidence, setup error signature. Trigger a bounded recovery instruction. Compare with no recovery and random restart. | Unusual but successful investigations get interrupted more often than failures are rescued. Low likelihood alone must not imply an incorrect patch. |
| **DL1 pp. 2–7; DL2 pp. 16–17:** probabilistic classification and loss | A selector can be trained, but its numerical confidence must be evaluated separately from rank accuracy. | Calibrate an offline candidate-risk model on held-out tasks. If a learned role adapter emits confidence, check reliability by bins and proper scoring rules; compare to simple evidence counts. | Confidence shifts with persuasive wording or unrelated trace length while the patch is fixed. Do not use token probability or self-assessed confidence as proof. |
| **DL2 pp. 4–6, 14–15:** regularization and coarse-to-fine search | Tune only a small number of consequential parameters and avoid fitting noise. | For a justified LoRA arm, control training steps, rank, learning rate, data mixture and adapter routing. Compare short budgeted sweeps, then lock the choice. For prompts, vary one policy decision at a time. | The selected configuration wins only one seed; bigger adapter/larger base loses throughput enough to reduce task resolution; repeated tuning consumes the entire useful evaluation set. |

The strongest immediate bridges are **information gain, correlated errors, orthogonal diagnostics, and distribution-aware validation**. PCA, Gaussian anomaly detection, DQN, and new neural architectures are not automatic additions to the submission.

## The information-gain bridge, without pretending it is a correctness proof

Advanced ML p. 16 explicitly defines a split's gain as parent entropy minus the weighted child entropies. For candidate patches, an analogous offline objective could be:

\[
\mathrm{IG}(t)=H(C\mid E)-\mathbb{E}_{o\sim p(o\mid t,E)}
                 [H(C\mid E,t,o)],
\]

where \(C\) is the uncertain correct candidate, \(E\) the available evidence, \(t\) a prospective test, and \(o\) its outcome. The probability model here is a **research assumption**, not something the notes or the language model give us for free.

If all candidates are equally plausible and a deterministic test partitions them, a balanced partition contains more distinguishing information than a test that every candidate passes. But it need not identify the correct group. A nonsensical test can have excellent separation. A sensible first implementation therefore uses two gates:

1. **Distinguishability:** will this observation change our decision between concrete hypotheses?
2. **Validity:** is the input legitimate, the expected output justified by the issue/API/invariant, and the execution stable?

A cost-aware acquisition score could estimate expected reduction in selection error divided by total execution/inference cost. Start with a simple measured heuristic; do not begin by training a large value model. Keep an “ambiguous outcome” category rather than forcing every observation into correct/incorrect.

Example: two HTTP-related fixes differ only in whether they close a resource on an exceptional path. Instead of generating many ordinary success-path tests, inspect the caller's ownership contract and use one controlled exceptional-path probe. Test cleanup behavior and preservation of the original exception separately. The choice of expected behavior must come from repository evidence; this example is a proposed experiment, not a result on a provided task.

## Corrections that affect implementation decisions

The notes' repeated words such as “universally,” “perfectly,” and “guarantees” often overstate a useful heuristic. The following corrections matter to this project.

| Location and issue | Correction | Why it matters here |
|---|---|---|
| **DL1 p. 13:** the balanced parity construction is described as requiring a logarithmic number of total nodes. Visually verified. | A binary reduction over \(n\) inputs has \(n-1\) combine operations, hence \(O(n)\) size and \(O(\log n)\) depth. Expressivity lower bounds also depend on the permitted gates/activations. | “Deeper reasoning” or more agents does not imply logarithmically cheap computation. Count actual model calls, tokens and sandbox work. |
| **DL1 pp. 3–4; DL2 p. 17:** sigmoid/softmax outputs are treated as reliable probabilities/confidence. | Outputs lie in a probability simplex; this does not ensure calibration. Empirical correctness frequencies must be checked on held-out data. [Guo et al., 2017](https://arxiv.org/abs/1706.04599) explicitly studies poor calibration in modern networks. | A critic's 0.9 score is not a 90% correctness guarantee. Fluent rationale is not independent evidence. |
| **DL1 p. 12:** logistic loss is called strictly convex without conditions. | Linear logistic cross-entropy is convex. Strict convexity/uniqueness require additional conditions; separable unregularized data can lack a finite minimizing parameter vector. Deep-network cross-entropy is generally nonconvex in all weights. | Do not infer global training guarantees from the simple logistic example. |
| **DL2 p. 4:** L2 regularization is equated with weight decay, next to Adam-focused optimization advice. | Equivalence holds for appropriately scaled ordinary SGD, not generally for adaptive optimizers. Decoupled weight decay is a distinct update. [Loshchilov and Hutter](https://arxiv.org/abs/1711.05101). | Record optimizer type and decay semantics in every adapter experiment; equal nominal “lambda” does not guarantee an equal regularizer. |
| **DL2 pp. 7–8:** standardization makes a perfectly spherical loss landscape, initialization prevents gradient problems, and a passed numerical gradient check establishes mathematical perfection. | Standardization rescales marginal variances; correlated features can remain ill-conditioned. Initialization helps but provides no universal stability guarantee. Finite-difference checks are local and tolerance-dependent, and can miss shared bugs or nondifferentiable points. | Sanity checks are necessary evidence, not a replacement for task-level and implementation validation. |
| **DL2 p. 10:** powers-of-two batches are universally required for hardware efficiency. | Convenient aligned sizes can help particular kernels, but the best batch size depends on shapes, memory, sequence lengths and hardware. Powers of two are not a universal requirement. | Measure effective tokens/sec and peak memory for the actual quantized base and adapter workload. |
| **DL2 pp. 12–14:** Adam is an optimal universal standard; defaults are universal; decayed learning rates guarantee the exact optimum; bad local minima are effectively impossible. | These are heuristic or empirical claims, not general theorems. Optimizer behavior depends on the loss, parameterization, schedule and data. A nonconvex fine-tuning run can fail or overfit. | Training loss alone cannot select the best repair agent. Keep the pretrained/no-adapter control and multiple seeds. |
| **DL2 p. 16:** batch normalization makes layers independent/immune to upstream changes. Visually verified. | Batch normalization does not make layers independent. The simple internal-covariate-shift explanation is contested; [Santurkar et al.](https://arxiv.org/abs/1805.11604) investigate optimization smoothness instead. A single image also contains many spatial values; “variance of a single image is impossible” is not generally correct. | Do not transplant dense-network BatchNorm recipes into a fixed pretrained transformer. Use the architecture supplied by the allowed base. |
| **DL2 p. 17:** TensorFlow necessarily uses placeholders, `Session`, and `feed_dict`. | This is a TensorFlow 1-style account. Current TensorFlow supports interactive execution and graph capture with `tf.function`; the [official basics guide](https://www.tensorflow.org/guide/basics) shows this explicitly. | Avoid using old examples as the training-stack specification. Pin the actual supported libraries. |
| **Advanced ML pp. 8–9:** fused logit losses “completely eliminate” overflow and give perfect precision; sparse labels are explained as just exclusive classes. | Stable log-sum-exp reduces numerical risk; floating-point arithmetic is still finite and invalid inputs can still produce errors. “Sparse categorical” specifically refers to integer-index labels rather than one-hot labels; both can encode exclusive classes. | Verify finite losses, correct label masking, and input/output format in LoRA training. |
| **Advanced ML p. 12:** human error is treated as the theoretical ceiling; joint bias and variance are called rare. | Human error is a useful reference, not necessarily Bayes error. Optimization failure, limited information, distribution shift, measurement noise and model misspecification can coexist. | A failed task may be underspecified or have an environment problem. Do not label every failure “model too small.” |
| **Advanced ML pp. 13–14:** collecting data for high bias is futile and a bigger model is always the answer. | More of the same data may not fix model misspecification, but better coverage, improved labels, relevant supervision, optimization and representations can change the result. Larger models also cost more. | Role-focused training data or better diagnostic tools may beat moving to 31B under the central budget; only measured throughput/success decides. |
| **Advanced ML p. 18:** XGBoost is described as increasing weights of misclassified examples and splitting by information gain. Visually verified. | That resembles a simplified AdaBoost narrative. XGBoost fits additive trees using a regularized loss objective with first/second derivatives; its split score is based on those statistics. [Official XGBoost derivation](https://xgboost.readthedocs.io/en/stable/tutorials/model.html). | A cheap offline risk/budget model is possible, but must use the right objective and repository-held-out evaluation. “XGBoost wins Kaggle” is not evidence of relevance to an agent task. |
| **UL/RL pp. 5–6:** anomaly detection learns the exact normal distribution, novel anomalies are reliably detected, and supervised classification requires balance. | Fitted densities are approximations; independent Gaussians can be badly misspecified. A density is not a point probability. Supervised methods can handle imbalance; anomaly detection is not restricted to it. | Strange traces are diagnostic candidates, not automatic failures. Avoid Gaussian confidence on non-Gaussian token/runtime features without validation. |
| **UL/RL p. 7:** PCA requires standardized features as a non-negotiable rule. | Centering and covariance/correlation conventions must be chosen deliberately. Unit scaling depends on what variation should count; it is not universally correct. PCA preserves variance, not necessarily label-relevant distinctions. | Do not compress away the rare behavior that distinguishes a correct patch. Benchmark raw features against any compression. |
| **UL/RL pp. 11–14:** RL has no predefined dataset; all RL uses Q-functions; discounting alone guarantees convergence; DQN permanently solves continuous states; replay perfectly decorrelates; target networks only use soft updates. | Offline RL exists; policy-gradient approaches need not use a Q-network. Discounted-return bounds require bounded rewards or suitable integrability. DQN is function approximation without a universal solution guarantee. Replay reduces correlation, and both periodic hard updates and soft updates exist. | A coding agent sees partial observations, textual history and a changing budget. Naive DQN on a short state vector is not a justified solution. Rewards/tests can be noisy; replay must retain provenance and avoid train/eval leakage. |
| **UL/RL pp. 10–11:** mean normalization solves cold start and same-size embedding vectors automatically share a meaningful space. | Mean prediction is a fallback, not personalized knowledge. Equal vector dimension makes a dot product possible; the training objective must align its semantics. | A novel private repository is a real transfer challenge. Do not assume matching dimension or code vocabulary ensures useful retrieval. |

Some corrections above are direct mathematical reasoning (for example the parity tree count), while software/version and disputed empirical claims were checked against the five primary/official sources linked in the table. For the three paper links, only the abstract/metadata needed to confirm those bounded corrections was fetched; no new reproduction or full-paper review is claimed.

## What the three supplied research papers add

These papers are about visual reasoning. Their **experimental design principles** can inform a coding-agent study; their reported gains do not establish transfer to Gemma, code, or this competition.

| Local source and inspected pages | Specific observation | Defensible transfer hypothesis |
|---|---|---|
| [2026.eacl-long.266.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/2026.eacl-long.266.pdf>), “What's Missing in Vision-Language Models? Probing Their Struggles with Causal Order Reasoning.” Inspected physical pp. 1–2 and 4–8 (printed 5689–5690, 5692–5696). | Caption pairs preserve entities/events and reverse causal direction. Object/activity recognition is tested separately. Fine-tuning uses ten conjunctions while evaluation uses twelve and a different dataset. Table 3 reports NegCLIP→CausalCLIP averages of 50.89→61.46 on VQA-Causal and 51.30→57.37 on VCR-Causal. Table 4 also shows some retrieval degradation relative to NegCLIP; “maintaining performance” is not literally no loss. | Build bug-reasoning pairs whose vocabulary and relevant function names are identical but whose dependency direction or precondition differs. Test code recognition separately from causal diagnosis. Hold out repositories and transformation families, not just examples. Lexical invariance prevents a shallow keyword detector from passing. |
| [2202.12626v2.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/2202.12626v2.pdf>), “Joint Answering and Explanation for Visual Commonsense Reasoning.” Inspected pp. 1–2 and 4–7. | ARC adds a training-time QR→A teacher branch and two distillation links: softened answer logits and rationale-related features. The teacher receives the correct rationale and is removed at inference. The paper tests paraphrased inputs and reports failure from superficial word overlap; improvements are smaller on its strongest transformer baselines. | Couple a repair decision with executable evidence during training. A teacher may see validated training-only evidence, but production inference must function without gold fixes or hidden tests. Test whether paraphrasing the issue or swapping a confident but false explanation changes the selected patch. Agreement between two text outputs alone is not causal faithfulness. |
| [3474085.3475328.pdf](</C:/Users/Shubhi Dixit/Downloads/kaggle_gemma/3474085.3475328.pdf>), “Multi-Level Counterfactual Contrast for Visual Commonsense Reasoning.” Inspected pp. 1–2 and 4–7. | InstanceCL uses gradient-derived object importance; ImageCL masks inessential objects and contrasts other scenes; SemanticCL contrasts correct/incorrect responses. An auxiliary loss distinguishes factual/counterfactual predictions. The encoders share training signals; inference uses the baseline network. Its VCR setting and 2021 baselines are specific. | Construct three **validated code-data** intervention levels: local branch/input change, caller/callee context change, and issue-requirement change. Train permitted role adapters with hard negatives only after execution confirms the expected distinction. Gradient importance is not proof of causation; arbitrary code masking can break syntax or create an unrelated bug. |

Two cautions are particularly relevant. First, scarcity of explicit causal phrases in captions is suggestive evidence about training data, not a randomized causal proof of why a model fails. Second, dataset authors' “counterfactual” transformations are not automatically interventions in a fully specified causal model. For code we have an advantage: many hypothesized effects can be executed. That advantage must be used to validate transformations rather than simply relabeling text.

## A research program grounded in the notes

### Stage 1: distinguish recognition, diagnosis, repair, and verification

Use the official model/config baseline on a fixed small development slice. For each task, keep:

- the natural-language claim and visible acceptance criteria;
- retrieved symbols and dependency paths;
- competing cause hypotheses;
- each test's expected distinguishing behavior and its source;
- the patch and exact observed test results;
- budget spent on setup, retrieval, model calls, editing and tests;
- an offline failure label and whether any candidate was correct.

The four-stage decomposition comes from the local papers' controlled reasoning tests and DL2's orthogonalization recipe. It is a measurement design. It does not require four runtime agents.

### Stage 2: build a validated intervention curriculum

Start from external training tasks or a clearly segregated training portion where use is permitted. Generate *small, interpretable* interventions:

1. **Local semantics:** change a boundary condition, exception class, resource-ownership condition, or state-reset order. Keep names and surrounding code nearly identical.
2. **Dependency context:** preserve the local function but alter the caller's documented precondition or the behavior of a test double. Require a changed diagnosis only if the executable outcome supports it.
3. **Requirement semantics:** alter an explicit requirement while preserving superficial terminology. Construct and validate acceptance tests for the new task; a paraphrase without semantic change must retain the same label.

Use both change-sensitive and invariance pairs. An agent should change its decision when causal semantics changes and retain its decision under harmless renaming, formatting, or paraphrasing. Do not assume code transformations preserve semantics: dynamic imports, reflection, serialization names, and public APIs can make renaming meaningful.

For every pair, save baseline behavior, intended intervention, expected relation, actual execution, and validation status. Reject examples with ambiguous contracts or flaky environments. Keep hard negatives that are plausible but demonstrably wrong; do not count malformed scripts as meaningful reasoning negatives.

### Stage 3: test the smallest useful policy before training

Compare:

| Arm | Change from baseline | Reason for inclusion |
|---|---|---|
| Baseline | Exact official starter/config. | Anchors compatibility and cost. |
| Diagnostic prompt | Require one competing hypothesis and an outcome prediction before a costly test. | Checks whether the missing behavior can be elicited without training. |
| Bounded skill | Deterministic snapshot/probe/result collection through permitted tools and sandboxed scripts. | Reduces execution/format noise without giving a second reasoning model access to hidden information. |
| Role adapter | Optional diagnostic/verification adapter, same allowed base, trained on validated pairs. | Tests whether targeted supervision beats prompt-only behavior. |
| Equal-compute sampling | Spend the additional cost on ordinary candidate generation. | Controls for the possibility that “better reasoning” merely spends more compute. |

First freeze the candidate pool for a selection experiment. Then permit generation changes for the full agent. Compare selected task success, oracle candidate coverage, invalid-test rate, ambiguous-test rate, and total runtime. A confidence improvement or prettier rationale without better task success is not sufficient.

### Stage 4: test transfer rather than polishing public examples

Use the public repositories as grouped development domains, with related tasks grouped together. Reserve an untouched repository/date-disjoint evaluation resource where feasible. Do not train on that resource after seeing results without reclassifying it as development data.

Use paired task comparisons and report uncertainty; 129 development tasks cannot support unlimited fine-grained subgroup claims. Repeated seeds measure stochastic variation but do not create new independent tasks. Report micro-averaged resolution and per-repository results so one familiar repository cannot conceal transfer failures.

The main hypothesis is narrow and falsifiable:

> Validated interventions that preserve surface vocabulary while changing the causal or contractual requirement will improve a fixed Gemma agent's ability to select the right diagnostic action or patch on unseen repositories, beyond an equal-cost generic trajectory or test-generation baseline.

If that fails, keep the failure result. We may find that localization or environment setup, rather than causal discrimination, dominates. The notes support disciplined measurement and relevant hypotheses; they do not justify deciding the winning architecture in advance.

## Provenance limits

- Complete read: 79 pages across the four prioritized notes.
- Visual verification: six pages, chosen for math extraction and consequential claims; not a visual audit of every page.
- Additional supplied papers: only the explicitly listed pages, not an exhaustive literature review of visual reasoning.
- Official competition text: three local recovered page copies read for implementation fit; this file is not the complete rules digest.
- Additional TinyFish checks: five requested source URLs, with the TensorFlow URL redirecting to its official basics guide. Counting both requested and final URLs gives six distinct URLs for this notes correction pass. No discovery searches were needed.
- No source PDFs modified; no training, agent evaluation, leaderboard submission, commit, or push performed in this pass.
