# Tracking what survives a discarded edit

`agent_tools/support_ledger.py` is an executable instrument for the next recovery
study. It checks whether a recorded observation still matches its declared source
files and probe artifacts, then follows explicit support links to claims. It does
not edit files, execute recorded commands, infer claim truth, restore a workspace,
erase the model's context, or choose a repair.

This separates three questions that a simple rollback conflates:

1. Which bytes were restored?
2. Which observations still refer to the current declared inputs?
3. Which recorded conclusions have lost every declared support alternative?

Each claim declares `support_sets`. References within one set are all required;
separate sets are alternatives. Losing one branch must not discard a genuinely
independent branch. Claims may reference observations or earlier claims only;
cycles and empty support sets cannot manufacture evidence. A claim with no sets
is explicitly unsupported. Missing or unreadable scope is unknown. One known
stale conjunct invalidates that whole branch even if another conjunct is unknown.

`matches_declared_inputs` deliberately does not mean correct. We do not verify
that a support edge logically entails the claim, that an expected result is
justified, or that the explicit file list covers dependencies/environment/history.
A matching timeout remains a timeout, not a passed test. Every semantic verdict
is `unresolved`. Explicit revocations remain effective after byte restoration;
ordinary staleness can disappear if the declared inputs match again.

The instrument needs recorded observations from `agent_tools.evidence.observe`
and caller-declared claims. It cannot recover a reliable causal graph from an
arbitrary transcript. This manual declaration cost and missing-edge rate must be
measured before deployment. The checked-in helper has not been installed in a
competition agent, and skill packaging/official validation remain future work.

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

## Research connection and next decision

The [recovery review](../research/recovery-research-2026-10-22.md) documents the
closest prior art: state-bound validation, error lifecycles and dependency-guided
memory rollback. No general algorithmic novelty is claimed here. Our intended
contribution requires finding a useful, inexpensive deployment intervention in
this competition's actual Gemma/tool interface.

Keep the running frozen six-task comparison unchanged. Next, instrument a fresh
training slice in shadow mode: do not deliver the assessment to the actor. Measure
coverage, unknown dependencies, declaration cost, false blame and natural trigger
frequency. Only then implement and compare workspace restoration and explicit
claim retraction in the [factorial design](../experiments/recovery-factorial-v1.json).
The instrument does not itself implement those four interventions. Independent
end-to-end task resolution under equal budgets remains the deciding outcome.
