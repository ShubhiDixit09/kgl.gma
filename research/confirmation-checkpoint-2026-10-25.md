# Confirmation checkpoint and next experimental decisions

The frozen V23 comparison remains running. Scalar logs observed 38 of 48 model runs: verbose completed 24 with 6 resolutions; concise completed its first 14 with 4 resolutions. On the first 14 matched tasks, concise has two unique repairs, verbose one. Ten concise outcomes remain unknown. This does not establish a winner or a leaderboard score.

Both policy hashes passed official agent validation. The shared 31B server started in 345.865 seconds. The source pack matched its frozen hash. Runtime policy/tool/archive authentication still needs the raw archive; these observations alone do not replace that audit. Ten locally failing reference controls remain in the primary denominator, with a separate calibrated subset.

## Research checked in Chrome

Primary participant report: [Kaggle runtime calibration, command timeouts, and empty-prompt ablations](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747857), read October 25, 2026. This is participant evidence, not an organizer guarantee.

The author reports 129-task experiments in which inference-server concurrency changed runtime calibration. Their empty-prompt variants consumed fewer tokens but caused more test-patch conflicts. Individual command timeouts rarely bound, and paired comparisons did not establish a reliable accuracy gain from the tested command caps. Their settings and model trajectories differ from ours, so neither reported scores nor their timing conversion transfer directly.

## Decisions

1. Finish this frozen comparison before editing its policies, generation settings or runtime. Preserve both successes and failures, including reference-control failures.
2. Inspect failed trajectories for the first source edit, repeated exploration, command waiting and final patch capture. A patch absent at the deadline is a mechanism to investigate, not proof that shorter command timeouts are the remedy.
3. Treat scratch files in passing patches as a hygiene concern. Do not delete unknown files automatically or assume hygiene alone raises resolution.
4. Prioritize a faithful environment before widening the task pool. The official subprocess backend skips task dependency installation, while local reference controls fail on 10/24 tasks. Do not weaken tests, disable TLS checks or infer dependency fixes from reference patches.
5. Retain original frozen policies for any repeat. The known-pair delta is small, repository coverage is narrow, and a single seed cannot support a winning-policy claim. Evaluate repeatability and runtime feasibility before promotion.

## Reproducibility

`scripts/summarize_confirmation_stream.py` reconstructs arm accounting from an ordered scalar prefix, rejecting gaps, duplicates, excess rows and invalid outcome types. Arm identity is inferred from the frozen verbose-first loop; a truncated export that loses an entire arm cannot be authenticated by this helper. Use only the complete stream from task one and audit the raw archive separately.

The helper retains missing outcomes as unknown and never marks archive authentication, notebook completion or promotion as established. All 18 tests available in the current partial workspace pass with `python -m unittest discover -s tests -v`. This is not a rerun of the repository's full historical test suite.
