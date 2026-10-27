# Runtime qualification before further submissions

Submission is held at the user's request until measured improvement. The original
0.15 archive remains intact. Do not open a ready-to-submit dialog for an
unconfirmed skill candidate.

The current official dependency input contains swegemma 0.2.11,
adk-eval-core 0.1.0, adk-submission 0.2.13 and Google ADK 1.36.1. Hashes are in
`results/harness-api-inspection-2026-10-27.json`. Read released implementations
instead of relying on competitor README assertions. Task is a dataclass; the
first qualification attempt incorrectly assumed a Pydantic model and failed
before actor execution. That diagnostic failure is retained.

The new CPU qualification uses the actual `run_agent_sandbox`, SwegemmaContext
bound tools, AdkSandboxCodeExecutor and `verify_task`, without monkeypatching
those components. A scripted BaseLlm repairs an independently authored, tiny
Python fixture. It exercises each exact packaged actor separately, checks the
empty control, captures a nonempty patch, and grades it in a fresh sandbox.
This measures integration only, not Gemma's repair ability or Docker parity.

Important path distinction: the subprocess backend rewrites shell command paths;
the executor writes Python code into a sandbox file before running it. A literal
`/workspace` inside that Python file is not rewritten. Skills must receive the
observed Git root from the official command tool, as their current instructions
already require. Docker's actual `/workspace` differs from subprocess host paths.

The released runner allows focused tests by default; its instruction disabling
pytest/unittest is conditional on `enable_sandbox_testing=False`. Do not change
our policy based on the conditional string alone. The same runner explicitly
requests a final text-only completion after submit_patch. The existing
terminal-submit candidate is therefore a plausible efficiency experiment;
repeated successful submissions alone do not establish repair harm.

The recovered audit covers all 48 original traces. Thirteen have no regex-detected
edit intent and zero corrected successes; three of those still have nonempty
patches, illustrating detector limitations. Nineteen explicit edit errors appear
in seven actors, including two successful concise actors. Treat these as
associations, not causal bottleneck estimates. Full scalar extraction is still
partial and labeled accordingly.
