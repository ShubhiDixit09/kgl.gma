"""Repeatable identifier-lookup smoke on this project's code, not bug fixing."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from scripts.evaluate_retrieval import evaluate, compare_methods

ROOT=Path(__file__).resolve().parents[1]
QUERIES=[('summarize_trace','scripts/audit_trace_efficiency.py'),
         ('recover_actor_patches','scripts/run_corrected_calibration.py'),
         ('select_probe_panel','scripts/run_thinking_budget_probe.py'),
         ('summarize_wire_contrast','scripts/probe_thinking_request_mapping.py')]


def run(*, compare=False):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for folder in ('scripts','tests','agent_tools'):
            for path in (ROOT/folder).glob('*.py'):
                target=root/path.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,target)
        subprocess.run(['git','init','-q',str(root)],check=True)
        subprocess.run(['git','-C',str(root),'add','.'],check=True)
        cases=[{'repo_root':str(root),'query':q,'expected_paths':[p]} for q,p in QUERIES]
        # Verify identifiers really occur in the declared fixture files.
        for case in cases:
            if case['query'] not in (root/case['expected_paths'][0]).read_text():
                raise ValueError('Identifier smoke fixture does not bind to current code')
        report=(compare_methods if compare else evaluate)(cases,top_k=6)
        report['scope']='Four explicit identifier lookups in our own source checkout. Easy engineering smoke, not issue localization accuracy, repair rate, or hidden transfer.'
        report['tracked_source_files']=len(list(root.rglob('*.py')))
        return report


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--compare',action='store_true');args=p.parse_args()
    print(json.dumps(run(compare=args.compare),indent=2))
