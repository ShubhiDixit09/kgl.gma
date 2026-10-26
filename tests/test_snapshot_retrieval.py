import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from scripts.run_snapshot_retrieval import aggregate, patch_paths, project_sources, run, select_panel


class SnapshotRetrievalTest(unittest.TestCase):
    def archive(self, path, items):
        with tarfile.open(path,'w:gz') as archive:
            for name, content, link in items:
                item = tarfile.TarInfo(name)
                if link:
                    item.type=tarfile.SYMTYPE; item.linkname=link
                    archive.addfile(item)
                else:
                    raw=content.encode(); item.size=len(raw)
                    archive.addfile(item,io.BytesIO(raw))

    def test_projection_does_not_extract_links_git_or_non_source(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); target=base/'project'; target.mkdir()
            self.archive(base/'snapshot.tgz', [('./pkg/main.py','needle = 1',None),
                ('./.git/config','UNTRUSTED',None),('secrets.txt','PRIVATE',None),
                ('link.py','', '/etc/passwd'),('env/child.py','needle=2',None)])
            summary,names=project_sources(base/'snapshot.tgz',target)
            self.assertEqual(names,{'pkg/main.py','env/child.py'})
            self.assertEqual(summary['skipped']['non_regular'],1)
            self.assertFalse((target/'link.py').exists())
            self.assertNotIn('UNTRUSTED',(target/'.git/config').read_text())

    def test_traversal_and_duplicate_are_rejected(self):
        for items in [[('../escape.py','BAD',None)], [('a.py','one',None),('./a.py','two',None)]]:
            with tempfile.TemporaryDirectory() as folder:
                base=Path(folder); target=base/'project';target.mkdir()
                self.archive(base/'snapshot.tgz',items)
                with self.assertRaises(ValueError):project_sources(base/'snapshot.tgz',target)

    def test_paths_and_panel_use_only_intended_fields(self):
        patch='diff --git a/pkg/a.py b/pkg/a.py\n--- a/pkg/a.py\n+++ b/pkg/a.py\n@@ -0,0 +1 @@\n+BODY_SECRET\n'
        self.assertEqual(patch_paths(patch),['pkg/a.py'])
        tasks=[{'instance_id':str(i),'repo':repo,'patch':'SECRET'} for i,repo in enumerate(['a','a','b','b'])]
        selected=select_panel(tasks,1)
        self.assertEqual([r['repo'] for r in selected],['a','b'])
        self.assertEqual([r['instance_id'] for r in selected],
                         [r['instance_id'] for r in select_panel([{**r,'patch':'CHANGED'} for r in tasks],1)])

    def test_error_cases_stay_in_denominator_and_new_files_are_misses(self):
        with tempfile.TemporaryDirectory() as folder:
            data=Path(folder);(data/'snapshots').mkdir()
            self.archive(data/'snapshots/one.tgz',[('a.py','needle_symbol=1',None)])
            tasks=[{'instance_id':name,'repo':'fixture','problem_statement':'needle_symbol',
                    'patch':'--- /dev/null\n+++ b/new.py\n@@ -0,0 +1 @@\n+GOLD_SECRET', 'test_patch':'TEST_SECRET'}
                   for name in ('one','missing')]
            (data/'tasks.jsonl').write_text('\n'.join(json.dumps(t) for t in tasks))
            report=run(data,data/'result.json',per_repo=2)
            self.assertEqual(report['aggregate']['eligible'],2)
            self.assertEqual(report['aggregate']['errors'],1)
            self.assertEqual(report['aggregate']['by_method']['lexical']['macro_file_recall'],0)
            row=next(r for r in report['rows'] if r['status']=='completed')
            self.assertEqual(row['expected_files_absent_from_projection'],1)
            encoded=json.dumps(report)
            self.assertNotIn('GOLD_SECRET',encoded);self.assertNotIn('TEST_SECRET',encoded)
            self.assertNotIn('needle_symbol',encoded)

    def test_plain_unified_header_and_header_like_body(self):
        patch='--- a/real.py\n+++ b/real.py\n@@ -1 +1,3 @@\n-old\n+-- a/fake.py\n+++ b/fake.py\n+new\n'
        self.assertEqual(patch_paths(patch),['real.py'])
        self.assertEqual(patch_paths('--- a/deleted.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-old\n'),['deleted.py'])
        with self.assertRaises(ValueError):patch_paths('--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n')
