import hashlib
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

from agent_tools.verified_line_edit import EditRejected, edit, view


class VerifiedEditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);subprocess.run(['git','init','-q',str(self.root)],check=True)
        self.file=self.root/'source.py';self.file.write_text('def value():\n    return 1\n\nanswer = value()\n')
        self.file.chmod(0o755)
        subprocess.run(['git','-C',str(self.root),'add','.'],check=True)
        self.original=self.file.read_bytes();self.sha=hashlib.sha256(self.original).hexdigest()

    def test_edit_changes_bytes_preserves_mode_and_rejects_stale_second_edit(self):
        result=edit(self.root,'source.py',self.sha,2,2,'    return 2')
        self.assertTrue(result['applied']);self.assertTrue(result['changed'])
        self.assertEqual(self.file.read_text(),'def value():\n    return 2\n\nanswer = value()\n')
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode),0o755)
        with self.assertRaises(EditRejected) as error:edit(self.root,'source.py',self.sha,2,2,'    return 3')
        self.assertEqual(error.exception.code,'STALE_SOURCE')
        self.assertFalse(list(self.root.glob('.verified-edit-*')))

    def test_noop_and_syntax_error_leave_source_unchanged(self):
        for replacement,code in [('    return 1\n','NO_CHANGE'),('    return (\n','INVALID_SYNTAX')]:
            with self.assertRaises(EditRejected) as error:edit(self.root,'source.py',self.sha,2,2,replacement)
            self.assertEqual(error.exception.code,code)
            self.assertEqual(self.file.read_bytes(),self.original)

    def test_dry_run_reports_hash_without_changing_source(self):
        result=edit(self.root,'source.py',self.sha,2,2,'    return 9\n',dry_run=True)
        self.assertFalse(result['applied']);self.assertNotEqual(result['before_sha256'],result['after_sha256'])
        self.assertEqual(self.file.read_bytes(),self.original)

    def test_untracked_test_symlink_and_traversal_paths_rejected(self):
        (self.root/'untracked.py').write_text('value=1\n')
        (self.root/'link.py').symlink_to(self.file)
        subprocess.run(['git','-C',str(self.root),'add','link.py'],check=True)
        for path,code in [('untracked.py','UNTRACKED'),('tests/check.py','OUT_OF_SCOPE'),
                          ('grading/run.py','OUT_OF_SCOPE'),('.github/workflow.py','OUT_OF_SCOPE'),
                          ('link.py','SYMLINK'),('../escape.py','INVALID_PATH')]:
            with self.assertRaises(EditRejected) as error:edit(self.root,path,self.sha,1,1,'value=2\n')
            self.assertEqual(error.exception.code,code)

    def test_bad_range_and_hash_rejected(self):
        for sha,start,end,code in [('x',1,1,'INVALID_HASH'),(self.sha,0,2,'LINE_RANGE'),
                                 (self.sha,1,99,'LINE_RANGE')]:
            with self.assertRaises(EditRejected) as error:edit(self.root,'source.py',sha,start,end,'x=1\n')
            self.assertEqual(error.exception.code,code)

    def test_view_returns_bound_lines_and_hash_from_same_read(self):
        result=view(self.root,'source.py',1,2)
        self.assertEqual(result['sha256'],self.sha)
        self.assertEqual(result['lines'],[{'line':1,'text':'def value():'},{'line':2,'text':'    return 1'}])
        self.assertFalse(result['is_truncated']);self.assertFalse(result['applied'])
        self.file.write_text('long_text = '+repr('x'*5000)+'\n')
        result=view(self.root,'source.py',1,1)
        self.assertTrue(result['is_truncated'])
        self.assertEqual(len(result['lines'][0]['text']),2000)
        self.file.write_text(('text = '+repr('\\'*4000)+'\n')*10)
        report=view(self.root,'source.py',1,10)
        self.assertTrue(report['is_truncated'])
        self.assertLessEqual(len(json.dumps(report,ensure_ascii=False)),12000)
