# Gemma and direct competition prior art

Verified 20 October 2026. `sources-gemma.json` records the research pass; its original model scope was supplemented by the newer official competition harness. Author-reported measurements below have not been independently reproduced.

## Model choice is an experiment

The official harness permits 31B, 12B, E4B and E2B **QAT W4A16 compressed-tensors** variants, with one shared base per submission and optional role-specific LoRA. These exact competition constraints override stale competitor statements about a 31B-only track.

The [Google checkpoint card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct) and [technical report](https://arxiv.org/html/2607.02770v1) describe the model family. Generic advertised context sizes are not the deployment budget: the actual scorer fixes vLLM's combined prompt/reasoning/output context at **32,768 tokens**, tensor parallelism at four GPUs, and auto-compaction near 14,336 tokens.

The exact tokenizer, chat template, tool parser, reasoning retention, quantization format, adapter mapping and serving configuration are part of the experiment. A result with another serving stack does not establish that the official scorer will reproduce it.

Profile each eligible base separately on the same smoke tasks:

| Measurement | Why it matters |
|---|---|
| Startup and sandbox setup time | Counts against the whole-run cap |
| Time to first token, prefill/decode throughput | Many short tool turns may dominate over one long completion |
| Invalid/truncated tool calls | Correct ideas cannot repair code when editing payloads fail |
| Repeated exploration and compaction events | More context can increase cost without useful progress |
| Resolve rate at fixed elapsed time | Primary model-selection tradeoff |
| Peak memory with and without adapters | LoRA serving buffers and KV cache compete with weights |

The smaller base may enable more useful iterations, but this is unmeasured. A smaller model may also localize less accurately or generate worse tests. Do not choose it solely on nominal parameter count.

## Fine-tuning cautions

[Google's QLoRA tutorial](https://ai.google.dev/gemma/docs/core/huggingface_text_finetune_qlora) is now marked deprecated in favor of gemma.ai. It demonstrates an NF4-style training setup, not an assurance that adapters trained against any quantized/base checkpoint are interchangeable with this competition's QAT target.

Before full training:

1. Pin a permitted target checkpoint and official serving version.
2. Train a tiny adapter on a few training-only examples.
3. Check that the official inference stack loads it and produces valid tool calls.
4. Compare its outputs against the training-time inference path.
5. Only then spend budget on a larger SFT or RL run.

Track both ordinary successful trajectories and common failure modes. Teacher-generated traces, on-policy traces and synthetic mutants have different biases. A larger collection of easy successful traces is not automatically better training data.

## Existing competition work we must beat

The [Gemma 4 Graph-Retrieval Benchmark](https://huggingface.co/datasets/HIMANSHUKUMARJHA/gemma4-graph-retrieval-benchmark) already studies the provided embeddings, lexical/BM25 retrieval and graph expansion on the 129 public tasks. Its [17 October update](https://huggingface.co/datasets/HIMANSHUKUMARJHA/gemma4-graph-retrieval-benchmark/commit/71c8ef2882200f6d93f7e15b21823c8e69db7fb2) also recommends verification-first behavior.

Consequences:

- BM25 plus graph neighbors is a baseline, not a fresh contribution.
- “Reproduce before editing” is already direct competition prior art.
- Its retrieval metrics are not end-to-end patch resolution.
- Its model/runtime statements must be checked against the current official guide.

The research pass statically inspected the author's [benchmark implementation](https://huggingface.co/datasets/HIMANSHUKUMARJHA/gemma4-graph-retrieval-benchmark/blob/main/benchmark/bench.py) and [audit implementation](https://huggingface.co/datasets/HIMANSHUKUMARJHA/gemma4-graph-retrieval-benchmark/blob/main/benchmark/audit.py). It flagged potential measurement issues to reproduce, not established impact:

- “Recall@k” may be implemented as whether any target appears, rather than fractional multi-target recall.
- Reducing qualified symbols to leaf names can collide across classes/modules.
- Treating full new-side diff hunk ranges as changed lines includes unchanged context; mapping those directly onto base-snapshot AST coordinates can assign the wrong function after insertions/deletions.
- Lowercasing before splitting camelCase identifiers can remove the boundary signal.

Do not quote the reported retrieval percentages as independently validated measurements. A useful CPU-only first experiment is to reproduce labels and distinguish **any-hit success@k**, **fractional recall@k**, and **precision@k**, with fully qualified identities and correct old/new coordinate handling.

We also discovered a manuscript titled “Budget-Disciplined Prompting for Small Local Software Engineering Agents.” Its ResearchGate copy was inaccessible. Its score and methodological claims remain **unverified**; it belongs in the discovery ledger, not the established evidence table.

## Immediate implementation constraints

The official `HARNESS_README.md` is downloaded locally under `data/official/` and excluded from Git with the competition bundle. It establishes:

- Total unpacked submission size below 3 GiB, including adapters.
- Exactly one recognized root configuration.
- Restricted packaged extensions; use Python for packaged helper scripts.
- No internet in task containers; 4 GiB RAM and two vCPUs per container.
- Protected test/config changes are stripped before grading.
- `submit_patch()` terminates the task; use it only after validation.
- `search_similar_code` resolves a **symbol-name** query against supplied embeddings, not an arbitrary natural-language text encoder.
- Official sample budgets are only one agent minute and ten tool calls. They are not evidence of an optimal competition policy.

These details make empirical harness profiling a prerequisite for expensive training.
