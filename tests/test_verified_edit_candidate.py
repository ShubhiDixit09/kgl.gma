import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.build_verified_edit_candidate import APPENDIX, BASE, build


class VerifiedEditCandidateTest(unittest.TestCase):
    def test_minimal_package_and_actual_cli_read_edit_cycle(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);protocol=build(root/'candidate');actor=root/'candidate/actor'
            self.assertEqual(len(protocol['files']),4)
            config=json.loads((actor/'agent.yaml').read_text());base=json.loads((BASE/'agent.yaml').read_text())
            self.assertEqual(config['instruction'],base['instruction']+APPENDIX)
            self.assertEqual({k:v for k,v in config.items() if k not in ('instruction','skills')},
                             {k:v for k,v in base.items() if k!='instruction'})
            self.assertEqual((actor/'eval_config.yaml').read_bytes(),(BASE/'eval_config.yaml').read_bytes())
            repo=root/'target';repo.mkdir();(repo/'source.py').write_text('answer = 1\n')
            subprocess.run(['git','init','-q',str(repo)],check=True)
            subprocess.run(['git','-C',str(repo),'add','.'],check=True)
            helper=actor/'skills/verified-source-edit/scripts/verified_line_edit.py'
            args=[sys.executable,str(helper),'--root',str(repo),'--path','source.py','--start-line','1','--end-line','1']
            read=subprocess.run(args+['--view'],cwd=root,capture_output=True,text=True,check=True)
            sha=json.loads(read.stdout)['sha256']
            changed=subprocess.run(args+['--expected-sha256',sha,'--new-text','answer = 2\n'],
                                   cwd=root,capture_output=True,text=True,check=True)
            self.assertTrue(json.loads(changed.stdout)['applied'])
            self.assertEqual((repo/'source.py').read_text(),'answer = 2\n')
            missing=subprocess.run([sys.executable,str(helper),'--root',str(root/'missing'),
                                   '--path','source.py','--start-line','1','--end-line','1','--view'],
                                  cwd=root,capture_output=True,text=True)
            self.assertEqual(missing.returncode,2)
            self.assertEqual(json.loads(missing.stdout)['error_code'],'READ_OR_WRITE_ERROR')
