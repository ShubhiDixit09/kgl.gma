"""Stage a separate edit-interface candidate; no retrieval/prompt-policy promotion."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'experiments/thinking-budget-pair-v1/thinking_512'
TARGET=ROOT/'experiments/verified-edit-v1'
APPENDIX='''
An optional verified-source-edit skill reads numbered Python implementation lines
with a source hash, then applies a hash-checked line-range replacement without
recopying an old multiline block. Use it for a precise source edit or a stale/
malformed replacement loop. A rejected or dry-run edit has not changed the file.
Reread after a stale-source rejection; focused tests are still required.
'''
SKILL='''---
name: verified-source-edit
description: Read tracked Python implementation lines and make a verified line-range edit when exact old-string replacements are awkward or stale. Reject no-op, stale-source and invalid-syntax edits.
---

Call `run_skill_script` with `skill_name="verified-source-edit"`,
`file_path="scripts/verified_line_edit.py"`, and a list of `args` strings.

1. Read the exact source range with args `--root`, the observed absolute Git
   repository root, `--path`, the relative Python implementation path,
   `--view`, `--start-line`, the first line, `--end-line`, the last line.
   Bounds are inclusive and 1-indexed; request at most 100 lines. Inspect
   `is_truncated` and obtain the `sha256` from this same read.
2. Replace the intended range with the same root/path, `--expected-sha256`, that
   full file hash, `--start-line`, `--end-line`, and `--new-text`, the replacement.
   Pass numeric argument values as strings. Include indentation and line breaks.
   `--dry-run` checks a candidate but does not apply it.
3. Confirm `applied=true` and distinct before/after hashes before claiming an
   edit occurred. `NO_CHANGE`, `STALE_SOURCE` or `INVALID_SYNTAX` means no edit.
   Reread and reconsider; never blindly resend rejected arguments. Test behavior
   with existing focused tests and inspect the final diff before submission.

This helper edits only existing tracked Python implementation files. It excludes
tests, grading assets, symlinks and vendor trees. Python parsing checks syntax,
not correctness. Do not loosen tests or guess an edit just to produce a patch.
Skill execution starts in a temporary directory; `.` is not the target root.
'''


def build(target=TARGET):
    target=Path(target);actor=target/'actor';skill=actor/'skills/verified-source-edit'
    (skill/'scripts').mkdir(parents=True,exist_ok=True)
    base=json.loads((BASE/'agent.yaml').read_text())
    if base.get('skills'):raise ValueError('Expected skill-free control')
    config={**base,'instruction':base['instruction']+APPENDIX,'skills':['skills/verified-source-edit']}
    (actor/'agent.yaml').write_text(json.dumps(config,indent=2)+'\n')
    (actor/'eval_config.yaml').write_bytes((BASE/'eval_config.yaml').read_bytes())
    (skill/'SKILL.md').write_text(SKILL)
    (skill/'scripts/verified_line_edit.py').write_bytes((ROOT/'agent_tools/verified_line_edit.py').read_bytes())
    protocol={'status':'staged_not_sdk_validated_not_measured_not_promoted',
              'factor':'Optional verified line-edit skill and short usage appendix; no retrieval skill.',
              'source':'Independent implementation informed by public failure reports; no copied implementation.',
              'scope':'Python implementation editing only; not a general editor or proof of behavioral correctness.',
              'baseline':'thinking-budget-pair-v1/thinking_512',
              'files':{str(p.relative_to(actor)):hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(actor.rglob('*')) if p.is_file()},
              'gates':['Packaged CLI fixtures','Pinned SDK compile and executor fixture',
                       'Separate paired repair comparison with unchanged complete runtime envelope'],
              'next':'Measure stale/no-op rejections, successful source mutations, repetition, resolution and total time.'}
    (target/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    return protocol


if __name__=='__main__':print(json.dumps(build(),indent=2))
