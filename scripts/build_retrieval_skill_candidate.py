"""Stage an optional SDK skill without changing the measured concise baseline."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'experiments/thinking-budget-pair-v1/thinking_512'
TARGET = ROOT/'experiments/retrieval-skill-v1'
SKILL = '''---
name: bounded-repo-context
description: Locate current repository source, definitions and text references when issue identifiers need context. Use for initial localization or a stalled narrow search.
---

Use `run_skill_script` with `skill_name="bounded-repo-context"`,
`file_path="scripts/retrieve_context.py"` and an `args` list:
`["--root", "/absolute/repository/root", "--query", "issue identifiers", "--top-k", "6"]`.

Pass the observed absolute Git repository root. Skill scripts run from a temporary
directory, so `.` is not the target repository. Get the root with `run_command`
and `git rev-parse --show-toplevel` if it is not already known.

Use identifiers or a concise issue description; do not pass patches, test labels
or grading metadata. Read candidate source and its relevant caller before editing.
Scores are lexical hints, not evidence that a file needs changing. Check truncation
and incomplete-scan flags. If results are unhelpful, use one narrower query or the
ordinary repository tools; avoid repeated broad retrieval. Reread after edits;
hashes describe only the bytes read during that call. The helper changes no files.
'''
APPENDIX = '''
An optional bounded-repo-context skill can locate source, definitions and text
references from issue identifiers. Use it when it can replace multiple exploratory
reads. Treat results as candidates and verify the source before editing. Keep the
same task budget and preserve time to edit, test and submit.
'''


def build(target=TARGET):
    target = Path(target)
    actor = target/'actor'
    skill = actor/'skills/bounded-repo-context'
    (skill/'scripts').mkdir(parents=True,exist_ok=True)
    baseline = json.loads((BASE/'agent.yaml').read_text())
    if baseline.get('skills'):
        raise ValueError('Expected a skill-free baseline')
    candidate = {**baseline, 'skills':['skills/bounded-repo-context'],
                 'instruction':baseline['instruction']+APPENDIX}
    (actor/'agent.yaml').write_text(json.dumps(candidate,indent=2)+'\n')
    (actor/'eval_config.yaml').write_bytes((BASE/'eval_config.yaml').read_bytes())
    (skill/'SKILL.md').write_text(SKILL)
    (skill/'scripts/retrieve_context.py').write_bytes((ROOT/'agent_tools/retrieve_context.py').read_bytes())
    files = sorted(p for p in actor.rglob('*') if p.is_file())
    protocol = {'status':'staged_not_full_sdk_validated_not_promoted',
                'baseline':'thinking-budget-pair-v1/thinking_512',
                'changed_factor':'Optional retrieval skill access and a short usage appendix.',
                'unchanged':'Base instruction, tools, model, generation settings and evaluation caps.',
                'cpu_evidence':'results/snapshot-retrieval-completed-2026-10-26.json',
                'files':{str(p.relative_to(actor)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                'excluded':'Offline evaluator, labels, task manifest, gold/test patches, research and run records.',
                'next_gates':['Official SDK script-wrapper fixture smoke, including temporary cwd.',
                              'Full pinned SDK compile and sandbox execution.',
                              'Paired repair comparison in the same complete time envelope.'],
                'promotion':'No promotion or leaderboard submission based on localization metrics.'}
    (target/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    return protocol


if __name__ == '__main__':
    print(json.dumps(build(),indent=2))
