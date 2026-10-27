# Training data: card inspection and a metadata gate

This is a data-feasibility audit, not model training or a measured repair gain.
The Hugging Face connector's dataset-search operation was unavailable; the
following original dataset cards were read through public web retrieval instead.
No trajectory shards, repository code or model weights were downloaded.

| Dataset | Card evidence | Required work before use |
|---|---|---|
| [SWE-bench/SWE-smith-trajectories](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/blob/main/README.md) | MIT card metadata; `messages`, `instance_id`, `resolved`, model, trajectory ID and patch fields. Tool, XML and ticks splits are listed. Card narrative mentions 5,017 training trajectories, while its split metadata lists substantially more rows. README commit displayed as `08e109b`. | Resolve a full immutable revision, audit actual split overlap and distinct issues, obtain explicit repository/license mapping. Do not treat serialized formats or multiple trajectories as independent issues. |
| [SWE-Gym/OpenHands-SFT-Trajectories](https://huggingface.co/datasets/SWE-Gym/OpenHands-SFT-Trajectories/blob/main/README.md) | MIT card metadata; 491 examples in `train.success.oss`; exposed schema lists role/content messages. README commit displayed as `4aaa5a4`. | Repository and issue identity are absent from this card's schema. Require an authenticated metadata join; never infer identities from arbitrary message text. A success split name is not a fresh execution pass. |
| [nvidia/SWE-Hero-openhands-trajectories](https://huggingface.co/datasets/nvidia/SWE-Hero-openhands-trajectories/blob/main/README.md) | CC-BY-4.0 dataset card, per-row repository/license fields, structured tool calls, 34,269 trajectories across 11,766 issues according to the card. README commit displayed as `e2e1162`. | Pin full revision, preserve attribution and per-repository terms, establish explicit execution-success metadata and remove development-repository overlap. Multiple trajectories per issue are not independent evaluation evidence. |

These are card claims, not completed asset-level licensing or contamination
audits. Short README commits are observations, not immutable dataset pins. Our
metadata gate requires full 40-character revision identities before accepting a
row. None of these sources has yet passed that gate using real downloaded rows.

## Implemented metadata gate

`scripts/audit_training_manifest.py` consumes explicit metadata only. It requires
dataset ID/revision, repository identity, repository and dataset license metadata,
an explicit success label, instance ID and content digest. It excludes all known
development/confirmation repositories, rejects equal-content copies of excluded
examples, drops ambiguous duplicates spanning repository identities, and retains
at most one trajectory per repository/instance pair for a narrow pilot. It
assigns whole repositories to seeded train/validation partitions. Order does not
change the result. Reports contain scalar counts and provenance, not messages.

Five authored-fixture tests cover overlap, unpinned/unknown metadata, repeated
formats, cross-repository duplicates, copied evaluation content, and stable
repository partitions. This is exact identity/digest filtering, not a semantic
near-duplicate detector. User-supplied manifest claims are not independently
authenticated; historical success is not re-executed. `training_ready` remains
false even when metadata passes.

Before any training: resolve actual pins, audit a bounded real shard, authenticate
metadata, verify source terms and attribution, convert only compatible assistant
tool actions into the exact Gemma/ADK wire format, inspect tokenization, preserve
repository disjointness and run an exact-model adapter/no-adapter contrast.
External teacher calls are not part of submitted inference. No training job or
paid remote compute was started here.
