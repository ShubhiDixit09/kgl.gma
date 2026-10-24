# Research notes

The [24 October competitive review](competitive-review-2026-10-24.md) is the latest research checkpoint. It records direct competition comparisons, calibration concerns, model trade-offs, training data and the next acceptance gates. Its [source ledger](sources-competitive-2026-10-24.json) records reading scope; it supplements the older generated bibliography.

The [recovery notes](recovery-research-2026-10-22.md) explain the current direction:
an agent can restore a file and still carry forward conclusions from the discarded
edit. They cover the closest prior work, the unresolved questions and the proposed
controls. The [claim map](claim-evidence-map.md) links individual decisions to their
supporting papers or experiments.

The completed [six-task screening audit](frozen-screening-v2-findings.md) is the
latest measurement. Neither 12B policy resolved a task. Its traces make reaching
a valid source edit and checking it the immediate experimental priority.

| Topic | Notes |
|---|---|
| Repository agents, localization and training | [Agent literature](agent-literature.md) |
| Generated tests and candidate selection | [Verification literature](verification-literature.md) |
| Preservation conditions and causal debugging | [Causal verification](causal-verification-extensions.md) |
| Context, memory and compute allocation | [Budget and context](budget-and-context-extensions.md) |
| Gemma and competition-specific work | [Gemma review](gemma-and-competition-prior-art.md) |
| Edit-induced failures and recovery | [Recovery review](recovery-research-2026-10-22.md) |
| Starting ideas from the local ML/DL notes | [Note synthesis](local-notes-synthesis.md) |

Each review records what was read, the authors' findings, relevant limitations and
what might be worth testing here. Author-reported results are kept separate from
our measurements.

The [bibliography](bibliography.md) lists reading scopes. The
[source register](source-register.json) retains the five original search ledgers,
including discovery hits, blocked pages and partial reads. Its URL count includes
versions and HTML/PDF aliases; it is not a count of papers read.

For an audit of the experiments and their connection to the literature, see the
[reviewer guide](reviewer-guide.md).
