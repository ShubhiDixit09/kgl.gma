import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_terminal_submit_candidate import APPENDIX, BASE, build


class TerminalSubmitCandidateTest(unittest.TestCase):
    def test_only_instruction_changes_from_frozen_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            candidate = build(Path(tmp))
            baseline = json.loads((BASE / 'agent.yaml').read_text())
            self.assertEqual(candidate['instruction'], baseline['instruction'] + APPENDIX)
            self.assertEqual({k: v for k, v in candidate.items() if k != 'instruction'},
                             {k: v for k, v in baseline.items() if k != 'instruction'})
            self.assertEqual((Path(tmp) / 'eval_config.yaml').read_bytes(),
                             (BASE / 'eval_config.yaml').read_bytes())


if __name__ == '__main__':
    unittest.main()
