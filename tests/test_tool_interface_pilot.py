import unittest

from scripts.build_pilot import measured_config
from scripts.build_tool_interface_pilot import agent_config, MODEL, TOOLS


class ToolInterfacePilotTests(unittest.TestCase):
    def test_tools_only_changes_only_the_declared_tools(self):
        baseline = measured_config(MODEL)
        candidate = agent_config('tools_only')
        self.assertEqual(candidate['tools'], TOOLS)
        candidate['tools'] = baseline['tools']
        self.assertEqual(candidate, baseline)

    def test_guided_arm_changes_only_the_edit_rules(self):
        tools_only = agent_config('tools_only')
        guided = agent_config('guided_edits')
        self.assertIn('use edit_file', guided['instruction'])
        self.assertIn('python3 -m py_compile', guided['instruction'])
        self.assertNotIn('broad line-number sed replacements', guided['instruction'])
        guided['instruction'] = tools_only['instruction']
        self.assertEqual(guided, tools_only)


if __name__ == '__main__':
    unittest.main()
