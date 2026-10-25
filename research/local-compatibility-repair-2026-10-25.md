# Compatibility repair: local validation and Kaggle repeat

At the initial local-validation checkpoint, the connected Chrome context was unavailable. Work continued locally using CPython3.12.14. Kaggle's pinned CPU runtime is3.12.13; these results are local reproductions, not Kaggle runs or new reference-control scores.

## Results

| Environment check | Before local repair | After local repair |
|---|---|---|
| FastAPI missing-module imports | Pass | Pass |
| pytest-httpbin2.0.0 provider and httpbin import | Fail | Pass |
| pytest-httpbin2.1.0 provider and httpbin import | Fail | Pass |
| Python lexer without inherited IPython plugins | Pass | Pass |

All four environments have zero observed package paths outside their fresh venvs. The Requests groups retain the snapshot's respective pytest-httpbin version and httpbin0.10.0. The validated smoke profile uses Werkzeug2.3.8, Flask2.2.5 and Flasgger0.9.7.1. Pytest8.3.4 remains an explicit smoke setting, not a claim to satisfy every snapshot's test requirements.

Own integration tests also passed three checks for each Requests group: repository-style fixture overrides serve HTTP JSON, HTTPS succeeds with the fixture CA and hostname verification, and the default trust store rejects the private certificate. Total:6 passed,0 failed,0 errors,0 skipped. There is no TLS verification bypass. These tests use local loopback fixture servers, not Kaggle protected tests.

## Why the earlier bundle failed

The earlier wheel-only acquisition selected Flasgger0.9.5. That release imports `imp`, which fails in Python3.12 after the initial Werkzeug API problem is fixed. The unmodified PyPI Flasgger0.9.7.1 source uses importlib instead. Its source archive hash is `ca098e10bfbb12f047acc6299cc70a33851943a746e550d86e65e60d4df245fb`.

The source was built in a separate venv with setuptools80.9.0, wheel0.45.1, packaging26.3 and SOURCE_DATE_EPOCH315532800. The resulting wheel hash is `a1d90b6bfc0c09cd30c83e2afee3cb3eb2c9730f125460d8da2ffb41ef57e981`. A second acquisition/build reproduced that hash and every frozen wheel filename, size and SHA-256 across all three groups. Third-party sources, wheels, environments and raw logs remain private work files; this repository contains metadata, own code and scalar reports.

The probe now applies explicit compatibility requirements during installation. Merely placing an older wheel next to a newer one does not constrain pip's selection. Probe pass accounting also requires the exact requested module observations, successful process exits and fixture discovery; empty or incomplete observations cannot pass.

## Reproduce

`scripts/acquire_compatible_test_wheels.py` consumes `results/local-compatibility-wheel-manifest-v2-2026-10-25.json`, builds the upstream wheel and downloads locked artifacts with required hashes. It fails if the rebuilt artifact or acquired inventory differs. It installs build tools only into its separate build venv.

`notebooks/hash-locked-compatibility-repair-2026-10-25.ipynb` combines acquisition, offline isolated probes and the six own HTTP/TLS integration checks. It asserts Python3.12 and is prepared for the pinned Kaggle CPU environment. The later Kaggle Version 5 repeat passed all four interface groups and both own fixture suites; see results/kaggle-compatibility-repair-2026-10-25.json. Internet is required for PyPI acquisition; target-package installation uses offline wheel sources.

## Calibration boundary

The full24-task reference/empty-control rerun remains pending. There is another constraint to resolve before claiming complete snapshot setup: public Requests base commit7a13c041dbef42f9f3feb14110f02626f6892e9a declares pytest>=2.8.0,<=6.2.5. Our smoke setting8.3.4 does not honor that historical upper bound. This requirement was read from an untouched public checkout; no reference patch was fetched. Do not describe a modern-pytest compatibility variant as exact historical dependency reproduction.

Keep the original V3 experiment immutable. Its completed policy comparison remains6/24 versus6/24. A dependency/interface repair cannot be counted as a model repair, and none of these results is a leaderboard score. All27 available local unit checks pass in addition to the six environment integration checks.

## Connected Chrome follow-up

Chrome access was restored on 25 October. The hash-locked code was pasted into the pinned CPU notebook and verified byte-for-byte through the editor clipboard before saving Version 5 (scriptVersionId=362025364). Kaggle reproduced all three wheel groups, passed all four isolated interface probes on Python3.12.13 with zero inherited package paths, and both own HTTP/TLS suites exited successfully. The final ENVIRONMENT_SMOKE_READY_NOT_CALIBRATION marker was observed. Competition input was removed from this smoke notebook before internet acquisition; no competition snapshots or model were needed. Earlier experiment versions remain immutable. Full reference/empty calibration is still pending, including the historical pytest constraint described above.

## Historical pytest cap: additional local check

A fresh isolated Python3.12.14 venv using pytest6.2.5, pytest-httpbin2.0.0 and the same compatible HTTP stack passed all three own HTTP/TLS integration tests (0 failures, 0 errors, 0 skipped). Default pytest assertion rewriting and certificate verification remained enabled. It emitted82 deprecation warnings. This satisfies the known historical pytest cap for the smoke suite; upstream repository tests and the Kaggle legacy-profile repeat are still pending. See results/local-legacy-pytest-cap-2026-10-25.json. Kaggle Version5 used pytest8.3.4 and completed successfully in72.7 seconds.
