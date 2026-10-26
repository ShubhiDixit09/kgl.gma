# Bounded repository context retrieval

Implementation: `agent_tools/retrieve_context.py`. It is a Python CLI/helper prototype, not an SDK-registered tool and not a promoted submission. It uses the standard library and Git. Call it from the repository containing this helper with:

```bash
python3 -m agent_tools.retrieve_context --root /path/to/target/repo --query 'split_graphemes' --top-k 6
python3 -m scripts.evaluate_retrieval /tmp/private-localization-cases.json --top-k 6
python3 -m scripts.smoke_retrieval_project
```

The target root must be a Git repository top level. Only current tracked source files are read. Deleted, untracked, vendored, generated, oversize and symlink paths are not treated as ordinary searchable source. The tool does not inspect history, import the target project, execute it, contact services, or accept evaluator labels.

Each candidate includes a heuristic score, SHA-256 of bytes read, line count, matching lines, Python definition locations and up to three merged context windows. Text matches indicate possible callers/tests; this is not static call-graph resolution. Non-Python text is searchable without AST information; malformed Python remains searchable. Long lines, dropped results, query-token limits and incomplete scans are explicit. Source may change concurrently: reread before editing and compare hashes.

Defaults: 5,000 considered source paths, 32 MiB read, 512 KiB/file, 64 non-stop query terms and 16,000 serialized output characters. Narrow identifiers work better than full prose issues. Lexical retrieval misses conceptual synonyms and ranks repeated identifiers heuristically; these limitations require real issue-localization evaluation.

## Validation completed

Fixture-based retrieval tests cover symbol/caller/test retrieval, async/nested definitions, syntax errors, non-Python code, symlink/untracked exclusion, explicit budgets, deterministic ties, changed-source hashes and root/query validation. Evaluator tests verify partial recall calculation and that expected file labels never enter the retrieval call. Additional tests cover archive projection, unified patch parsing, missing labels/error denominators, minimal skill packaging, generated diagnostic startup/error reporting and the fresh-pair validation gate. The current complete local suite passes 70 tests.

A reproducible four-query smoke searches this project's current scripts/tests/helpers. It is an easy identifier lookup and latency check, not a repair benchmark. See `results/retrieval-project-smoke-2026-10-25.json`. No private task text, gold patches, model messages or Google Docs content is included.

## Next integration gate

1. Run on frozen public-task baseline checkouts; retain evaluator-only expected source paths separately. Report file recall@k, all-file hit rate, incomplete scans, output size and latency, including misses.
2. Compare against a fixed plain identifier-search control; do not interpret the easy smoke as evidence of a retrieval gain.
3. Verify the pinned competition SDK's `run_skill_script` schema and sandbox script paths. Package only the helper, not the offline evaluator or labels. Until that succeeds, do not add invented tool names to agent.yaml.
4. Freeze a candidate differing only in retrieval access/instructions, then run a paired agent comparison. It must improve resolved issues within the same full runtime envelope before promotion.

The existing evidence-led prompt experiment remains separate; this helper is not silently injected into its frozen policies.

## Matched plain-search control

`python3 -m scripts.evaluate_retrieval /tmp/private-cases.json --compare` compares lexical ranking with alphabetical matching-file order using the same tokenizer, tracked-file scope, scan budgets, k and context rendering. This isolates ranking, not the total cost or capabilities of an interactive rg session. Method order alternates per case. Wins and losses use per-case file recall, with ties retained.

The four-query project smoke ties on all four queries at k=6. Both methods retrieve every expected file, with no incomplete scans. No superiority or coding-score benefit is demonstrated. See `results/retrieval-control-smoke-2026-10-25.json`.

Build metadata is now separate from the live run journal: the evidence-led notebook builder emits `build-protocol.json`; its tests write to temporary directories. Running tests must not reset `staged-run.json` or erase observed Kaggle status.

## Competition snapshot diagnostic

