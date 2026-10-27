"""Read-only, bounded lexical retrieval over the current tracked repository.

No model, index service, task labels, history, imports, or execution of repository
code. Scores are retrieval heuristics, not probabilities of the correct fix.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import time

EXTENSIONS = {'.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.cc', '.h', '.rs', '.go'}
SKIP_PARTS = {'node_modules', 'vendor', 'dist', 'build', '__pycache__', '.venv', 'venv'}
STOP = set('the a an is are was were be to of in on for with and or not it this that from by as at issue error fix expected actual return returns should when using'.split())
IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z_0-9]*')


def terms(text):
    return [s.lower() for s in IDENTIFIER.findall(text) if len(s) > 1 and s.lower() not in STOP]


def symbols(source):
    """Parse source without importing it; preserve nested/async definition names."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return [], 'parse_error'
    found = []
    def visit(node, prefix=''):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                qualified = prefix + child.name
                found.append({'name': qualified, 'line': child.lineno,
                              'end_line': child.end_lineno,
                              'kind': 'class' if isinstance(child, ast.ClassDef) else 'function'})
                visit(child, qualified + '.')
            else:
                visit(child, prefix)
    visit(tree)
    return found, 'parsed'


def retrieve(root, query, *, top_k=6, max_output_chars=16000, max_files=5000,
             max_total_bytes=32*1024**2, max_file_bytes=512*1024, ranking="lexical"):
    if ranking not in ('lexical', 'plain'):
        raise ValueError('Unknown ranking method')
    if not isinstance(query, str) or not 1 <= len(query) <= 20000:
        raise ValueError('query must contain 1..20000 characters')
    if not 1 <= top_k <= 20 or not 2000 <= max_output_chars <= 64000:
        raise ValueError('top_k must be 1..20 and output limit 2000..64000')
    if min(max_files, max_total_bytes, max_file_bytes) < 1:
        raise ValueError('Scan budgets must be positive')
    all_tokens = sorted(set(terms(query)))
    tokens = all_tokens[:64]
    if not tokens:
        raise ValueError('Query needs at least one non-stop identifier')
    root = Path(root).resolve(strict=True)
    started = time.monotonic()
    try:
        listing = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--cached'],
                                 capture_output=True, check=True, timeout=10).stdout
    except subprocess.CalledProcessError as exc:
        detail=exc.stderr.decode('utf-8',errors='replace')[-600:] if isinstance(exc.stderr,bytes) else str(exc.stderr or '')[-600:]
        raise ValueError('Tracked source listing failed; verify the observed repository root. '+detail) from exc
    # Refuse subdirectories: git paths must be relative to the declared root.
    prefix = subprocess.run(['git', '-C', str(root), 'rev-parse', '--show-prefix'],
                            capture_output=True, check=True, timeout=10).stdout.strip()
    if prefix:
        raise ValueError('root must be the repository top level')
    docs, skipped = [], Counter()
    total = considered = 0
    incomplete = False
    for name in sorted(set(listing.decode('utf-8', errors='strict').split('\0')) - {''}):
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or rel.suffix not in EXTENSIONS or set(rel.parts) & SKIP_PARTS:
            continue
        if considered >= max_files:
            incomplete = True; break
        considered += 1
        path = root / rel
        # Resolve all ancestors to exclude symlinked directories as well as files.
        if any(p.is_symlink() for p in [path, *list(path.parents)[:len(rel.parts)-1]]):
            skipped['symlink'] += 1; continue
        try:
            size = path.stat().st_size
            if size > max_file_bytes:
                skipped['oversize'] += 1; continue
            if total + size > max_total_bytes:
                incomplete = True; break
            with path.open('rb') as stream:
                raw = stream.read(max_file_bytes + 1)
            if len(raw) > max_file_bytes:
                skipped['oversize'] += 1; continue
            if total + len(raw) > max_total_bytes:
                incomplete = True; break
            total += len(raw)
            source = raw.decode('utf-8')
            if '\0' in source:
                skipped['binary'] += 1; continue
        except (OSError, UnicodeError):
            skipped['unreadable'] += 1; continue
        counts = Counter(terms(source))
        path_terms = set(terms(name.replace('/', ' ')))
        docs.append((name, source, raw, counts, path_terms))
    df = Counter(t for _, _, _, counts, path_tokens in docs for t in tokens if t in counts or t in path_tokens)
    scored = []
    for name, source, raw, counts, path_tokens in docs:
        score = sum(math.log(1 + (len(docs)+1)/(df[t]+1)) *
                    ((1 + math.log(counts[t])) if counts[t] else 0) +
                    (3 if t in path_tokens else 0) for t in tokens)
        if ranking == 'plain' and score > 0:
            score = 1.0
        if score > 0:
            scored.append((score, name, source, raw))
    scored.sort(key=lambda x: (-x[0], x[1]))
    report = {'schema_version': 1, 'scope': 'current_tracked_files_only', 'ranking': ranking,
              'scan': {'files_considered': considered, 'files_read': len(docs), 'bytes_read': total,
                       'incomplete': incomplete, 'skipped': dict(skipped)},
              'results': [], 'results_truncated': False,
              'query_terms_truncated': len(all_tokens) > 64,
              'limits': 'Lexical candidates only. Calls are text matches, not a resolved call graph. File hashes identify bytes read; concurrent workspace edits require a fresh query.'}
    for score, name, source, raw in scored[:top_k]:
        lines = source.splitlines()
        matches = [i for i, line in enumerate(lines, 1) if set(terms(line)) & set(tokens)]
        definitions, status = symbols(source) if Path(name).suffix == '.py' else ([], 'not_python')
        relevant = [d for d in definitions if set(terms(d['name'])) & set(tokens)]
        centers = list(dict.fromkeys([d['line'] for d in relevant] + matches))[:3]
        intervals = sorted((max(1, center-3), min(len(lines), center+6)) for center in centers)
        merged = []
        for start, end in intervals:
            if merged and start <= merged[-1][1] + 1:
                merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
            else:
                merged.append((start, end))
        windows = []
        for start, end in merged:
            windows.append({'start_line': start, 'end_line': end,
                            'content': '\n'.join(line[:240] for line in lines[start-1:end]),
                            'lines_clipped': any(len(line)>240 for line in lines[start-1:end])})
        result = {'path': name, 'score': round(score, 3),
                  'sha256': hashlib.sha256(raw).hexdigest(), 'line_count': len(lines),
                  'matched_terms': [t for t in tokens if t in set(terms(source)) or t in set(terms(name))],
                  'symbol_status': status, 'definitions': relevant[:8],
                  'match_lines': matches[:12], 'more_matches': len(matches)>12, 'windows': windows}
        report['results'].append(result)
        if len(json.dumps(report, ensure_ascii=True)) > max_output_chars - 120:
            report['results'].pop(); report['results_truncated'] = True; break
    if len(scored) > len(report['results']):
        report['results_truncated'] = True
    report['elapsed_seconds'] = round(time.monotonic()-started, 4)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True); p.add_argument('--query', required=True)
    p.add_argument('--top-k', type=int, default=6)
    p.add_argument('--max-output-chars', type=int, default=16000)
    args = p.parse_args()
    print(json.dumps(retrieve(args.root, args.query, top_k=args.top_k,
                              max_output_chars=args.max_output_chars), ensure_ascii=True))


if __name__ == '__main__':
    main()
