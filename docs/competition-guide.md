# Competition guide — verified 20 October 2026

This is a practical paraphrase of the official main and paper competition pages, including their competition-specific and foundational rules. The linked official texts control. No eligibility determination or rules acceptance is made on the participant's behalf.

## Source verification

TinyFish searches discovered the official pages, but rendered fetches repeatedly failed with Kaggle's CSS-chunk error. The rules were then recovered from Kaggle's own public, unauthenticated read-only services, whose paths were present in its public application JavaScript:

- `competitions.CompetitionService/GetCompetition`
- `competitions.PageService/ListPages`

The main competition ID is **149921**, and the paper track ID is **163111**. `scripts/fetch_competition_reference.py` reproduces the retrieval. Local complete source responses are retained under ignored `tmp/official/`; this repository publishes summaries, not a wholesale copy of the rule text.

Sources: [main overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview), [main rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules), [data](https://www.kaggle.com/competitions/gemma-4-developer-agent/data), [paper overview](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/overview), [paper rules](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/rules).

## What the competition measures

Build an autonomous agent that fixes real Python bugs or implements requested features. It receives an issue and repository snapshot, changes the code, and submits a unified Git diff. The grader applies the patch and runs validation tests; an issue passes or fails. The aggregate metric is the proportion of repositories successfully repaired.

The **private leaderboard determines prizes**, not the public leaderboard. The data page says about 120 hidden tasks, split evenly between public and private portions, from private repositories. These are approximate counts, not a guarantee of exactly 120 tasks. Metadata reports a 50% public split.

There are **129 public development tasks**, from FastAPI, Rich, Requests and HTTPX. Public records include reference patches and test patches for offline training/evaluation; hidden agent inputs do not include those answers. Provided assets include repository snapshots, AST dependency/call graphs, 256-dimensional embeddings, offline dependency wheels, Docker files, a sample submission and `HARNESS_README.md`.

This split means gains on the four public repositories may not transfer. Repository-held-out and fresh-repository evaluation are necessary research checks.

## Dates and prizes

| Event | UTC | IST (UTC +05:30) |
|---|---|---|
| Main start | 23 September 2026 | Already started |
| Paper start | 22 September 2026 | Already started |
| Paper final | 12 November 2026, 23:59 | **13 November, 05:29** |
| Main entry / accept rules by | 25 November 2026, 23:59 | **26 November, 05:29** |
| Main join/merge team deadline | 25 November 2026, 23:59 | **26 November, 05:29** |
| Main final | 2 December 2026, 23:59 | **3 December, 05:29** |

Hosts may change the timeline. Aim to finish uploads and score checks at least a day early.

- Main prize pool **$65,000**: first **$37,000**, second **$18,000**, third **$10,000**.
- Paper pool **$35,000**: Overall Best Paper **$15,000**, Best New Resource **$10,000**, Best New Application **$10,000**.
- The advertised **$100,000 is the combined pool**, not the main first-place prize.

## Main submission

Upload **`submission.zip`** with **`agent.yaml` at the archive root**. This is an agent configuration submission, rather than a CSV of predictions or an unrestricted Python entrypoint.

Optional content includes:

```text
submission.zip
  agent.yaml
  eval_config.yaml
  configs/sampling.yaml
  prompts/system.md
  sub_agents/analyzer.yaml
  adapters/<name>/adapter_config.json
  adapters/<name>/adapter_model.safetensors
  skills/<name>/SKILL.md
  skills/<name>/scripts/...
  skills/<name>/resources/...
```

The harness compiles the configuration into Google ADK agents, with additional restrictions. `!include` resolves relative to the including file. Paths and symlinks cannot escape the submission root.

**Limits:** one main submission per day; select up to two final submissions. Metadata currently allows one pending submission per team and a 20,480 MB upload-size limit. The latter is a platform metadata field and should be rechecked when packaging.

The harness generates `submission.parquet` containing task IDs and patch strings (or `NO_PATCH`). It is **not** the main artifact we manually submit.

Operational sequence:

1. Join and accept the main rules; complete identity verification if Kaggle requests it. Metadata marks this competition as requiring identity verification. The user confirmed joining on 20 October; account verification has not been inspected.
2. Download the official development bundle, sample submission and harness guide using the joined account.
3. Run the unchanged official baseline first. Record the installed harness version and environment.
4. Validate our configuration and archive with the official validator and local evaluation commands from `HARNESS_README.md`. Exact commands are pending access to that file; do not invent a YAML schema.
5. Upload `submission.zip` using the competition submission interface. A completed upload is not proof of a scored run; inspect the result and errors.
6. Use the one daily submission strategically after local validation.
7. Explicitly select at most two final submissions before the deadline and verify their status.

## Allowed models, tools and compute

The currently published allowed base models are:

- `gemma-4-31b-it-qat-w4a16-ct`
- `gemma-4-12b-it-qat-w4a16-ct`
- `gemma-4-e4b-it-qat-w4a16-ct`
- `gemma-4-e2b-it-qat-w4a16-ct`

**All agents and subagents within one submission must use the same base model.** Mixing a small routing model with a large coding model in a single submission is not permitted. Role-specific LoRA adapters are optional and allowed; store PEFT adapter directories and reference each adapter from its `LlmAgent`.

This corrects older participant posts that describe a 31B-only competition. The current official rules take priority.

The fixed tool surface comprises:

| Tool | Purpose |
|---|---|
| `run_command` | Bash command in the repository sandbox |
| `submit_patch` | Capture the working-tree diff, including new-file intents |
| `get_status` | Budget consumption and patch state |
| `read_file` | Read repository files, optionally by inclusive line range |
| `edit_file` | Replace a string in an existing nonempty file |
| `write_file` | Create or overwrite a repository file |
| `get_code_neighbors` | Incoming/outgoing graph neighbors |
| `search_similar_code` | Search supplied code embeddings |
| `get_code_subgraph` | Inspect a graph induced by supplied symbols |

Custom subagents can be exposed through `agent_tool`. Skill manifests need YAML frontmatter including `name`. `run_skill_script` executes skill scripts **inside the persistent Docker sandbox**; scripts share filesystem state with `run_command` and consume the central execution budget. `load_skill_resource` reads domain resources.

Thus deterministic helpers are feasible as sandboxed scripts, but arbitrary imports/execution outside the sandbox are not authorized. Exact schema, parallel execution semantics, context compaction, adapter rank limits and available package versions must be read from the official harness, not inferred from generic ADK documentation.

**Runtime:** 12 hours for the entire task set, **including sandbox setup** and excluding the grader's subsequent patch validation. Optional per-task time limits belong in `eval_config.yaml`. At approximately 120 tasks, an equal allocation would be about six minutes per task before accounting for setup; this is our arithmetic, not a published per-task cap.

**Hardware:** the competition has L4 × 4 machines, with **96 GB total GPU memory**. Their notebooks consume GPU quota at **twice** the rate of the older T4 × 2/P100 machines. Hosts reserve the right to change that rate. L4 access is restricted to notebooks attached to this competition; **internet must be disabled for all L4 sessions**. Availability and the user's remaining quota have not been inspected. There is no verified promise here of unlimited free training or a specific personal weekly quota.

## Participation, sharing, data and licenses

- Use one Kaggle account and belong to one registered team; maximum **five people**. Each team member registers individually and confirms the team invitation.
- Merges must meet the team-size, deadline and combined-submission-count limits.
- Do not privately share competition code or data across separate teams. Public code sharing is permitted under the specified open-source conditions and must also be shared on the competition's Kaggle forum or notebooks for all participants.
- Keep our repository private to the registered team during development. A public GitHub push alone should not be assumed to satisfy the Kaggle public-sharing rule.
- Competition data has stated commercial/research use rights, but also explicit security and redistribution restrictions. Do not infer unrestricted redistribution from the Apache label. Keep the bundle and reference answers out of Git.
- External data and tools are permitted subject to licenses, reasonable accessibility and the host's minimal-cost/reasonableness standard. This does not override the fixed allowed-model rule for evaluation.
- Automated ML tools are allowed if their licensing permits rule compliance.
- Do not use human predictions or hand labels of the competition validation/test records in submissions. Public training-label use and offline diagnostic evaluation are different from leaking hidden-test answers.
- Our production observation format should exclude gold patches, grading test patches and future repository history. Inspecting reference patches for offline scoring must not accidentally put them in retrieval or prompts.
- Open-source code used for submissions must satisfy the stated OSI/commercial-use requirements, with specific rule exceptions where applicable. Track source licenses and teacher-output terms separately.

## Eligibility and prize obligations

The rules require a registered Kaggle account and normally the older of age 18 or the local age of majority; exceptions require sponsor agreement and parental/guardian consent. The listed excluded residence regions are Crimea, the so-called DNR/LNR, Cuba, Iran and North Korea; sanctions/export-control restrictions also apply. Local eligibility rules still apply. India is not on that listed residence exclusion list; that alone is not an individual eligibility certification.

Employees/interns/contractors/officers/directors of competition entities may participate when permitted by internal policies but cannot win prizes. If representing an employer or institution, obtain the applicable authorization and comply with its policies. False eligibility/ownership information can disqualify an entry.

Winning submissions must be reproducible. Deliver the relevant training/inference code, environment/resource details and methodology, grant the required winning-submission license (listed as Apache 2.0), and supply eligibility, license and tax documents. Commercial third-party software and incompatible input/pretrained-model licenses have specific exceptions; they must still be disclosed and compliant.

Potential winners normally have **one week** to respond to notification and **two weeks** to return requested prize paperwork. Taxes are the winners' responsibility. Team prize money is split evenly unless the eligible team unanimously specifies another split before payout. Ties favor the earlier submission.

Other foundational provisions cover sponsor adjudication/disqualification, website failures and late submissions, cancellation/modification, participant warranties and indemnity, publicity/name-and-likeness permission, privacy/data transfer, and no offer of employment. California law and Santa Clara County courts are stated for disputes. Foundational rules expressly prevail over conflicting competition-specific provisions. Read the linked official legal text before relying on this paraphrase.

## Optional paper track

This is a **separate competition that must be joined separately**. Main-competition participation is not required.

Submit a Kaggle Writeup with title/subtitle, abstract, introduction, methods and experiments, related work and citations. **Maximum 3,000 words**, reporting original, unpublished research. Submissions are non-archival: entering does not bar later conference submission.

Optional assets include a public notebook and a publicly accessible paper PDF through Public Project Link. Links must work without login or paywall. Attached private Kaggle resources may become public automatically after the deadline.

Create and save a Writeup, then explicitly press **Submit**. A saved draft is not an eligible entry. Paper-specific rules allow **five submissions/day** and up to **two final submissions**, with the same maximum team size of five.

Five equally weighted criteria, each scored 0–5 and averaged:

1. Novelty: new insight or understanding, not just unfamiliar terminology.
2. Quality: generality and transfer beyond the competition.
3. Relevance: significance for software engineering/agentic learning.
4. Verifiability: enough detail to understand and check methods, data and analysis.
5. Clarity: clear presentation.

Rubric scores will not be shared. Ties favor the earlier entry. The rules list three award categories, while the evaluation page says the three highest-scoring papers receive awards; exact category assignment is not explained in the recovered text.

## Constraints verified in the downloaded harness

The signed-in data page provided `HARNESS_README.md` and the public task manifest. The harness adds stricter practical limits than the platform upload allowance:

- **Less than 3 GiB unpacked**, including adapters; at most 10,000 files and 1,000 YAML files.
- Exactly one root `agent.yaml`, `agent.yml`, `root_agent.yaml` or `root_agent.yml`.
- Packaged extensions: `.yaml`, `.yml`, `.md`, `.txt`, `.py`, `.json`, `.safetensors`. No arbitrary Python host entrypoint: the agent is compiled from declarative YAML.
- **32,768 tokens total** for prompt, reasoning and output. Model-family advertised context sizes do not override this.
- Task containers have **4 GiB RAM, two vCPUs and no network**.
- Changes to protected tests/configuration are stripped before grading. Fix source code; place temporary reproducers in `/tmp` so they do not accidentally enter the patch.
- `submit_patch()` ends a task. `get_status()` and `submit_patch()` do not consume the tool-call budget.
- `search_similar_code` uses symbol-name matching against supplied vectors, rather than arbitrary natural-language query embeddings.
- The sample's one-minute/ten-tool budget is illustrative, not a recommended competitive budget.

The 129 public tasks are heavily imbalanced: 67 FastAPI, 48 Rich, 13 Requests and one HTTPX. A pooled development score alone cannot establish generalization to the hidden private repositories.

## Remaining operational checks

- Run the official validator and inspect the complete sample archive.
- Verify the user's Kaggle GPU quota, L4 availability and identity-verification status.
- Check current host announcements before expensive training or final packaging.
- Profile model startup, generation, tool execution, adapter loading and sandbox setup.
- Confirm the selected training-data licenses and public-sharing plan.

The participant has confirmed joining. No paid compute, model training, competition submission, or public paper publication has been initiated.
