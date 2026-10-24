# Submission readiness — 24 October 2026

Checked the live competition Rules, Overview, Submissions, submission dialog and pinned Kaggle staff queue announcement in the signed-in account. No submission was sent during this review.

## Latest verified candidate and experiment

V19 completed successfully in 138.1 seconds on CPU. It officially validated the exact 31B verbose policy used in V14, checked deterministic archive integrity and payload roundtrip, and copied it to `/kaggle/working/submission.zip`. The root ZIP is 1,577 bytes with SHA-256 `5d20121adc4d5b7e1f62327e426c0d91f785bb19be8b10f3a7a29c5f016434e7`. An independent local reconstruction matches this hash; the copy at `dist/submission-31b.zip` was fetched back from GitHub and equals the local bytes. This is separate from auditing the raw V14/V18 experiment archives, which remains incomplete.

V14 finished: 12B resolved 1/6 and 31B 2/6, with one discordant task, three empty patches each and two uncalibrated tasks retained. The paired development report does not establish a reliable general advantage or a hidden score. V18 is running the separate concise versus bounded-recovery policies on four L4 GPUs; 31B startup succeeded. Do not replace the baseline with either experimental policy before reviewing its actual results.

The preferred prepared initial baseline is now V19's exact tested 31B archive; V16's 12B archive remains available. No official submission has been sent. Recheck the submission selector, available daily/pending slot and public-sharing/license requirements immediately before submitting. Do not assume an old selector preview selects the current candidate.

## Current account and limits

- Rules page explicitly shows accepted rules. Submissions page shows no submissions.
- Submission dialog shows one attempt available today, resetting in approximately 13 hours at the time inspected. Rules permit one submission per day and up to two final selections.
- Kaggle staff say an unfinished scoring job blocks another submission, independently of the daily limit. Historical queue estimates in the thread are not a current ETA. Scores may take a substantial queue wait plus inference time.
- A weak or failed attempt has not been shown to subtract points from earlier valid submissions. It can consume the daily attempt or pending slot; a rule violation can lead to disqualification. Do not promise risk-free submission or that infrastructure errors will be refunded.

## Candidate checks

V15 completed successfully in 137.2 seconds. The CPU packaging notebook validated both frozen model declarations with the official installed validator and model-discovery routine. It wrote a separate `submission.zip` for each model. Both passed ZIP integrity and exact config roundtrip checks. The installed versions were swegemma 0.2.11, adk-submission 0.2.13 and adk-eval-core 0.1.0.

The actual Notebook submission selector rejected V15 because the ZIPs were nested. V16 completed successfully in 130.7 seconds and copied the exact selected 12B candidate to `/kaggle/working/submission.zip`; this root path is required by the selector. The selector now shows V16 and `submission.zip` with Submit enabled. The description is filled, but Submit has not been clicked. No daily attempt was consumed by this preview. The 12B selection is an initial runtime-verified baseline, not a measured win over 31B. The ZIP SHA256 is `bb77e31b6d9ac931aed0e6f5a03ae5b0d65e4bff25b2baa7ed47ed05d72f7ad2`; a local rebuild matches it.

Each candidate archive contains exactly two regular file entries: root `agent.yaml` and root `eval_config.yaml`. There are no directory entries, symlinks, base weights, adapters, reference patches, protected tests, task records, private verification logs, local environment instrumentation, or research source packs. The prompt is inline and requests only the five built-in tools: run_command, read_file, edit_file, get_status and submit_patch. One allowed Gemma base model is declared per archive. The model comparison contains two separate agents for research; they are never combined into one submission.

ZIP integrity, exact config roundtrip, file identities and unpacked size are checked. Generation uses seed 17, temperature 0.2, 8192 output tokens and 2048 thinking tokens. Per-task limits are five minutes, 40 tool calls, 60 turns and 90-second commands. The host's 12-hour total runtime remains binding. Schema validation cannot guarantee scorer startup or successful repairs.

V14 is a separate development experiment on four L4 GPUs with internet off. It shares an explicit local source-layout environment across actor/scorer calls. That environment code does not enter a candidate ZIP. V13 reference controls pass 4/6 and empty controls 0/6; two reference-failing tasks stay flagged and remain in the six-task denominator. These are not leaderboard scores or evidence of hidden Docker parity.

## Public-sharing requirement still to resolve

The GitHub repository is public. Foundational rule 6(b) requires publicly shared competition code to also be shared on the competition's Kaggle discussion forum or associated notebooks, under the specified open-source terms. A public GitHub push alone should not be treated as satisfying this requirement. Do not silently change the user's repository visibility or post to others without authorization.

Prepared notice for review, not posted:

**Title:** Public repository: agent configurations, development runs and calibration notes

**Body:**

I’m sharing my public competition repository here so it is available to other participants: https://github.com/ShubhiDixit09/kgl.gma

It contains agent configurations, reproducible development notebooks, and scalar experiment records. Competition datasets, model weights, reference patches and private verification logs are excluded from the published project.

The local experiments are development diagnostics, not hidden leaderboard results. In particular, reference-patch checks revealed environment limitations, so those pass counts should not be read as agent accuracy. The repository records the limitations and preserves earlier unsuccessful experiments.

## Checks that cannot be certified by code inspection

The participant must meet the eligibility, one-account/team, ownership and external-data licensing rules. Account identity verification has not been independently certified. No external training dataset or LoRA adapter has been introduced in these candidates. Keep third-party attribution and licenses intact. Complete any platform identity or legal-agreement step personally if requested.

The main final deadline currently reads 2 December 2026, 23:59 UTC; entry/team deadline 25 November. The overview now adds a $10,000 E2B/E4B bonus requiring one of the two final selections. It also retains a 12 November event-highlight statement; this should not be confused with the listed main final deadline. The legal rules still list $65,000 in main prizes while the page sidebar shows $75,000 including the bonus. These prize statements do not change the current candidate's model or format requirements.

## Sources

- https://www.kaggle.com/competitions/gemma-4-developer-agent/rules
- https://www.kaggle.com/competitions/gemma-4-developer-agent/overview
- https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions
- Pinned staff queue announcement: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747519. Distinguish staff statements from participant comments and historical delay estimates.
- Participant packaging report (unverified host behavior, not a rule): https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/752282. Our builder avoids directory entries independently.

## Next decision

Candidate packaging and V14 runtime comparison are complete. Resolve Kaggle public sharing with the participant's authorization, including an explicit OSI-approved commercial-use license for original project code while preserving third-party terms. Apache 2.0 is the proposed choice; no license was applied without approval. Recheck the selector and choose the exact V19 31B archive as the initial baseline if approved; record its digest, submission ID, status, errors and eventual public score. A submitted or queued job is not a scored result. Later changes should be separate versioned submissions, within daily/pending limits, with final selections reviewed before the deadline.
