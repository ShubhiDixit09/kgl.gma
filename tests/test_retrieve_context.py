import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from agent_tools.retrieve_context import retrieve


class RetrievalTest(unittest.TestCase):
    def test_non_repository_root_reports_git_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'Tracked source listing failed'):
                retrieve(directory,'needle')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git','init','-q', str(self.root)], check=True)

    def put(self, path, text):
        p=self.root/path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        subprocess.run(['git','-C',str(self.root),'add','--',path], check=True)
        return p

    def test_symbol_context_and_caller_test_candidates_without_imports(self):
        self.put('src/pkg/graphemes.py', 'raise RuntimeError("MUST NOT IMPORT")\n\nclass Splitter:\n    async def split_graphemes(self, text):\n        return text.split()\n')
        self.put('tests/test_unicode.py','from pkg.graphemes import Splitter\ndef test_unicode():\n    return Splitter().split_graphemes("abc")\n')
        self.put('src/unrelated.py','def database_connect():\n    return None\n')
        report=retrieve(self.root,'split_graphemes',top_k=3)
        self.assertEqual({r['path'] for r in report['results']}, {'src/pkg/graphemes.py','tests/test_unicode.py'})
        source=next(r for r in report['results'] if r['path'].startswith('src'))
        self.assertEqual(source['definitions'][0]['name'],'Splitter.split_graphemes')
        self.assertEqual(source['definitions'][0]['line'],4)
        self.assertEqual(source['sha256'],hashlib.sha256((self.root/source['path']).read_bytes()).hexdigest())
        self.assertIn('async def split_graphemes', source['windows'][0]['content'])

    def test_syntax_error_and_nonpython_still_searchable(self):
        self.put('broken.py','def broken_target(:\n')
        self.put('client.ts','function broken_target() { return 1; }\n')
        rows=retrieve(self.root,'broken_target')['results']
        self.assertEqual({r['symbol_status'] for r in rows},{'parse_error','not_python'})

    def test_excludes_untracked_history_and_symlinks(self):
        self.put('plain.py','def target_symbol(): pass\n')
        outside=Path(self.tmp.name).parent / (self.root.name+'-secret.py')
        outside.write_text('SECRET target_symbol'); self.addCleanup(outside.unlink)
        (self.root/'link.py').symlink_to(outside)
        subprocess.run(['git','-C',str(self.root),'add','link.py'],check=True)
        (self.root/'untracked.py').write_text('PRIVATE target_symbol')
        encoded=json.dumps(retrieve(self.root,'target_symbol'))
        self.assertNotIn('SECRET',encoded);self.assertNotIn('PRIVATE',encoded)
        self.assertIn('symlink',encoded)

    def test_scan_budget_and_output_clipping_are_explicit(self):
        for i in range(5): self.put(f'file{i}.py','target_symbol = '+repr('x'*500)+'\n')
        report=retrieve(self.root,'target_symbol',max_files=2,max_output_chars=2000,top_k=1)
        self.assertTrue(report['scan']['incomplete'])
        self.assertLessEqual(len(json.dumps(report)),2000)
        self.assertTrue(report['results_truncated'])
        if report['results']: self.assertTrue(report['results'][0]['windows'][0]['lines_clipped'])

    def test_new_content_not_stale_cache_and_stable_order(self):
        self.put('a.py','def target_symbol(): return 1\n')
        self.put('b.py','def target_symbol(): return 1\n')
        first=retrieve(self.root,'target_symbol')
        self.assertEqual([r['path'] for r in first['results']],['a.py','b.py'])
        (self.root/'a.py').write_text('def target_symbol(): return 2\n')
        second=retrieve(self.root,'target_symbol')
        self.assertNotEqual(first['results'][0]['sha256'],second['results'][0]['sha256'])

    def test_paired_plain_control_records_wins_and_losses(self):
        from scripts.evaluate_retrieval import compare_methods
        self.put('a.py', 'value = needle_symbol()\n')
        self.put('src/needle_symbol.py', 'def needle_symbol(): return 1\n')
        cases=[{'repo_root':str(self.root),'query':'needle_symbol','expected_paths':[path]}
               for path in ('src/needle_symbol.py','a.py')]
        report=compare_methods(cases,top_k=1)
        self.assertEqual(report['recall_wins'],1)
        self.assertEqual(report['recall_losses'],1)
        self.assertEqual(report['recall_ties'],0)
        self.assertEqual(list(report['rows'][0]),['plain','lexical'])
        self.assertEqual(list(report['rows'][1]),['lexical','plain'])

    def test_bad_query_and_subdirectory_rejected(self):
        self.put('sub/file.py','target_symbol=1')
        with self.assertRaises(ValueError):retrieve(self.root,'the and')
        with self.assertRaises(ValueError):retrieve(self.root/'sub','target_symbol')