`scripts/run_snapshot_retrieval.py` freezes up to eight tasks per repository using metadata-only SHA-256 ordering and seed `gemma-snapshot-localization-v1-20261026`. It compares the same two ranking methods at k=6. Queries contain only the first 20,000 characters of `problem_statement`; hints and developer/test patches are not sent to retrieval. Distinct supported destination paths from developer patch headers are offline labels. Absent/new files count as misses; processing errors remain zeroes in the primary denominator. Tasks with no supported source label are counted separately.

Snapshots are streamed one at a time. Only regular supported source files are copied to a temporary directory and indexed in a fresh Git repository; archived Git config, history, links and non-source assets are excluded. This is an archive-source projection, **not verified parity with the original tracked checkout**. The report records extracted bytes, unavailable labels and incomplete scans. A projection budget failure is an explicit error, not a truncated success. No source modules are imported or executed. No model or scorer runs.

`python3 -m scripts.build_snapshot_retrieval_script` produces a self-contained Kaggle CPU Script and module/source hashes. Copy the complete Script text back from the editor and compare it exactly before running. Its output contains scalar metrics and hashed task IDs, not queries, patches or retrieved code. Timing excludes projection when reported as query latency; `total_seconds` includes it.

This diagnostic deliberately measures localization, not whether an agent can formulate the same query, apply a correct edit, or pass tests. A ranking advantage would justify a separate SDK integration and full-envelope paired repair test, not automatic promotion.

The corrected Version 2 run completed **25/25** tasks (8 each for Rich, FastAPI and Requests, plus the single HTTPX task), with zero processing errors or incomplete scans. Lexical ranking had macro file recall **0.5784**, all-file hits **13/25**, and **16 wins, 0 losses, 9 ties** versus alphabetical matching-file order. Mean query time was 1.0172 seconds versus 0.2232 seconds. FastAPI all-file hits were only 2/8. See `results/snapshot-retrieval-completed-2026-10-26.json` for scope and per-repository aggregates. The first run was invalid for ranking evaluation: it assumed `diff --git` headers, while all 129 manifest patches use plain unified headers. The corrected parser consumes hunk lengths so header-like patch body text cannot become labels. The title of Version 1 said 24 tasks; actual metadata selection includes the additional HTTPX task and is 25.

## Optional skill candidate

`python3 -m scripts.build_retrieval_skill_candidate` stages `experiments/retrieval-skill-v1/actor`. It adds `skills/bounded-repo-context` and a short usage appendix to the concise 512-token baseline; other tools, settings and caps remain identical. The actor includes exactly four files: agent/evaluation configs, SKILL.md and a byte-identical retrieval script. The evaluator, labels and run protocol live outside that actor directory.

Pinned SDK source inspection confirms `skills` contains relative skill-directory paths and `run_skill_script` accepts `skill_name`, `file_path` and a string-list `args`. The official wrapper materializes resources in a temporary directory and changes cwd before invoking a Python script. Therefore the helper requires an **observed absolute target repository root**, not `.`. A subprocess fixture verifies the packaged CLI from an unrelated cwd. `scripts/build_skill_wrapper_smoke.py` stages an isolated test using the actual pinned SDK wrapper-generator body, without loading a model or the full SDK dependency stack. Full pinned compiler and sandbox validation, followed by paired repair evaluation, remain required before promotion.

The isolated official wrapper check passed in private Kaggle Version 1: the absolute-root fixture succeeds, the relative `.` case fails, and source bytes remain unchanged. See `results/retrieval-skill-wrapper-completed-2026-10-26.json`. Only method signature annotations were removed to isolate the generator; its body was unchanged. A separate CPU script, `scripts/build_retrieval_sdk_compile.py`, checks the real compiler and ADK executor with stub repository tools, an uncalled model and a subprocess fixture. It limits offline dependency installs to 512 MiB of official wheel artifacts. This still does not establish production harness binding.

`scripts/build_retrieval_pair_notebook.py` prepares a new eight-task, counterbalanced 512-token comparison. It requires a successful real-SDK receipt matching every candidate file hash. It excludes the 61 known actor exposures and independently reconstructs the 25-task localization panel using only task IDs/repository metadata, excluding those too. All control failures and errors stay in the denominator. Nested skill resources are written before structural validation. The builder never launches a run and its tests write only to temporary directories. A future run must measure repair accuracy and full elapsed time, not just helper recall.
