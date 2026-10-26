"""Hash-checked line editing for tracked Python source; no target-code execution."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile


class EditRejected(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code=code


def read_source(root, path):
    rel=PurePosixPath(path)
    if not path or rel.is_absolute() or '..' in rel.parts or '\\' in path or '\0' in path:
        raise EditRejected('INVALID_PATH','Use a relative repository source path.')
    if (rel.suffix!='.py' or set(rel.parts)&{'.git','.github','.gitlab','tests','test','grading','_grading','vendor','node_modules','.venv','venv'}
            or rel.name in {'conftest.py','grader.py','grading.py'} or rel.name.startswith('test_') or rel.name.endswith('_test.py')):
        raise EditRejected('OUT_OF_SCOPE','This helper edits Python implementation files, not tests or grading assets.')
    root=Path(root).resolve(strict=True)
    target=root/str(rel)
    if any(p.is_symlink() for p in [target,*list(target.parents)[:len(rel.parts)-1]]):
        raise EditRejected('SYMLINK','Symlink source paths are excluded.')
    actual_root=subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],
                               capture_output=True,text=True,check=True,timeout=10).stdout.strip()
    if Path(actual_root).resolve()!=root:
        raise EditRejected('INVALID_ROOT','Pass the observed absolute repository top level.')
    tracked=subprocess.run(['git','-C',str(root),'ls-files','--error-unmatch','--',str(rel)],
                           capture_output=True,timeout=10)
    if tracked.returncode:
        raise EditRejected('UNTRACKED','Only existing tracked source files can be edited.')
    with target.open('rb') as stream: before=stream.read(512*1024+1)
    if not before or len(before)>512*1024:
        raise EditRejected('FILE_SIZE','Source must contain 1..524288 bytes.')
    return target,rel,before


def view(root,path,start_line,end_line):
    target,rel,raw=read_source(root,path)
    try:lines=raw.decode('utf-8').splitlines()
    except UnicodeError as exc:raise EditRejected('ENCODING','UTF-8 Python source required.') from exc
    if type(start_line) is not int or type(end_line) is not int or not 1<=start_line<=end_line<=len(lines) or end_line-start_line>=100:
        raise EditRejected('LINE_RANGE','Read 1..100 existing lines using inclusive 1-indexed bounds.')
    shown=[];left=10000;truncated=False
    for number in range(start_line,end_line+1):
        text=lines[number-1]
        bounded=text[:min(2000,left)]
        shown.append({'line':number,'text':bounded})
        truncated=truncated or bounded!=text
        left-=len(bounded)
        if left<=0:
            truncated=truncated or number<end_line;break
    report={'status':'success','path':str(rel),'sha256':hashlib.sha256(raw).hexdigest(),
            'file_lines':len(lines),'lines':shown,'is_truncated':truncated,'applied':False}
    while len(json.dumps(report,ensure_ascii=False))>12000 and report['lines']:
        last=report['lines'][-1]
        if len(last['text'])>50:last['text']=last['text'][:len(last['text'])//2]
        else:report['lines'].pop()
        report['is_truncated']=True
    return report


def edit(root, path, expected_sha256, start_line, end_line, new_text, *, dry_run=False):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r'[0-9a-f]{64}',expected_sha256):
        raise EditRejected('INVALID_HASH','Pass the SHA-256 from a fresh source read.')
    target,rel,before=read_source(root,path)
    before_hash=hashlib.sha256(before).hexdigest()
    if before_hash!=expected_sha256:
        raise EditRejected('STALE_SOURCE','Source changed. Reread and reconsider the edit; do not repeat stale arguments.')
    try: source=before.decode('utf-8')
    except UnicodeError as exc: raise EditRejected('ENCODING','UTF-8 Python source required.') from exc
    lines=source.splitlines(keepends=True)
    if type(start_line) is not int or type(end_line) is not int or not 1<=start_line<=end_line<=len(lines):
        raise EditRejected('LINE_RANGE','Use a valid 1-indexed inclusive line range from the same source read.')
    if not isinstance(new_text,str):raise EditRejected('REPLACEMENT','new_text must be a string.')
    # Retain untouched bytes exactly and prevent accidentally joining the next
    # line when a tool argument omits the replacement's final line separator.
    if end_line<len(lines) and new_text and not new_text.endswith(('\n','\r')):
        new_text+='\r\n' if lines[end_line-1].endswith('\r\n') else '\n'
    after=(''.join(lines[:start_line-1])+new_text+''.join(lines[end_line:])).encode('utf-8')
    if after==before:raise EditRejected('NO_CHANGE','Replacement is byte-identical; no edit was applied.')
    if not after.strip() or len(after)>512*1024:
        raise EditRejected('FILE_SIZE','Result must be nonempty and within the source-size limit.')
    try: ast.parse(after.decode('utf-8'),filename=str(rel))
    except (SyntaxError,ValueError,RecursionError) as exc:
        raise EditRejected('INVALID_SYNTAX','Candidate failed Python parsing; original source was preserved.') from exc
    after_hash=hashlib.sha256(after).hexdigest()
    if not dry_run:
        mode=stat.S_IMODE(target.stat().st_mode)
        temporary=None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.verified-edit-',delete=False) as stream:
                temporary=Path(stream.name)
                stream.write(after);stream.flush();os.fsync(stream.fileno())
                os.fchmod(stream.fileno(),mode)
            # Optimistic stale-write check, then atomic replacement. This is not
            # an OS-level compare-and-swap against concurrent external writers.
            if target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest()!=before_hash:
                raise EditRejected('STALE_SOURCE','Source changed during preparation; original edit was not applied.')
            os.replace(temporary,target)
        finally:
            if temporary is not None:temporary.unlink(missing_ok=True)
    return {'status':'success','path':str(rel),'changed':True,'applied':not dry_run,
            'before_sha256':before_hash,'after_sha256':after_hash,
            'start_line':start_line,'end_line':end_line,'syntax_validated':True,
            'verification':'Python parsing only; focused behavior tests still required.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('root','path'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--expected-sha256');parser.add_argument('--new-text')
    parser.add_argument('--start-line',type=int,required=True);parser.add_argument('--end-line',type=int,required=True)
    parser.add_argument('--dry-run',action='store_true');parser.add_argument('--view',action='store_true')
    args=parser.parse_args()
    try:
        if args.view:
            result=view(args.root,args.path,args.start_line,args.end_line)
        else:
            result=edit(args.root,args.path,args.expected_sha256,args.start_line,args.end_line,args.new_text,dry_run=args.dry_run)
    except EditRejected as exc:
        print(json.dumps({'status':'rejected','error_code':exc.code,'message':str(exc)}))
        return 2
    except (OSError,subprocess.SubprocessError):
        print(json.dumps({'status':'rejected','error_code':'READ_OR_WRITE_ERROR',
                          'message':'Repository/source access failed; inspect the path and permissions before retrying.'}))
        return 2
    print(json.dumps(result,ensure_ascii=False));return 0


if __name__=='__main__':raise SystemExit(main())
