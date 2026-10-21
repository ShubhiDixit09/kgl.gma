# Tracking what survives a discarded edit

`agent_tools/support_ledger.py` checks recorded observations against their declared
source files and probe artifacts, then follows support links to claims. The output
is a list of claims that need review. Assessment is read-only: the helper does not
rerun commands or change the agent's workspace or context.

The record keeps track of three things:

1. Which bytes were restored?
2. Which observations still refer to the current declared inputs?
3. Which recorded conclusions have lost every declared support alternative?

Each claim declares `support_sets`. All references in one set are required;
separate sets are alternatives. For example, `[["a", "b"], ["c"]]` means that
both `a` and `b`, or `c` alone, can support the claim. Losing `a` should leave the
`c` branch intact.

References must name observations or earlier claims. Cycles and empty support
sets are rejected; a claim with no sets is unsupported. Unreadable inputs produce
an unknown status. A known stale reference breaks its branch even if another
reference in that branch is unknown.

`matches_declared_inputs` means the recorded files still match. It says nothing
about whether the claim follows from the observation, the test expectation is
right, or the file list covers every dependency. A matching timeout is still a
timeout. Every semantic verdict remains `unresolved`.

Explicit revocations persist after byte restoration. Ordinary staleness can
disappear if the declared inputs match again.

Inputs come from `agent_tools.evidence.observe`, with claims and support links
declared by the caller. Missing links and declaration cost are open problems for
the next study. The helper has not yet been packaged or validated as a competition
skill.

## Reproduce the constructed case

```text
python -m unittest tests.test_support_ledger -v
python -m scripts.recovery_ledger_lab
python -m agent_tools.support_ledger --root /workspace --ledger /tmp/ledger.json
```

The lab compiles a tiny valid Python module, injects a syntax error, records the
failure, and restores the exact original bytes. After restoration, the old error
observation is stale and its dependent next-action claim requires review. The
separate contract fixture survives. This checks bookkeeping on a constructed
case; it is not a Gemma experiment, a causal effect estimate or a repair score.

## Next experiment

The [recovery review](../research/recovery-research-2026-10-22.md) covers the closest
prior art: state-bound validation, error lifecycles and dependency-guided memory
rollback. These mechanisms are established; the question here is whether a small
support record can help Gemma recover within the competition budget.

Keep the running frozen six-task comparison unchanged. Next, instrument a fresh
training slice in shadow mode: do not deliver the assessment to the actor. Measure
coverage, unknown dependencies, declaration cost, false blame and natural trigger
frequency. Only then implement and compare workspace restoration and explicit
claim retraction in the [factorial design](../experiments/recovery-factorial-v1.json).
The ledger does not implement those four interventions. Final task resolution
under equal budgets will decide whether the added machinery is worth keeping.
