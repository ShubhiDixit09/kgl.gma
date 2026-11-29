# M1 verification experiment — completed

Candidate B is rejected. Control A solved 8 of 12 tasks. B solved 7. There were zero candidate-only wins and one baseline-only win, requests_7328. The required gain was at least two net solves across at least two repositories.

## Execution

The completed private Kaggle run is [version 375713857](https://www.kaggle.com/code/shubhidixit06/fork-of-gemma-isolated-environment-calibration/log?scriptVersionId=375713857). It finished in 8,810.9 seconds on 4 NVIDIA L4 GPUs with Python 3.12.13. Every task passed calibration through an empty-patch failure and reference-patch success. Both actors ran on all 12 tasks, alternating pair order with a single warmed model server.

A was reconstructed from the public source and matched the SHA-256 printed by the scored M1 V1 output exactly. Only prompts/system.md differs in B. The archives and member hashes are in build-receipt.json.

The first two attempts failed before inference. One used top-level await in a Python script, and the next used a Python 3.13 image incompatible with the frozen wheel bundle. Recovery copied the earlier calibrated notebook environment. A console preflight verified Python 3.12 and four L4 GPUs before the completed run.

## Paired outcomes

| Task | A resolved | B resolved |
|---|---|---|
| requests_6644 | Yes | Yes |
| requests_6592 | Yes | Yes |
| requests_7328 | Yes | No |
| requests_7309 | Yes | Yes |
| rich_4077 | Yes | Yes |
| rich_3067 | Yes | Yes |
| rich_4006 | No | No |
| rich_3938 | No | No |
| fastapi_14372 | Yes | Yes |
| fastapi_14246 | No | No |
| fastapi_15588 | No | No |
| fastapi_14794 | Yes | Yes |

## Timing and limitations

The mean reported total duration was 315.72 seconds for A and 302.64 seconds for B. These totals include grading. The saved field elapsed_setup_agent_seconds also includes grading, despite its name. Use it as total elapsed time only. The current receipts do not isolate competition-counted setup plus agent time.

Including grading, a conservative extrapolation to 120 tasks, adding model startup and replacing two average task times with the observed maximum, gives 10.78 hours for A and 10.35 hours for B. This cannot establish the requested 15 percent runtime reserve. The accuracy failure independently prevents promotion.

This is a screen on previously exposed public tasks in a subprocess environment. Hidden Docker parity and hidden-score improvement remain unmeasured. Both agents included reproduction scripts in their passing fastapi_14794 patches. B included seven repro files, a patch-hygiene concern even though the grader accepted it.

No competition submission was made from this experiment. The pending adapter submission is independent. Preserve M1 as the best completed competition control until another scored entry improves it.

## Files

- actor-results.json contains all 24 scalar results and patch hashes.
- calibration-results.json contains the 24 control outcomes.
- summary.json records the rejection and timing limitations.
- control-A.zip and candidate-B.zip contain the exact actor packages.
- ../../notebooks/behavior-verification-pair-v1.py is the recovered executable script transport.
- ../../notebooks/behavior-verification-pair-v1-readable.py contains its decoded evaluation source.

The GitHub checkpoint contains scalar receipts and actor configuration. Full private traces and grader output remain in the saved Kaggle notebook output.

