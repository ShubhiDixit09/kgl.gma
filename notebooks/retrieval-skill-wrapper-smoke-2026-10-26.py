"""Private CPU fixture smoke. No model, scorer, or competition task content."""
import ast
import hashlib
import json
import logging
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import zipfile
HELPER = '"""Read-only, bounded lexical retrieval over the current tracked repository.\n\nNo model, index service, task labels, history, imports, or execution of repository\ncode. Scores are retrieval heuristics, not probabilities of the correct fix.\n"""\nimport argparse\nimport ast\nfrom collections import Counter\nimport hashlib\nimport json\nimport math\nfrom pathlib import Path\nimport re\nimport subprocess\nimport time\n\nEXTENSIONS = {\'.py\', \'.js\', \'.jsx\', \'.ts\', \'.tsx\', \'.java\', \'.cpp\', \'.cc\', \'.h\', \'.rs\', \'.go\'}\nSKIP_PARTS = {\'node_modules\', \'vendor\', \'dist\', \'build\', \'__pycache__\', \'.venv\', \'venv\'}\nSTOP = set(\'the a an is are was were be to of in on for with and or not it this that from by as at issue error fix expected actual return returns should when using\'.split())\nIDENTIFIER = re.compile(r\'[A-Za-z_][A-Za-z_0-9]*\')\n\n\ndef terms(text):\n    return [s.lower() for s in IDENTIFIER.findall(text) if len(s) > 1 and s.lower() not in STOP]\n\n\ndef symbols(source):\n    """Parse source without importing it; preserve nested/async definition names."""\n    try:\n        tree = ast.parse(source)\n    except (SyntaxError, ValueError, RecursionError):\n        return [], \'parse_error\'\n    found = []\n    def visit(node, prefix=\'\'):\n        for child in ast.iter_child_nodes(node):\n            if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):\n                qualified = prefix + child.name\n                found.append({\'name\': qualified, \'line\': child.lineno,\n                              \'end_line\': child.end_lineno,\n                              \'kind\': \'class\' if isinstance(child, ast.ClassDef) else \'function\'})\n                visit(child, qualified + \'.\')\n            else:\n                visit(child, prefix)\n    visit(tree)\n    return found, \'parsed\'\n\n\ndef retrieve(root, query, *, top_k=6, max_output_chars=16000, max_files=5000,\n             max_total_bytes=32*1024**2, max_file_bytes=512*1024, ranking="lexical"):\n    if ranking not in (\'lexical\', \'plain\'):\n        raise ValueError(\'Unknown ranking method\')\n    if not isinstance(query, str) or not 1 <= len(query) <= 20000:\n        raise ValueError(\'query must contain 1..20000 characters\')\n    if not 1 <= top_k <= 20 or not 2000 <= max_output_chars <= 64000:\n        raise ValueError(\'top_k must be 1..20 and output limit 2000..64000\')\n    if min(max_files, max_total_bytes, max_file_bytes) < 1:\n        raise ValueError(\'Scan budgets must be positive\')\n    all_tokens = sorted(set(terms(query)))\n    tokens = all_tokens[:64]\n    if not tokens:\n        raise ValueError(\'Query needs at least one non-stop identifier\')\n    root = Path(root).resolve(strict=True)\n    started = time.monotonic()\n    listing = subprocess.run([\'git\', \'-C\', str(root), \'ls-files\', \'-z\', \'--cached\'],\n                             capture_output=True, check=True, timeout=10).stdout\n    # Refuse subdirectories: git paths must be relative to the declared root.\n    prefix = subprocess.run([\'git\', \'-C\', str(root), \'rev-parse\', \'--show-prefix\'],\n                            capture_output=True, check=True, timeout=10).stdout.strip()\n    if prefix:\n        raise ValueError(\'root must be the repository top level\')\n    docs, skipped = [], Counter()\n    total = considered = 0\n    incomplete = False\n    for name in sorted(set(listing.decode(\'utf-8\', errors=\'strict\').split(\'\\0\')) - {\'\'}):\n        rel = Path(name)\n        if rel.is_absolute() or \'..\' in rel.parts or rel.suffix not in EXTENSIONS or set(rel.parts) & SKIP_PARTS:\n            continue\n        if considered >= max_files:\n            incomplete = True; break\n        considered += 1\n        path = root / rel\n        # Resolve all ancestors to exclude symlinked directories as well as files.\n        if any(p.is_symlink() for p in [path, *list(path.parents)[:len(rel.parts)-1]]):\n            skipped[\'symlink\'] += 1; continue\n        try:\n            size = path.stat().st_size\n            if size > max_file_bytes:\n                skipped[\'oversize\'] += 1; continue\n            if total + size > max_total_bytes:\n                incomplete = True; break\n            with path.open(\'rb\') as stream:\n                raw = stream.read(max_file_bytes + 1)\n            if len(raw) > max_file_bytes:\n                skipped[\'oversize\'] += 1; continue\n            if total + len(raw) > max_total_bytes:\n                incomplete = True; break\n            total += len(raw)\n            source = raw.decode(\'utf-8\')\n            if \'\\0\' in source:\n                skipped[\'binary\'] += 1; continue\n        except (OSError, UnicodeError):\n            skipped[\'unreadable\'] += 1; continue\n        counts = Counter(terms(source))\n        path_terms = set(terms(name.replace(\'/\', \' \')))\n        docs.append((name, source, raw, counts, path_terms))\n    df = Counter(t for _, _, _, counts, path_tokens in docs for t in tokens if t in counts or t in path_tokens)\n    scored = []\n    for name, source, raw, counts, path_tokens in docs:\n        score = sum(math.log(1 + (len(docs)+1)/(df[t]+1)) *\n                    ((1 + math.log(counts[t])) if counts[t] else 0) +\n                    (3 if t in path_tokens else 0) for t in tokens)\n        if ranking == \'plain\' and score > 0:\n            score = 1.0\n        if score > 0:\n            scored.append((score, name, source, raw))\n    scored.sort(key=lambda x: (-x[0], x[1]))\n    report = {\'schema_version\': 1, \'scope\': \'current_tracked_files_only\', \'ranking\': ranking,\n              \'scan\': {\'files_considered\': considered, \'files_read\': len(docs), \'bytes_read\': total,\n                       \'incomplete\': incomplete, \'skipped\': dict(skipped)},\n              \'results\': [], \'results_truncated\': False,\n              \'query_terms_truncated\': len(all_tokens) > 64,\n              \'limits\': \'Lexical candidates only. Calls are text matches, not a resolved call graph. File hashes identify bytes read; concurrent workspace edits require a fresh query.\'}\n    for score, name, source, raw in scored[:top_k]:\n        lines = source.splitlines()\n        matches = [i for i, line in enumerate(lines, 1) if set(terms(line)) & set(tokens)]\n        definitions, status = symbols(source) if Path(name).suffix == \'.py\' else ([], \'not_python\')\n        relevant = [d for d in definitions if set(terms(d[\'name\'])) & set(tokens)]\n        centers = list(dict.fromkeys([d[\'line\'] for d in relevant] + matches))[:3]\n        intervals = sorted((max(1, center-3), min(len(lines), center+6)) for center in centers)\n        merged = []\n        for start, end in intervals:\n            if merged and start <= merged[-1][1] + 1:\n                merged[-1] = (merged[-1][0], max(end, merged[-1][1]))\n            else:\n                merged.append((start, end))\n        windows = []\n        for start, end in merged:\n            windows.append({\'start_line\': start, \'end_line\': end,\n                            \'content\': \'\\n\'.join(line[:240] for line in lines[start-1:end]),\n                            \'lines_clipped\': any(len(line)>240 for line in lines[start-1:end])})\n        result = {\'path\': name, \'score\': round(score, 3),\n                  \'sha256\': hashlib.sha256(raw).hexdigest(), \'line_count\': len(lines),\n                  \'matched_terms\': [t for t in tokens if t in set(terms(source)) or t in set(terms(name))],\n                  \'symbol_status\': status, \'definitions\': relevant[:8],\n                  \'match_lines\': matches[:12], \'more_matches\': len(matches)>12, \'windows\': windows}\n        report[\'results\'].append(result)\n        if len(json.dumps(report, ensure_ascii=True)) > max_output_chars - 120:\n            report[\'results\'].pop(); report[\'results_truncated\'] = True; break\n    if len(scored) > len(report[\'results\']):\n        report[\'results_truncated\'] = True\n    report[\'elapsed_seconds\'] = round(time.monotonic()-started, 4)\n    return report\n\n\ndef main():\n    p = argparse.ArgumentParser(description=__doc__)\n    p.add_argument(\'--root\', required=True); p.add_argument(\'--query\', required=True)\n    p.add_argument(\'--top-k\', type=int, default=6)\n    p.add_argument(\'--max-output-chars\', type=int, default=16000)\n    args = p.parse_args()\n    print(json.dumps(retrieve(args.root, args.query, top_k=args.top_k,\n                              max_output_chars=args.max_output_chars), ensure_ascii=True))\n\n\nif __name__ == \'__main__\':\n    main()\n'

