import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml


REPO = Path(__file__).resolve().parents[1]


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name).resolve() / "TG01xT"
        self.target = self.source.with_name("TG01")
        for root, host in ((self.source, ".codex"), (self.target, ".claude")):
            root.mkdir()
            self.run_command(["node", REPO / "bin/nayoshi.mjs", "--target", root])
            self.run_command([
                sys.executable, root / host / "skills/manage-project-registry/scripts/project_registry.py",
                "register", "--root", root, "--folder-id", root.name,
            ])
        self.write(self.source, "data/processed/dataset.csv", "id,value\n1,10\n")
        self.write(self.source, "docs/validation.md", "# Validation\n")
        self.write(self.source, "docs/excluded.md", "Outside the handoff.\n")
        self.write(self.target, "data/processed/existing.csv", "id\n2\n")
        self.receipt = self.target / "docs/handoffs/incoming/dataset-review.json"
        self.manifest = self.source / "docs/handoffs/outgoing/dataset-review.yaml"
        self.logs = self.target / "docs/handoffs/merged"

    def run_command(self, args, *, cwd=None, fail=False):
        run = subprocess.run([str(arg) for arg in args], cwd=cwd, capture_output=True, text=True)
        if fail:
            self.assertNotEqual(run.returncode, 0, run.stdout)
        else:
            self.assertEqual(run.returncode, 0, f"{run.stdout}\n{run.stderr}")
        return run

    @staticmethod
    def write(root, relative, value):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    def prepare(self, *, describe=True):
        script = self.source / ".codex/skills/prepare-handoff/scripts/handoff.py"
        description = [
            "--describe", "data/processed/dataset.csv",
            "Cleaned inputs for validation.", "1 data row across 2 columns, excluding the header.",
        ]
        return self.run_command([
            sys.executable, script, "prepare", "--root", self.source, "--to", "TG01",
            "--handoff", "dataset-review", "--sender", "Sender", "--scope", "The clean dataset",
            "--resume", "Read docs/validation.md", "--file", "data/processed/dataset.csv",
            "--file", "docs/validation.md", *(description if describe else []),
        ], fail=not describe)

    def receive(self, mode, *, fail=False):
        script = self.target / ".claude/skills/prepare-handoff/scripts/handoff.py"
        extra = ["--reviewer", "Recipient"] if mode == "accept" else []
        result = self.run_command([
            sys.executable, script, mode, "--root", self.target, "--source", self.source,
            "--handoff", "dataset-review", *extra,
        ], fail=fail)
        return result.stderr if fail else json.loads(result.stdout)

    def assert_no_merge(self):
        self.assertFalse(self.logs.exists())
        self.assertFalse((self.target / "docs/validation.md").exists())

    def inspect_target(self):
        script = self.target / ".claude/skills/inspect-repo/scripts/inspect_repo.py"
        result = self.run_command([sys.executable, script, "--root", self.target])
        return json.loads(result.stdout)

    def scaffold_target(self, *, legacy_flag=False):
        script = self.target / ".claude/skills/initialize-project/scripts/scaffold_project.py"
        result = self.run_command([
            sys.executable, script, "--root", self.target, "--apply",
            "--conversation-language", "en", *(["--data-layout"] if legacy_flag else []),
        ])
        return json.loads(result.stdout)

    def test_initialization_creates_and_documents_the_full_standard_layout(self):
        self.scaffold_target()
        layout_file = self.target / ".claude/skills/initialize-project/references/project-layout.json"
        layout = json.loads(layout_file.read_text(encoding="utf-8"))
        agents = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        claude = (self.target / "CLAUDE.md").read_text(encoding="utf-8")
        for directory, purpose in layout.items():
            with self.subTest(directory=directory):
                self.assertTrue((self.target / directory).is_dir())
                table_row = f"| `{directory}/` | {purpose} |"
                self.assertIn(table_row, agents)
                self.assertIn(table_row, claude)

        report = self.inspect_target()
        self.assertEqual(report["data_layout"], dict.fromkeys(("raw", "processed", "exp", "results"), True))
        self.assertEqual(report["rsc_layout"], dict.fromkeys(("preprocessing", "exp", "analyses"), True))
        self.assertEqual(report["handoff_layout"], dict.fromkeys(
            ("handoffs", "handoffs/outgoing", "handoffs/incoming", "handoffs/merged"), True,
        ))
        self.assertEqual((self.target / "data/processed/existing.csv").read_text(), "id\n2\n")
        self.assertEqual(self.scaffold_target(legacy_flag=True)["created"], [])
        self.assertFalse((self.target / ".venv").exists())

        self.logs.rmdir()
        incomplete = self.inspect_target()
        self.assertEqual(incomplete["overall"], "warning")
        self.assertFalse(incomplete["handoff_layout"]["handoffs/merged"])

    def test_plain_folder_and_git_only_both_pass_inspection(self):
        self.scaffold_target()
        plain = self.inspect_target()
        self.assertEqual(plain["overall"], "pass", plain["findings"])
        self.assertFalse(plain["git"]["configured"])
        self.assertFalse(plain["dvc"]["configured"])
        self.assertFalse((self.target / ".git").exists())
        self.assertFalse((self.target / ".dvc").exists())
        self.run_command(["git", "init", "-q"], cwd=self.target.parent)
        self.assertFalse(self.inspect_target()["git"]["configured"])
        self.run_command(["git", "init", "-q"], cwd=self.target)
        git_only = self.inspect_target()
        self.assertEqual(git_only["overall"], "pass", git_only["findings"])
        self.assertTrue(git_only["git"]["is_repository"])
        self.assertFalse(git_only["dvc"]["configured"])

    def test_normal_merge(self):
        self.scaffold_target()
        self.prepare()
        offer = yaml.safe_load(self.manifest.read_text())
        self.assertEqual(offer["schema"], "nayoshi-handoff/2")
        self.assertEqual((offer["source_id"], offer["recipient_id"]), ("TG01xT", "TG01"))
        self.assertEqual(len(offer["files"]), 2)
        dataset = offer["files"][0]
        self.assertEqual(dataset["description"], "Cleaned inputs for validation.")
        self.assertEqual(dataset["contents"], "1 data row across 2 columns, excluding the header.")
        self.assertEqual(dataset["size_bytes"], (self.source / dataset["source"]).stat().st_size)
        self.assertNotIn("contents", offer["files"][1])
        self.write(self.target, "docs/validation.md", "# Validation\n")
        self.assertEqual(self.receive("status")["state"], "prepared")
        self.receive("review")
        self.assertFalse(self.receipt.exists())
        self.assertIn("accepted handoff receipt is required", self.receive("merge", fail=True))
        self.receive("accept")
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual(receipt["state"], "accepted")
        self.assertEqual(receipt["plan"][0], {**dataset, "action": "add"})
        self.assertEqual(self.receive("status")["state"], "accepted")
        result = self.receive("merge")
        log = Path(result["log"])
        self.assertIsNotNone(re.fullmatch(r"TG01xT-TG01-\d{8}\.md", log.name))
        self.assertIn(f"# {log.stem}\n", log.read_text())
        self.assertIn("skip-identical: docs/validation.md", log.read_text())
        self.assertEqual((self.target / "data/processed/dataset.csv").read_text(), "id,value\n1,10\n")
        self.assertEqual((self.target / "data/processed/existing.csv").read_text(), "id\n2\n")
        self.assertTrue((self.source / "data/processed/dataset.csv").is_file())
        self.assertFalse((self.target / "docs/excluded.md").exists())
        self.assertEqual(self.receive("status")["state"], "merged")
        self.assertTrue(self.receive("merge")["already_merged"])

    def test_prepare_requires_data_description(self):
        result = self.prepare(describe=False)
        self.assertIn("Provide --describe SOURCE DESCRIPTION CONTENTS", result.stderr)
        self.assertFalse(self.manifest.exists())

    def test_acceptance_rejects_incorrect_byte_size(self):
        self.prepare()
        offer = yaml.safe_load(self.manifest.read_text())
        offer["files"][0]["size_bytes"] += 1
        self.manifest.write_text(yaml.safe_dump(offer))
        self.assertIn("Source file size does not match manifest", self.receive("accept", fail=True))
        self.assertFalse(self.receipt.exists())

    def test_legacy_handoff_without_data_description_still_merges(self):
        self.prepare()
        offer = yaml.safe_load(self.manifest.read_text())
        offer["schema"] = "nayoshi-handoff/1"
        for field in ("description", "contents", "size_bytes"):
            del offer["files"][0][field]
        self.manifest.write_text(yaml.safe_dump(offer))
        self.receive("accept")
        self.assertEqual(self.receive("merge")["state"], "merged")

    def test_same_name_conflict_blocks_acceptance_and_merge(self):
        self.prepare()
        self.write(self.target, "data/processed/dataset.csv", "Other content\n")
        self.assertIn("Conflicting destination content", self.receive("accept", fail=True))
        self.assertFalse(self.receipt.exists())
        self.receive("merge", fail=True)
        self.assert_no_merge()
        self.assertEqual((self.target / "data/processed/dataset.csv").read_text(), "Other content\n")

    def test_source_change_after_acceptance_blocks_merge(self):
        self.prepare()
        self.receive("accept")
        self.write(self.source, "data/processed/dataset.csv", "Changed after acceptance\n")
        self.assertIn("Source file changed", self.receive("merge", fail=True))
        self.assertTrue(self.receipt.is_file())
        self.assert_no_merge()
        self.assertFalse((self.target / "data/processed/dataset.csv").exists())

    def test_recipient_change_after_acceptance_requires_review(self):
        self.prepare()
        self.receive("accept")
        self.write(self.target, "data/processed/dataset.csv", "id,value\n1,10\n")
        self.assertIn("Acceptance is stale", self.receive("merge", fail=True))
        self.assert_no_merge()

    def test_failed_log_publication_rolls_back_merged_files(self):
        self.prepare()
        self.receive("accept")
        self.write(self.target, "docs/handoffs/merged", "Existing file at the log directory path.\n")
        self.receive("merge", fail=True)
        self.assertFalse((self.target / "data/processed/dataset.csv").exists())
        self.assertFalse((self.target / "docs/validation.md").exists())
        self.assertEqual(self.logs.read_text(), "Existing file at the log directory path.\n")
        self.assertTrue(self.receipt.is_file())

    @unittest.skipUnless(shutil.which("dvc"), "DVC executable is required")
    def test_dvc_only_handoff_and_inspection_without_git(self):
        self.scaffold_target()
        self.run_command(["dvc", "init", "--no-scm", "-q"], cwd=self.target)
        self.run_command(["dvc", "add", "data", "etc"], cwd=self.target)
        report = self.inspect_target()
        self.assertEqual(report["overall"], "pass", report["findings"])
        self.assertFalse(report["git"]["configured"])
        self.assertTrue(report["dvc"]["initialized"])
        before = (self.target / "data.dvc").read_bytes()
        self.prepare()
        self.receive("accept")
        self.receive("merge")
        self.assertNotEqual((self.target / "data.dvc").read_bytes(), before)
        self.assertFalse((self.target / ".git").exists())

    @unittest.skipUnless(shutil.which("dvc"), "DVC executable is required")
    def test_merge_updates_real_dvc_pointer(self):
        for root in (self.source, self.target):
            self.run_command(["git", "init", "-q"], cwd=root)
            self.run_command(["dvc", "init", "-q"], cwd=root)
            self.run_command(["dvc", "add", "data"], cwd=root)
        pointer = self.target / "data.dvc"
        before = pointer.read_bytes()
        staged_before = self.run_command(["git", "diff", "--cached", "--name-only"], cwd=self.target).stdout
        self.prepare()
        self.assertTrue(yaml.safe_load(self.manifest.read_text())["dvc_pointer_sha256"]["data"])
        original_ignore = (self.target / ".dvcignore").read_text()
        self.write(self.target, ".dvcignore", original_ignore + "\n/data/processed/dataset.csv\n")
        self.assertIn("Destination paths excluded by DVC", self.receive("accept", fail=True))
        self.assertFalse(self.receipt.exists())
        self.write(self.target, ".dvcignore", original_ignore)
        self.receive("accept")
        result = self.receive("merge")
        self.assertNotEqual(pointer.read_bytes(), before)
        self.assertIn("data.dvc SHA-256", Path(result["log"]).read_text())
        dvc_status = self.run_command(["dvc", "status", "--json", "data.dvc"], cwd=self.target)
        self.assertEqual(json.loads(dvc_status.stdout), {})
        self.assertEqual(
            self.run_command(["git", "diff", "--cached", "--name-only"], cwd=self.target).stdout,
            staged_before,
        )


if __name__ == "__main__":
    unittest.main()
