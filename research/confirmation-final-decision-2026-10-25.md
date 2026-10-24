# Completed 24-task policy comparison

Kaggle V23 (361877884) completed successfully in 14,029.4 seconds on four L4 GPUs. All 48 task rows are present, match the frozen order, and match the final two-arm scalar comparison. The final backup marker reports 1,097,763 bytes, 222 payload files and SHA-256 `e6d3aafeccdd00de767c13cbfa6d5d2a68059f07625a3da3fd5d7691fff0009f`. This archive identity was observed in the notebook; independent raw archive authentication remains pending.

| Metric | Verbose | Concise |
|---|---:|---:|
| Resolved, all planned tasks | 6/24 | 6/24 |
| Resolved, calibrated subset | 6/14 | 6/14 |
| Tool calls | 625 | 593 |
| Sum of recorded task seconds | 6836.69 | 6722.84 |
| Empty patches | 6 | 5 |

Concise used 5.12% fewer tool calls and about 1.67% less recorded task time in this run. Task time may include verification overhead and excludes shared model startup. These single-run cost differences do not establish repeatable efficiency gains.

Four repairs overlap. Concise alone repaired requests_7427 and rich_4077; verbose alone repaired fastapi_14372 and fastapi_9753. The net paired resolution difference is zero. The descriptive exact paired sign-test p-value is 1.0. A tie is not proof of equivalence or generalization. Fixed verbose-first order, one seed, familiar repositories and public training data limit interpretation. Ten failing reference controls remain in the primary denominator; none was silently replaced.

## Decision

Do not promote concise as an accuracy improvement. Retain both frozen policies and candidate archives. More prompt expansion has not demonstrated repair gains: the earlier recovery prompt also tied its matched concise control at 3/6 while consuming more calls and time. The current strongest next intervention is faithful local environment setup, followed by calibrated controls and a new matched experiment, rather than selecting a prompt on a handful of task swaps.

Base snapshot requirements and missing dependency wheels are now documented. Three supplemental wheel groups were staged privately for CPython 3.12, with successful resolution and hashes. They are not complete environment lock files. They have not been installed, license-reviewed for redistribution or shown to improve calibration. In particular, a resolver selected newer pytest/Rich packages for the FastAPI supplement; do not install these wholesale into the evaluator host. Review full snapshot constraints and isolate environments.

Next: authenticate the completed run archive, create separate per-snapshot Python 3.12 environments, rerun every reference and empty control, then freeze a new task panel for agent comparisons. Keep V3 results immutable. This development result is not a leaderboard score, and no new submission was made.
