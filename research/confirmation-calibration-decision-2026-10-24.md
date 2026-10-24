# Confirmation calibration and runtime decision — 24 October 2026

The 24-task panel was selected before calibration. Version 21 completed all 48 controls in 1,357.2 seconds: reference patches passed 14/24 and empty patches passed 0/24. Rich calibrated 7/8 tasks, FastAPI 4/8, and Requests 3/8. The ten reference failures remain listed in the full 24-task panel. The interpretation sidecar records the 14-task calibrated subset without changing actor prompts or task selection.

The next verbose/concise comparison remains useful for comparing the two existing policies under an identical local environment. Its primary accounting must retain all 24 tasks, with a separately reported calibrated subset. Do not call a failed model attempt on an uncalibrated task evidence of an agent defect. Do not interpret the aggregate as hidden accuracy. A successful model patch on such a task also needs examination before stronger claims.

Version 22 statically inspected the attached swegemma 0.2.11 wheel. The official install_test_dependencies function explicitly returns for SubprocessManager/SubprocessSandbox. The subprocess backend defaults to host site-packages, creates a venv, and can fall back when ensurepip fails. V3 corrects source import precedence; it does not reproduce Docker's dependency setup. This confirms a structural difference, not the specific cause of all ten reference failures. No package, test, certificate or runtime change was applied.

The notebook-output input check completed separately in 10.1 seconds. Supplying the older V14 URL to Add Notebook Output attached V20's confirmation panel. The copied panel matched SHA-256 a8fa38e03a7243080507e5bfb5b2f54548f97621abcda6527f2f116ab8327e0b, but no requested experiment ZIP was present. This is an exact panel-copy check, not a raw experiment archive audit. The direct file download control also exposes no URL usable by the browser's file-link download helper.

The L4 configuration dialog showed 26 hours remaining before the larger comparison. The draft session remains off. Run the frozen existing-policy comparison after the smaller recovery comparison finishes; keep its exact file identities, environment, task order and budgets. A repeated context or dependency prompt is not an established improvement.

Sources within this project: results/confirmation-calibration-summary-2026-10-24.json; results/official-subprocess-setup-review-2026-10-24.json; results/notebook-input-pinning-audit-2026-10-24.json; experiments/confirmation-panel-v1/calibration-binding.json. Private test/diagnostic text is not included.