expected_sdk_sha='fa3267855239bf6951ddbd40671b5385c6f60962ee4fbd5b9ac04b51c53a9fc6'
wheels=sorted(Path('/kaggle/input').rglob('google_adk-1.36.1-py3-none-any.whl'))
if not wheels: raise FileNotFoundError('Pinned Google ADK wheel is not attached')
with zipfile.ZipFile(wheels[0]) as archive:
    sdk_source=archive.read('google/adk/tools/skill_toolset.py').decode('utf-8')
if hashlib.sha256(sdk_source.encode()).hexdigest()!=expected_sdk_sha:
    raise ValueError('Pinned SDK source changed')
tree=ast.parse(sdk_source)
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_SkillScriptCodeExecutor')
method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_build_wrapper_code')
body_before=ast.dump(ast.Module(body=method.body,type_ignores=[]))
for arg in [*method.args.posonlyargs,*method.args.args,*method.args.kwonlyargs]: arg.annotation=None
method.returns=None
method.decorator_list=[]
isolated=ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[]))
scope={'_MAX_SKILL_PAYLOAD_BYTES':50*1024**2,'logger':logging.getLogger('wrapper-smoke')}
exec(compile(isolated,'<pinned-sdk-wrapper-generator>','exec'),scope)
assert body_before==ast.dump(ast.Module(body=method.body,type_ignores=[]))
class Resources:
    def list_references(self): return []
    def list_assets(self): return []
    def list_scripts(self): return ['retrieve_context.py']
    def get_script(self,name):
        assert name=='retrieve_context.py'
        return SimpleNamespace(src=HELPER)
