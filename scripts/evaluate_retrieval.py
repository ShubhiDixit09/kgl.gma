"""Offline file-localization evaluation; labels never enter the retriever.

Input: JSON list of {repo_root, query, expected_paths}. Source-file labels may
come from offline developer-patch analysis. Never package this input with actors.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import statistics

from agent_tools.retrieve_context import retrieve


def evaluate(cases, *, top_k=6):
    if not isinstance(cases, list) or not cases:
        raise ValueError('Expected nonempty case list')
    rows=[]
    for case in cases:
        if set(case) != {'repo_root','query','expected_paths'}:
            raise ValueError('Case fields changed')
        expected=case['expected_paths']
        if (not isinstance(expected,list) or not expected
                or any(not isinstance(name,str) for name in expected)
                or len(set(expected)) != len(expected)):
            raise ValueError('Expected distinct nonempty source paths')
        for name in expected:
            if not isinstance(name,str) or not name or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or '\\' in name:
                raise ValueError('Labels must be relative POSIX paths')
        # The only inputs to the retrieval tool are root, query, and a fixed k.
        report=retrieve(case['repo_root'],case['query'],top_k=top_k)
        found={r['path'] for r in report['results']}
        rows.append({'expected_files':len(expected),'retrieved_files':len(found),
                     'hits':len(found & set(expected)),
                     'recall':len(found & set(expected))/len(expected),
                     'all_expected_retrieved':set(expected)<=found,
                     'any_expected_retrieved':bool(found & set(expected)),
                     'scan_incomplete':report['scan']['incomplete'],
                     'output_chars':len(json.dumps(report,ensure_ascii=True)),
                     'elapsed_seconds':report['elapsed_seconds']})
    return {'scope':'Offline file localization only, not repair or leaderboard score.',
            'top_k':top_k,'cases':len(rows),
            'macro_file_recall':statistics.mean(r['recall'] for r in rows),
            'all_files_hit_rate':statistics.mean(r['all_expected_retrieved'] for r in rows),
            'any_file_hit_rate':statistics.mean(r['any_expected_retrieved'] for r in rows),
            'incomplete_scans':sum(r['scan_incomplete'] for r in rows),
            'mean_elapsed_seconds':statistics.mean(r['elapsed_seconds'] for r in rows),
            'rows':rows}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cases');p.add_argument('--top-k',type=int,default=6)
    args=p.parse_args();print(json.dumps(evaluate(json.loads(Path(args.cases).read_text()),top_k=args.top_k),indent=2))
