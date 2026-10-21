# Research evidence for reviewers

This project studies repository repair with an allowed Gemma 4 model under the
competition's execution constraints. Our research supports explicit experimental
choices and limitations. Citation volume is not evidence that a method is novel
or that our agent performs well.

## Suggested reading route

| Reviewer question | Evidence to inspect |
|---|---|
| What is the current research question? | [Recovery research and proposed controls](recovery-research-2026-10-22.md) |
| What supports each design choice? | [Claim-to-evidence map](claim-evidence-map.md) |
| Which papers and official resources were consulted? | [Bibliography and reading-depth index](bibliography.md) |
| What was discovered, blocked, or only partially read? | [Complete URL register](source-register.json) and its preserved original records |
| What did this project actually measure? | [Official smoke results](../results/official-smoke-2026-10-21.json), [notebook archive](../notebooks/README.md), and [exact configurations](../experiments/measured-smoke-2026-10-21/manifest.json) |
| How will the next comparison avoid changing its baseline? | [Frozen six-task suite](../experiments/frozen-suite-v2.json), [configuration bindings](../experiments/frozen-suite-v2-bindings.json), and [experiment protocol](../docs/experiment-protocol.md) |
| Which mechanism remains a proposal? | [Workspace/claim-recovery factorial design](../experiments/recovery-factorial-v1.json), explicitly marked unexecuted |
| What is executable in the new recovery work? | [Support bookkeeping instrument](../docs/support-ledger.md) and [CPU notebook](../notebooks/recovery-ledger-lab-2026-10-22.ipynb); constructed checks only, no model intervention or gain |

## Evidence boundaries

**Prior work:** reported results belong to their authors and retain their original
models, datasets and budgets. Our reviews distinguish what a paper found, what it
assumes, what remains unresolved, and why the finding may fail to transfer to
Gemma. Reading selected methods/results sections is not an independent reproduction.

**Our measurements:** three adaptive development runs on the same public training
task establish that the official 12B stack ran and produced different outcomes
under different policies. They do not establish a held-out improvement. The saved
notebook contains failed setup cells and is an archive, not a clean Run All workflow.
Its missing standalone filesystem artifacts and the submission/timeout ambiguity
are disclosed in the associated notes.

**Our hypotheses:** combining workspace restoration with retraction of claims
supported by discarded states remains untested. Rollback, state-bound evidence,
dependency-guided memory repair, incumbent retention and differential validation
have substantial prior art. The reviews identify that overlap explicitly.

**Reading depth:** the bibliography preserves recorded scopes rather than assigning
every source a "read" label. The complete register also retains irrelevant search
hits, abstracts, retrieval failures and browser-verification pages. A citation that
appears in a synthesis without a structured reading record is labeled accordingly.
PDF/HTML aliases and source versions remain separate URLs; counts are not paper counts.

## Research workstreams and preserved ledgers

| Workstream | Synthesis | Original source ledger |
|---|---|---|
| Repository agents, localization, training and scaling | [Agent literature](agent-literature.md) | [Agent sources](sources-agents.json) |
| Verification quality, test selection and allocation | [Verification literature](verification-literature.md) | Citations in the synthesis; missing structured depth records are explicit in the register |
| Preservation conditions and causal debugging | [Causal verification](causal-verification-extensions.md) | [Causal sources](sources-causal-verification.json) |
| Context, memory and compute budgets | [Budget/context extensions](budget-and-context-extensions.md) | [Budget/context sources](sources-budget-context.json) |
| Gemma, serving constraints and direct competition prior art | [Gemma review](gemma-and-competition-prior-art.md) | [Gemma sources](sources-gemma.json) |
| Self-induced failures and recovery | [Recovery review](recovery-research-2026-10-22.md) | [Recovery sources](sources-recovery-2026-10-22.json) |
| User-supplied ML/DL starting material | [Local note synthesis](local-notes-synthesis.md) | [Local PDF inventory](local-notes-manifest.json); original private notes are not redistributed |

## Rebuilding and using this pack

Run from the repository root:

```text
python -m scripts.build_source_register
python -m scripts.build_source_register --check
```

The generator merges exact URLs from the five preserved ledgers and external
Markdown citations from the listed original syntheses and competition guide.
Each occurrence retains its ledger, status, queries and available evidence notes.
The canonical JSON digests identify the ledger inputs without depending on Windows
line endings. Rebuilding performs no web requests and does not upgrade reading depth.

This evidence pack is for the research writeup and reproducibility materials. It
is separate from the runtime agent ZIP. The final writeup should cite the sources
that support its actual claims, including relevant negative results and close prior
art, with author/title/version metadata checked for its formal reference list.

The GitHub repository is private. A link alone does not give reviewers access.
Before delivering a paper or reviewer package, provide the cited materials through
the competition's permitted review channel or an authorized accessible copy.
No repository visibility change or competition submission is implied by this index.
