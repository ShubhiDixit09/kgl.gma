# Python 3.12 isolation probes and compatibility blocker

Copying the existing experiment retained Kaggle's July 1 environment pin. A separate CPU-only source review passed its Python 3.12 assertion: Python 3.12.13, internet off, no draft kernel started. The original GPU experiment and its saved policies were not changed. Setup reviews completed in 24.0 and 18.6 seconds.

The official sandbox setup script has SHA-256 `0263995ade90f83c8efa0ab5c7c9b7629696f39bc75274d58fc27ab774568409`. It both changes dependency setup and rewrites pytest discovery configuration. It was inspected statically, not executed. Treating that entire script as a dependency-only intervention would confound the next comparison.

## Actual isolated checks

Kaggle notebook `gemma-isolated-environment-calibration` Version4 (361938922) produced all four strict interface-probe rows. Each group used a fresh Python 3.12 venv without system site-packages. Frozen supplemental wheel names, sizes and hashes were verified before offline installation. All imports ran with Python isolation enabled; zero package paths outside each environment were observed.

| Group | Install | Interface result |
|---|---|---|
| FastAPI missing modules | Passed | dirty_equals and inline_snapshot import |
| Requests, pytest-httpbin 2.0.0 | Passed | httpbin import fails; expected fixtures absent |
| Requests, pytest-httpbin 2.1.0 | Passed | Same import failure; expected fixtures absent |
| Isolated lexer | Passed | Pygments detects Python rather than IPython |

These are interface checks, not repaired reference scores. The lexer probe does not establish that the Rich repository's full tests pass. The missing FastAPI modules import, but the repository's complete dependency graph and tests have not been exercised.

The smoke runner deliberately uses pytest8.3.4. It does not claim that this is every snapshot's required pytest version. Installation success is insufficient: strict pass accounting also requires module imports, no inherited package paths, the requested fixtures, and the expected lexer where applicable. Private install/fixture logs remain in private notebook output; only sanitized results are saved here.

## Requests failure mechanism

Both environments resolved httpbin0.10.0 alongside Werkzeug3.1.9. Importing httpbin fails because it imports `parse_authorization_header` from werkzeug.http. Werkzeug's [official changelog](https://werkzeug.palletsprojects.com/en/stable/changes/) documents that API's deprecation in2.3 and removal of previously deprecated code in3.0; the2.3 series also includes Python3.12 compatibility fixes.

There is a second compatibility boundary: Flasgger0.9.5 [imports Flask JSONEncoder](https://github.com/flasgger/flasgger/blob/0.9.5/flasgger/base.py), while Flask's [official changelog](https://flask.palletsprojects.com/en/stable/changes/) records its removal in2.3. Flask2.2.5 includes compatibility updates for Werkzeug2.3. These upstream API dependencies support testing a separate legacy-fixture candidate with Werkzeug2.3.8 and Flask2.2.5, retaining each snapshot's pytest-httpbin version and httpbin0.10.0. This is a compatibility hypothesis, not a calibrated fix or a production dependency recommendation.

The compatibility acquisition notebook is prepared. Browser calls repeatedly timed out during code transfer and reconnection; its save/run was not verified. Inspect the acquisition editor and version history before retrying. Do not claim that the candidate wheels were acquired or imported successfully.

## Next execution

1. Restore browser access and inspect the acquisition notebook before saving another version. Transfer and verify the compatibility code, then acquire and hash the candidate wheels privately.
2. Repeat offline isolated interface checks with the candidate constraints. Keep the original failed results and bundles for comparison.
3. Resolve complete snapshot test/runtime dependencies into separate environments. Preserve distinct pytest-httpbin2.0 and2.1 groups, and record final resolved versions.
4. Run reference and empty controls on all24 tasks under a new explicit environment identity. Keep failed setup outcomes unknown, preserve the full denominator, and do not alter tests or mix V3 model scores with new grading results.

All25 available local unittest checks pass, including rejection of missing, extra and corrupted wheel artifacts. No new model comparison, calibrated repair rate, submission or leaderboard result is claimed.