skill=SimpleNamespace(name='bounded-repo-context',resources=Resources())
with tempfile.TemporaryDirectory(prefix='gemma-sdk-wrapper-fixture-') as folder:
    root=Path(folder); repo=root/'target'; repo.mkdir()
    fixture=repo/'source.py'; fixture.write_text('def needle_symbol(): return 1\n')
    before=hashlib.sha256(fixture.read_bytes()).hexdigest()
    subprocess.run(['git','init','-q',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'add','.'],check=True)
    cases=[]
    for declared_root in (str(repo),'.'):
        wrapper=scope['_build_wrapper_code'](None,skill,'scripts/retrieve_context.py',
                    ['--root',declared_root,'--query','needle_symbol','--top-k','6'],None,None)
        result=subprocess.run([sys.executable,'-c',wrapper],cwd=root,capture_output=True,text=True,timeout=30)
        found=[]
        if result.returncode==0:
            found=[r['path'] for r in json.loads(result.stdout)['results']]
        cases.append({'absolute_root':declared_root!='.','exit_code':result.returncode,
                      'fixture_found':found==['source.py']})
    assert cases[0]['fixture_found'] and cases[0]['exit_code']==0
    assert cases[1]['exit_code']!=0
    assert hashlib.sha256(fixture.read_bytes()).hexdigest()==before
    report={'status':'passed','scope':'Isolated official wrapper-generator fixture test, not full SDK compilation or production sandbox execution.',
            'sdk_source_sha256':expected_sdk_sha,'helper_sha256':hashlib.sha256(HELPER.encode()).hexdigest(),
            'generator_body_unchanged':True,'signature_annotations_removed_only':True,
            'repository_source_unchanged':True,'cases':cases,'model_runs':0}
    Path('/kaggle/working/retrieval-skill-wrapper-smoke.json').write_text(json.dumps(report,indent=2)+'\n')
    print('RETRIEVAL_SKILL_WRAPPER_COMPLETE',json.dumps(report),flush=True)
