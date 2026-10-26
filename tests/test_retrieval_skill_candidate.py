import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.build_retrieval_skill_candidate import APPENDIX, BASE, ROOT, build


class RetrievalSkillCandidateTest(unittest.TestCase):
    def test_candidate_is_minimal_and_helper_runs_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); staged=root/'candidate'
            protocol=build(staged); actor=staged/'actor'
            base=json.loads((BASE/'agent.yaml').read_text())
            candidate=json.loads((actor/'agent.yaml').read_text())
            self.assertEqual(candidate['instruction'],base['instruction']+APPENDIX)
            self.assertEqual({k:v for k,v in candidate.items() if k not in ('skills','instruction')},
                             {k:v for k,v in base.items() if k!='instruction'})
            self.assertEqual((actor/'eval_config.yaml').read_bytes(),(BASE/'eval_config.yaml').read_bytes())
            self.assertEqual(set(protocol['files']),{'agent.yaml','eval_config.yaml',
                'skills/bounded-repo-context/SKILL.md','skills/bounded-repo-context/scripts/retrieve_context.py'})
            helper=actor/'skills/bounded-repo-context/scripts/retrieve_context.py'
            self.assertEqual(helper.read_bytes(),(ROOT/'agent_tools/retrieve_context.py').read_bytes())
            repo=root/'repo';repo.mkdir();(repo/'source.py').write_text('def target_symbol(): return 1\n')
            subprocess.run(['git','init','-q',str(repo)],check=True)
            subprocess.run(['git','-C',str(repo),'add','.'],check=True)
            result=subprocess.run([sys.executable,str(helper),'--root',str(repo),'--query','target_symbol'],
                                  cwd=root,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(result.stdout)['results'][0]['path'],'source.py')
