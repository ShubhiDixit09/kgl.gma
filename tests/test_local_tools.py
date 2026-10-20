import io
import stat
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from scripts.prepare_tasks import OBSERVATION_FIELDS, prepare
from scripts.preflight_archive import check_archive
from scripts.build_pilot import build


def row(task_id="a", commit="a" * 40):
    return {
        "instance_id": task_id, "repo": "owner/repo", "base_commit": commit,
        "problem_statement": "Repair the issue", "patch": "SECRET_FIX",
        "test_patch": "SECRET_TEST", "future_scorer_field": "SECRET_OTHER",
    }


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as output:
        for name, content in entries:
            output.writestr(name, content)
    data.seek(0)
    return data


class TaskBoundaryTests(unittest.TestCase):
    def test_gold_and_unknown_fields_never_exported(self):
        observations, _, _ = prepare([row()])
        self.assertEqual(set(observations[0]), set(OBSERVATION_FIELDS))
        self.assertNotIn("SECRET", repr(observations))

    def test_related_snapshots_stay_together_and_order_is_stable(self):
        rows = [row("a"), row("b"), row("c", "b" * 40)]
        _, split, audit = prepare(rows)
        self.assertEqual(split, prepare(list(reversed(rows)))[1])
        self.assertEqual(audit["unique_repository_base_commits"], 2)
        self.assertTrue(any({"a", "b"} <= set(ids) for ids in split.values()))

    def test_invalid_manifest_rejected(self):
        for rows in ([], [row(), row()], [row(commit="invalid")]):
            with self.assertRaises(ValueError):
                prepare(rows)


class ArchiveTests(unittest.TestCase):
    def test_valid_envelope(self):
        self.assertFalse(check_archive(archive([("agent.yaml", "name: repair")]))["errors"])

    def test_traversal_and_nested_root_rejected(self):
        for name in ("../agent.yaml", "folder/agent.yaml", "/agent.yaml", "a\\agent.yaml"):
            self.assertTrue(check_archive(archive([(name, "x")]))["errors"])

    def test_multiple_roots_and_unsupported_extension_rejected(self):
        for entries in (
            [("agent.yaml", "x"), ("root_agent.yml", "x")],
            [("agent.yaml", "x"), ("helper.sh", "x")],
        ):
            self.assertTrue(check_archive(archive(entries))["errors"])

    def test_symlink_rejected(self):
        info = zipfile.ZipInfo("link.txt")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assertTrue(check_archive(archive([("agent.yaml", "x"), (info, "target")]))["errors"])


class PilotTests(unittest.TestCase):
    def test_paired_agents_differ_only_in_instruction(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "pilot"
            build(output, "gemma-4-12b-it-qat-w4a16-ct")
            baseline = json.loads((output / "baseline/agent.yaml").read_text())
            evidence = json.loads((output / "qualified_evidence/agent.yaml").read_text())
            self.assertNotEqual(baseline.pop("instruction"), evidence.pop("instruction"))
            self.assertEqual(baseline, evidence)
            self.assertEqual(
                (output / "baseline/eval_config.yaml").read_bytes(),
                (output / "qualified_evidence/eval_config.yaml").read_bytes(),
            )
            for variant in ("baseline", "qualified_evidence"):
                self.assertFalse(check_archive(output / f"{variant}.zip")["errors"])


if __name__ == "__main__":
    unittest.main()
