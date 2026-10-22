# Six-task screen: the bottleneck is reaching a valid repair

The pinned Kaggle run finished on 22 October 2026. The two policies each saw the
same six public training tasks under a five-minute, 40-tool-call limit with Gemma
4 12B. Neither resolved a task. The additional qualified-evidence instruction
therefore has **no measured gain on this screen**. Six tasks and a fixed arm order
do not establish that it is generally useless or harmful. This is an operational
screen, not a held-out score or competition submission.

| Task | Baseline patch | Evidence patch | Result in both arms |
|---|---|---|---|
| `fastapi_13713` | 2,118 chars; two source files | 2,324 chars; two source files | unresolved |
| `fastapi_15785` | empty | empty | unresolved |
| `rich_3894` | 719 chars; one source file | empty | unresolved |
| `rich_3130` | 587 chars; only `repro.md` and `repro.py` | empty | unresolved |
| `requests_7433` | empty | empty | unresolved |
| `httpx_3672` | 2,491 chars; two source files | 883 chars; two source files | unresolved |

The [verified result record](../results/frozen-screening-v2-verified-2026-10-22.json)
retains all twelve rows, exit codes, duration, patch paths and trace counts. The
downloaded ZIP's SHA256 is
`223fd24b0f9827ab0350f0b2ffd82eec1d3cd01403640ad189df0c1925b9f75a`.
Its `SNAPSHOT.json` hashes match all 89 archived payload files; the two agent
configs match the pinned policy hashes and both journals have all six tasks in
the frozen order. The original ZIP is retained locally under ignored
`results/raw/`, and Kaggle [Version 2](https://www.kaggle.com/code/shubhidixit06/gemma-research-pinned-official-smoke?scriptVersionId=360894035)
contains the cloud copy. The executed notebook is also saved in this repo.

## What the traces show

The agent never called `get_status` in any of the twelve traces, although the
policy specifically required it. Eight runs reached the reported 40-call cap.
Only two runs called `submit_patch` at all (three calls total); the harness
recovered other nonempty working-tree diffs automatically. No command invoking
the repository's existing `pytest`, `unittest`, `tox`, or `nox` checks appears in
the traces. Some runs attempted small ad hoc reproducers, which is different
from executing the project's relevant test suite. Trace call counts occasionally
exceed the evaluator's reported count because the trace includes extra calls or
attempts around the limit; those are separate measurements, not an accounting
error to conceal.

Three examples expose different failure mechanisms:

* `requests_7433` states the intended fallback condition almost verbatim in
  its public issue text. Baseline spent 29 calls exploring and repairing
  reproducers, then ended with **no source edit**. The evidence arm spent its
  full 40 calls and also left no patch. This is a decision-to-edit failure; a
  better localization graph alone would not fix it.
* The baseline `fastapi_13713` patch placed a parameter declaration inside a
  documentation example and `self.external_docs = ...` inside the constructor's
  parameter list. Its patch is visibly malformed. The evidence patch is more
  plausible syntactically but has no `self.external_docs` assignment, and puts
  `externalDocs` in `info` even though the issue requests the OpenAPI root.
  Those are source-level observations; the archive did not retain the
  verifier's full stderr, so this does not identify every grading failure.
* Baseline `httpx_3672` contains `n    def complete(self):` and a property
  inserted into the middle of a conditional block. Baseline `rich_3130`
  submitted only scratch reproducers. The evidence arm avoided those exact
  patches but resolved neither task.

The prompt already said to make an edit by call 16, reserve validation time,
inspect the final diff and submit. A longer or more emphatic version of those
same instructions is weak as a next experiment. The [budget/context
review](budget-and-context-extensions.md) and [agent literature
review](agent-literature.md) motivate bounded observation and verification, but
neither supplies a measured Gemma result here. The [recovery support
ledger](../docs/support-ledger.md) remains a candidate for a later, narrower
failure class; the present traces mostly fail before a correct patch exists to
recover.

## Next controlled work

First, improve the runner's observability without changing the policy: retain
the verifier outcome and stderr when the official result exposes them, and
distinguish patch application, Python collection, test assertion and budget
failures. The current `test_exit_code` alone cannot do that. Keep the exact
patch and trace as the primary evidence.

Then run a **diagnostic**, explicitly adaptive pilot on already inspected
training tasks such as `requests_7433` and `rich_3894`. Compare the existing
12B policy with one constrained repair workflow that requires an early
issue-grounded source edit, a syntax check and a final diff review. Test whether
the official declarative ADK `SequentialAgent` can make these phases reliable;
do not assume a system prompt can enforce them. Vary model size or thinking
budget in separate arms so a throughput change is not misattributed to the
workflow. Use the same task budget and retain empty patches and timeouts.

If that pilot makes valid edits, freeze a **new** public-training task set before
reading its statements and compare policies on complete pairs. Do not retune on
this six-task screen and then call it unseen. Only after a working patch path is
demonstrated should the workspace-restoration versus belief-retraction factorial
be run. That [factorial protocol](../experiments/recovery-factorial-v1.json) is
still design-only; its novelty and performance are unproven.
