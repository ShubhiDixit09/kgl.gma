import unittest
from scripts.build_verified_kaggle_script import convert


class ScriptExportTest(unittest.TestCase):
    def test_executes_python_not_notebook_json(self):
        nb = {'nbformat': 4, 'cells': [
            {'cell_type': 'code', 'source': s} for s in
            ['DATA=RUN_ROOT=agents=PROTOCOL=EXPOSED=None',
             'async def run_probe(*args):\n    return 42', 'x=1',
             'probe_report=await run_probe(DATA,RUN_ROOT,agents,PROTOCOL,EXPOSED)']]}
        scope = {}; exec(convert(nb), scope)
        self.assertEqual(scope['probe_report'], 42)

    def test_unknown_entrypoint_rejected(self):
        nb = {'nbformat': 4, 'cells': [{'cell_type':'code', 'source':'pass'}]*4}
        with self.assertRaises(ValueError): convert(nb)
