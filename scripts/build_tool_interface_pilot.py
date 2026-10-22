"""Build two diagnostic 12B agents that differ in how they use edit tools."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from scripts.build_pilot import measured_config
from scripts.preflight_archive import check_archive


ROOT = Path(__file__).resolve().parents[1]
MODEL = 'gemma-4-12b-it-qat-w4a16-ct'
TOOLS = ['run_command', 'read_file', 'edit_file', 'get_status', 'submit_patch']
OLD_EDIT_RULE = (
    '- Never edit source with broad line-number sed replacements or shell heredocs. '
    'Use short, targeted Python -c or Perl substitutions only after re-reading the exact target block.\n'
)
NEW_EDIT_RULE = (
    '- Read the exact target block with read_file. For product source edits, use edit_file '
    'with a unique old_string copied from that block; do not use sed or shell heredocs '
    'to edit source. If an edit fails, inspect the error and reread the block.\n'
)
OLD_CHECK_RULE = '- After every edit, inspect git diff immediately and revert accidental surrounding changes manually.\n'
NEW_CHECK_RULE = (
    '- After every edit, inspect git diff immediately; for edited Python files run '
    'python3 -m py_compile on those files before broader tests. Revert accidental changes.\n'
)


def agent_config(variant):
    if variant not in ('tools_only', 'guided_edits'):
        raise ValueError(variant)
    config = measured_config(MODEL)
    config['tools'] = TOOLS.copy()
    if variant == 'guided_edits':
        instruction = config['instruction']
        if instruction.count(OLD_EDIT_RULE) != 1 or instruction.count(OLD_CHECK_RULE) != 1:
            raise ValueError('Measured prompt changed; recheck the proposed edit policy')
        config['instruction'] = instruction.replace(OLD_EDIT_RULE, NEW_EDIT_RULE).replace(
            OLD_CHECK_RULE, NEW_CHECK_RULE)
    return config


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    budgets = {'evaluation': {'timeout_seconds': 90, 'max_tool_calls': 40,
                              'max_time_minutes': 5, 'max_turns': 60}}
    identities = {}
    for variant in ('tools_only', 'guided_edits'):
        folder = output / variant
        folder.mkdir()
        files = {'agent.yaml': agent_config(variant), 'eval_config.yaml': budgets}
        for filename, content in files.items():
            (folder / filename).write_bytes(json.dumps(content, indent=2).encode('utf-8'))
        identities[variant] = hashlib.sha256((folder / 'agent.yaml').read_bytes()).hexdigest()
        archive = output / f'{variant}.zip'
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(folder.iterdir()):
                bundle.write(path, arcname=path.name)
        check = check_archive(archive)
        if check['errors']:
            raise ValueError(check)
    return identities


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2))
