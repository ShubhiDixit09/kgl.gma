# Research and experiment index

The current question comes from an editing failure: after an agent discards a bad
change, can it identify the conclusions that depended on that change? The
[recovery review](recovery-research-2026-10-22.md) develops the question and compares
it with existing validation, diagnosis and memory-rollback methods.

## Suggested reading route

| Reviewer question | Evidence to inspect |
|---|---|
| What is the current research question? | [Recovery research and proposed controls](recovery-research-2026-10-22.md) |
| What supports each design choice? | [Claim-to-evidence map](claim-evidence-map.md) |
| Which papers and official resources were consulted? | [Bibliography and reading-depth index](bibliography.md) |
| What was discovered, blocked, or only partially read? | [Complete URL register](source-register.json) and its preserved original records |
| What did this project actually measure? | [Official smoke results](../results/official-smoke-2026-10-21.json), [completed six-task screen and trace review](frozen-screening-v2-findings.md), [verified rows](../results/frozen-screening-v2-verified-2026-10-22.json), and [notebook archive](../notebooks/README.md) |
| How was the completed comparison held fixed? | [Frozen six-task suite](../experiments/frozen-suite-v2.json), [configuration bindings](../experiments/frozen-suite-v2-bindings.json), and [experiment protocol](../docs/experiment-protocol.md) |
| Which mechanism remains a proposal? | [Workspace/claim-recovery factorial design](../experiments/recovery-factorial-v1.json), explicitly marked unexecuted |
| What is executable in the new recovery work? | [Support bookkeeping instrument](../docs/support-ledger.md) and [CPU notebook](../notebooks/recovery-ledger-lab-2026-10-22.ipynb); constructed checks only, no model intervention or gain |

## Interpreting the results

Published results retain their original models, datasets and budgets. Each review
records the sections read and the limits of applying the findings to Gemma.
Reading a paper's methods and results is not a reproduction.

The three initial smoke runs all used the same public training task. Later policies
were informed by its earlier failures, so these runs do not establish a held-out
improvement. The archived notebook includes failed setup cells and a
submission/timeout ambiguity. Missing standalone artifacts are documented with
the archive. The later CPU lab checks support bookkeeping with hand-declared
links; it contains no model intervention.

The six-task screen finished with 0/6 resolved in both arms. The checkpoint ZIP
and the executed notebook were downloaded; the ZIP's 89 payload hashes, task
order, policy identities and patch hashes were verified. Its trace review shows
missed edits and malformed or extraneous patches, so the proposed recovery
mechanism has not yet been tested against a reliable repair workflow.

Combining workspace restoration with retraction of affected claims remains
untested. Rollback, state-bound evidence, dependency-guided memory repair,
incumbent retention and differential validation already have substantial prior
art. The proposed interaction needs an experiment; the bibliography does not
settle novelty.

The bibliography records reading depth. The full register also includes irrelevant
search hits, abstracts and failed retrievals. Citations without a structured
reading record are marked as such. PDF/HTML aliases and versions remain separate
URLs; the URL count is not a count of papers read.

## Reviews and source records

| Workstream | Synthesis | Original source ledger |
|---|---|---|
| Repository agents, localization, training and scaling | [Agent literature](agent-literature.md) | [Agent sources](sources-agents.json) |
| Verification quality, test selection and allocation | [Verification literature](verification-literature.md) | Citations in the synthesis; missing structured depth records are explicit in the register |
| Preservation conditions and causal debugging | [Causal verification](causal-verification-extensions.md) | [Causal sources](sources-causal-verification.json) |
| Context, memory and compute budgets | [Budget/context extensions](budget-and-context-extensions.md) | [Budget/context sources](sources-budget-context.json) |
| Gemma, serving constraints and direct competition prior art | [Gemma review](gemma-and-competition-prior-art.md) | [Gemma sources](sources-gemma.json) |
| Self-induced failures and recovery | [Recovery review](recovery-research-2026-10-22.md) | [Recovery sources](sources-recovery-2026-10-22.json) |
| Local ML/DL reference notes | [Local note synthesis](local-notes-synthesis.md) | [Local PDF inventory](local-notes-manifest.json); originals remain private |

## Rebuild the index

Run from the repository root:

```text
python -m scripts.build_source_register
python -m scripts.build_source_register --check
```

The script combines exact URLs from the five source ledgers and the original
reviews. It retains queries, reading scopes and evidence notes, and records
canonical JSON hashes for the ledger inputs. Rebuilding makes no web requests.

For the final paper, check author/title/version metadata and cite the sources
supporting its actual claims, including close prior art and negative results.
The research files are separate from the runtime agent ZIP. Because this GitHub
repository is private, reviewers will need an accessible copy through the
competition's permitted review channel.
