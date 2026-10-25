# Runtime and calibration follow-up

The first CPU mock-provider check completed in Kaggle Version 3 (362044435). It did **not** validate a thinking-budget contrast: all three requests failed provider selection before reaching HTTP. The request used a bare model name that overrode the prefixed client name.

The inspected pinned official registry installs `install_litellm_reasoning_patch()`. A direct, unpatched LiteLLM check is therefore insufficient to characterize this competition runtime. Version 4 (362046231) corrects both issues and was observed running on CPU. The GPU comparison remains blocked until real captured requests establish a contrast. The pinned stack is google-adk 1.36.1, litellm 1.82.4, google-genai 2.11.0, swegemma 0.2.11; the previously cited upstream issue concerns a different ADK version and cannot establish behavior here.

## Remaining reference-control diagnostics

Private diagnostics were inspected without exporting test bodies or expected outputs:

- FastAPI 14356: optional host HTTP compression codecs change a default header and break reference snapshot comparisons. FastAPI still inherits host packages in V4. Clean dependency isolation needs a controlled rerun; changing protected snapshots is not appropriate.
- FastAPI 15745: verifier reports 33 passed and 3 skipped with exit code zero, while task resolution is false. Inspect required-test matching and dependency-conditioned skips before classifying this as a coding failure.
- Rich 4070: six syntax-render snapshot assertions fail; 118 tests pass. The prior import problem is repaired, but broad Pygments version constraints do not establish snapshot compatibility. Inspect the repository dependency lock before selecting a version; do not alter expected output.
- Requests 6589: prior scalar result records verification timeout. Cause remains unconfirmed.

These are evaluation-environment findings, not additional successful actor repairs. Existing 10/24 actor counts came from rescoring saved patches. No new model improvement or leaderboard score has been established.
