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

There is a concrete interface asymmetry: our screened policy exposed only
`run_command`, `get_status` and `submit_patch`. The official harness also
supports `read_file` and a guarded `edit_file` with unique-match checking and
immediate diff feedback ([harness reference](../data/official/HARNESS_README.md)).
The agent instead used shell `sed` and heredocs in several failed patches.
[SWE-agent](https://arxiv.org/html/2405.15793v3) studied a purpose-built edit
interface with linter feedback and rejection of invalid edits. Its reported
results were on different models and tasks, so the mechanism motivates a Gemma
test, not a transferable score. [Agentless](https://arxiv.org/html/2407.01489v2)
shows a staged localization/repair/validation alternative to open-ended tool
choice. [RepairAgent](https://software-lab.org/publications/icse2025_RepairAgent.pdf)
uses a finite-state controller around repair tools; that architecture is also
prior art, not our invention. None proves that the competition's declarative
agent will honor a similar phase boundary.

## Next controlled work

First, improve the runner's observability without changing the policy: retain
the verifier outcome and stderr when the official result exposes them, and
distinguish patch application, Python collection, test assertion and budget
failures. The current `test_exit_code` alone cannot do that. Keep the exact
patch and trace as the primary evidence.

Then run a **diagnostic**, explicitly adaptive pilot on already inspected
training tasks such as `requests_7433` and `rich_3894`. Keep the 12B model,
generation settings and five-minute/40-call budget fixed. In one arm expose
`read_file` and `edit_file` without changing the measured instruction; in the
second, keep those tools but direct source edits through `edit_file` and require
an immediate syntax/diff check. This separates tool availability from the
instruction that uses it. The historical three-tool run is context, not a
randomized concurrent control. `requests_7433` includes a near-literal fix in
its issue, a benchmark-description weakness that Agentless also warns about;
success there would test action-taking, not deep diagnosis. Retain empty
patches, timeouts and invalid edits. Vary model size or thinking budget only in
later, separate arms.

If that pilot makes valid edits, freeze a **new** public-training task set before
reading its statements and compare policies on complete pairs. Do not retune on
this six-task screen and then call it unseen. Only after a working patch path is
demonstrated should the workspace-restoration versus belief-retraction factorial
be run. That [factorial protocol](../experiments/recovery-factorial-v1.json) is
still design-only; its novelty and performance are unproven.

## Adaptive edit-interface pilot observed on 23 October

The planned two-task Kaggle Version 3 completed. With `read_file` and `edit_file`
exposed but the measured hygiene instruction unchanged, `tools_only` made source
patches on both `requests_7433` and `rich_3894`; the latter resolved. The
additional edit/check instruction arm (`guided_edits`) exhausted 40 calls and
five minutes on both tasks, leaving no patch. The rendered summary is 1/2
versus 0/2 on previously inspected public training issues. See the [run
record](../results/tool-interface-pilot-v1-kaggle-run-2026-10-22.json).

The rendered traces show repeated reads and shell commands. In the successful
`rich_3894` run, the agent reached a product-source patch and the official
result was resolved; this is evidence that the guarded interface permits a
working path on at least one familiar issue. The guided arm's two empty patches
are a stronger reason to avoid adding more prescriptive prompt text without
trace-level evidence. The arms ran in fixed order with only two tasks, so do
not attribute the difference solely to the instruction. A [CPU audit of Kaggle's private dataset copy](../results/tool-interface-pilot-v1-partial-audit-2026-10-23.json)
verified the SHA-256 and length of all 38 transferred payloads, both agent
configs, the four task journals and patch hashes. The original ZIP has 41
payloads; Kaggle omitted three Python bytecode cache files while expanding it.
The raw ZIP SHA-256 remains unverified. The [saved audit notebook](https://www.kaggle.com/code/shubhidixit06/gemma-edit-interface-version-3-archive-audit?scriptVersionId=361506073)
ran successfully. Preserve the unsuccessful runs and this transfer limit.

The tools-only Requests trace called `edit_file` once and then tried
`pytest tests/`, which timed out. It also ran `pytest tests/test_requests.py`,
which reported numerous fixture setup errors. The official evaluator still
returned exit code 1; its complete verifier stderr was not retained, so those
local test errors do not prove the exact grading failure. The successful Rich
trace called `edit_file` once and invoked a temporary ad hoc pytest file,
then removed it from the submitted patch. Neither guided run called
`edit_file`, `submit_patch`, or pytest. Trace tool-call totals
(28, 25, 42, 41) exceed the evaluator's reported counts
(27, 23, 40, 40); report them separately.

Next, freeze new public training tasks before reading their statements for a
complete paired comparison of the measured hygiene policy and guarded-tool
policy. Keep model, generation settings, limits, setup and task order recorded;
report timeouts and empty patches. Avoid the longer guided instruction on this
screen: its two runs failed to reach any edit. After a working patch path is
demonstrated on a fresh set, revisit the restoration/retraction factorial.
The full original ZIP can be audited later with
`scripts/audit_tool_interface_backup.py` if its raw bytes become available.
