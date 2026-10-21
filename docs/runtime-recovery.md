# Reproducing the official stack

Observed in the signed-in Kaggle notebook on 21 October 2026.

## Recover the compatible environment

A fresh competition notebook started Python 3.13. Its official wheelhouse includes
`cp312` binary wheels; installing the full bundle failed at `apache_tvm_ffi` with
"not a supported wheel on this platform." Changing the filename cannot change
the Python ABI and is not a fix.

Forking the [host starter](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent)
preserved Python **3.12.13**. The starter's offline wheel installation then
completed successfully. The known `cu128` to `+cu128` restoration concerns version
metadata stripped by the dataset uploader, not an ABI change. Both are distinct.

The [participant walkthrough](https://www.kaggle.com/code/cocoyachi/gemma-4-dev-agent-zero-to-first-valid-submission)
helped locate the wheelhouse, but its `swegemma.models.discovery` import was absent
in the attached package version. Use the host's
`adk_submission.discovery.discover_declared_models` and verify the current API.

## Attached resources

- Competition: `gemma-4-developer-agent`.
- Dataset: `metric/gemma-4-developer-agent-wheelhouse`.
- Model: `google/gemma-4/other/gemma-4-12b-it-qat-w4a16-ct/2`.
- Accelerator: four NVIDIA L4s, each reporting 23,034 MiB.
- Internet disabled. The UI refused the L4 selection until internet was off.
- The quota dialog initially reported 30 hours remaining. L4 quota accounting and
  remaining quota must be checked again before subsequent runs.

The original incompatible session was stopped. No packages were installed on the
user's host Python; package changes occurred in Kaggle's ephemeral session.

## Validation and startup

The copied sample, converted to the permitted 12B base with sample adapters
removed, passed `validate_directory(..., limits=build_submission_limits()[0])`.
Model discovery returned exactly the 12B base.

vLLM reached readiness in **519.655439514 seconds** on this cold run, with tensor
parallelism four, a 32,768-token limit, 0.90 GPU-memory utilization, Gemma 4 tool
and reasoning parsers, and the host's 12B architecture override. This is one
observed startup, not a throughput benchmark or a prediction of future latency.

The working environment reported `swegemma==0.2.11`,
`adk-submission==0.2.13`, `adk-eval-core==0.1.0`, `vllm==0.19.1`, and
`transformers==5.13.1`. Record these independently from filenames in an attached
wheelhouse because the host starter and a fresh notebook may expose different
package combinations.

Three same-task development runs completed. The minimal policy failed after using
all 40 tools; the checkpoint policy passed in 32 tools but included an editing
helper; the checkpoint plus final-diff hygiene policy passed in 37 tools with only
`rich/table.py` changed. Exact results and hashes are recorded in
`results/official-smoke-2026-10-21.json`. These adaptive runs identify an agent
control failure and a candidate remedy; they are not a held-out score.

`scripts/kaggle_smoke.py` records the corresponding setup and evaluator API. It
expects this repository's `scripts` package to be available in the kernel when
importing the common baseline instruction. It is an operational development
runner, not a competition host entrypoint.

The subprocess backend is the host starter's notebook development path. It does
not establish Docker resource isolation or prove that scorer-only files cannot
be accessed by a malicious command. Security isolation and production equivalence
must be assessed separately. A training-task smoke result cannot be reported as
a held-out competition score.

The GPU session was explicitly stopped after the measurements. The notebook remains
saved as a private development artifact; no Kaggle competition submission was made.
