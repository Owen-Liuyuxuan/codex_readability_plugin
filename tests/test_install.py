"""Behavior checks against isolated user profiles; never install into the real profile."""

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("readability_install", ROOT / "scripts/install.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="readability 测试 ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.user = self.root / "user"
        self.user.mkdir()
        environment = patch.dict(os.environ, {"HOME": str(self.user), "USERPROFILE": str(self.user)})
        environment.start()
        self.addCleanup(environment.stop)
        self.home = self.user / ".codex"
        self.skills = self.user / ".agents/skills"
        self.source = self.root / "source"
        self.source.mkdir()
        for name in ("skills", "guidance"):
            shutil.copytree(ROOT / name, self.source / name)
        shutil.copy2(ROOT / "plugin.json", self.source / "plugin.json")

    def plan(self, **options):
        return installer.make_plan(self.source, self.home, self.skills, **options)

    def apply(self, **options):
        return installer.apply_plan(self.plan(**options))

    def add_agents(self, content=b"# Existing preferences\n\nKeep my settings.\n"):
        self.home.mkdir(parents=True, exist_ok=True)
        path = self.home / "AGENTS.md"
        path.write_bytes(content)
        return path

    def edit_skill(self, root, content="\nLocal extension.\n"):
        path = root / "reader-first-rewrite/SKILL.md"
        with path.open("a", encoding="utf-8") as stream:
            stream.write(content)
        return path

    def test_plan_leaves_profile_unchanged(self):
        plan = self.plan()
        self.assertFalse(self.home.exists())
        self.assertFalse(self.skills.exists())
        self.assertEqual(5, len(plan["operations"]))

    def test_fresh_install_and_rollback(self):
        result = self.apply()
        self.assertEqual("installed", result["result"])
        self.assertEqual(5, len(result["changed"]))
        self.assertTrue((self.home / "AGENTS.md").exists())
        for name in installer.SKILLS:
            self.assertEqual(installer.fingerprint(self.source / "skills" / name),
                             installer.fingerprint(self.skills / name))
        self.assertTrue(all(item["state"] == "current" for item in installer.status(self.home)["targets"]))
        installer.rollback(self.home)
        self.assertFalse((self.home / "AGENTS.md").exists())
        self.assertFalse(installer.state_path(self.home).exists())
        self.assertTrue(Path(result["backup"]).exists())
        self.assertFalse(any((self.skills / name).exists() for name in installer.SKILLS))

    def test_preserves_existing_configuration_and_agents_bytes(self):
        original = b"\xef\xbb\xbf# Existing\r\n\r\nPreserve exact bytes.\r\n"
        path = self.add_agents(original)
        (self.home / "config.toml").write_text('model = "custom"\n', encoding="utf-8")
        (self.home / "auth.json").write_text('{"existing": true}', encoding="utf-8")
        self.apply()
        self.assertTrue(path.read_bytes().startswith(original))
        self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
        installer.rollback(self.home)
        self.assertEqual(original, path.read_bytes())
        self.assertEqual('model = "custom"\n', (self.home / "config.toml").read_text())
        self.assertEqual('{"existing": true}', (self.home / "auth.json").read_text())

    def test_repeat_install_is_idempotent(self):
        self.apply()
        receipt = installer.state_path(self.home).read_bytes()
        self.assertEqual("already-current", self.apply()["result"])
        self.assertEqual(receipt, installer.state_path(self.home).read_bytes())

    def test_update_then_two_rollbacks(self):
        self.apply()
        first = installer.state_path(self.home).read_bytes()
        self.edit_skill(self.source / "skills", "\nNew package content.\n")
        self.apply()
        installer.rollback(self.home)
        self.assertEqual(first, installer.state_path(self.home).read_bytes())
        self.assertNotIn("New package content", (self.skills / "reader-first-rewrite/SKILL.md").read_text())
        installer.rollback(self.home)
        self.assertFalse((self.home / "AGENTS.md").exists())

    def test_task_references_resolve_after_skills_only_install(self):
        self.apply(components="skills")
        for name, filename in (
            ("maintainable-project-handoff", "engineering.md"),
            ("maintainable-project-handoff", "experiments.md"),
            ("maintainable-project-handoff", "operations.md"),
            ("maintainable-project-handoff", "chinese.md"),
            ("maintainable-project-handoff", "review.md"),
            ("reader-first-rewrite", "teaching-rewrite.md"),
        ):
            with self.subTest(skill=name, guide=filename):
                folder = self.skills / name
                entry = (folder / "SKILL.md").read_text(encoding="utf-8")
                links = re.findall(r"\]\((references/[^)#]+)", entry)
                guide = folder / "references" / filename
                self.assertIn(guide, [folder / link for link in links])
                self.assertEqual((ROOT / "skills" / name / "references" / filename).read_bytes(),
                                 guide.read_bytes())

    def test_split_lesson_skill_upgrade_and_rollback(self):
        engineering = "maintainable-project-handoff"
        lesson = "lesson-design"
        package = self.source / "skills"
        legacy = Path(engineering) / "references/lesson-design.md"
        (package / legacy).write_bytes(b"Previous teaching guide")
        old_skills = tuple(name for name in installer.SKILLS if name != lesson)
        with patch.object(installer, "SKILLS", old_skills):
            self.apply()
        original = installer.fingerprint(self.skills)
        (package / legacy).unlink()

        changes = self.apply()["changed"]
        self.assertCountEqual(changes, [f"skill:{engineering}", f"skill:{lesson}"])
        self.assertFalse((self.skills / legacy).exists())
        self.assertEqual((package / lesson / "SKILL.md").read_bytes(),
                         (self.skills / lesson / "SKILL.md").read_bytes())
        self.assertEqual("already-current", self.apply()["result"])
        installer.rollback(self.home)
        self.assertEqual(original, installer.fingerprint(self.skills))
        self.assertFalse((self.skills / lesson).exists())

    def test_guidance_and_nested_guide_update_roll_back_together(self):
        profile = self.add_agents()
        self.apply()
        previous = profile.read_bytes()
        guide = Path("maintainable-project-handoff/references/engineering.md")
        installed = self.skills / guide
        original = installed.read_bytes()
        rules = self.source / "guidance/reader-first.md"
        rules.write_bytes(rules.read_bytes() + b"\nNew writing advice.\n")
        revised = original + b"\nAnother worked example.\n"
        (self.source / "skills" / guide).write_bytes(revised)
        update = self.apply()
        self.assertCountEqual(["guidance", "skill:maintainable-project-handoff"], update["changed"])
        self.assertEqual(revised, installed.read_bytes())
        self.assertIn(b"New writing advice.", profile.read_bytes())
        self.assertTrue(profile.read_bytes().startswith(b"# Existing preferences"))
        self.assertEqual(1, profile.read_bytes().count(installer.START))
        self.assertEqual("already-current", self.apply()["result"])
        installer.rollback(self.home)
        self.assertEqual(original, installed.read_bytes())
        self.assertEqual(previous, profile.read_bytes())

    def test_different_unmanaged_skill_conflicts_without_writes(self):
        existing = self.skills / "reader-first-rewrite"
        existing.mkdir(parents=True)
        (existing / "SKILL.md").write_text("My own workflow.")
        original = installer.fingerprint(self.skills)
        with self.assertRaisesRegex(installer.Conflict, "Same-name Skill differs"):
            self.plan()
        self.assertEqual(original, installer.fingerprint(self.skills))
        self.assertFalse(self.home.exists())

    def test_reviewed_replacement_restores_original(self):
        existing = self.skills / "reader-first-rewrite"
        existing.mkdir(parents=True)
        (existing / "SKILL.md").write_text("My own workflow.")
        before = installer.fingerprint(existing)
        self.apply(replace=["reader-first-rewrite"])
        installer.rollback(self.home)
        self.assertEqual(before, installer.fingerprint(existing))

    def test_identical_existing_skill_reused_and_preserved(self):
        existing = self.skills / "reader-first-rewrite"
        existing.parent.mkdir(parents=True)
        shutil.copytree(self.source / "skills/reader-first-rewrite", existing)
        result = self.apply()
        self.assertNotIn("skill:reader-first-rewrite", result["changed"])
        installer.rollback(self.home)
        self.assertTrue(existing.exists())

    def test_edited_managed_skill_requires_review(self):
        self.apply()
        path = self.edit_skill(self.skills)
        current = path.read_bytes()
        with self.assertRaisesRegex(installer.Conflict, "Installed Skill edited"):
            self.plan()
        self.assertEqual(current, path.read_bytes())

    def test_edited_agents_blocks_update_and_rollback(self):
        self.apply()
        agents = self.home / "AGENTS.md"
        agents.write_bytes(agents.read_bytes() + b"\nNew personal rule.\n")
        current = agents.read_bytes()
        with self.assertRaisesRegex(installer.Conflict, "AGENTS.md changed"):
            self.plan()
        with self.assertRaisesRegex(installer.Conflict, "Edited after installation"):
            installer.rollback(self.home)
        self.assertEqual(current, agents.read_bytes())
        self.assertTrue((self.skills / "reader-first-rewrite").exists())

    def test_installed_snapshot_supports_merging_later_edits(self):
        agents = self.add_agents()
        original = agents.read_bytes()
        result = self.apply()
        installed = agents.read_bytes()
        later = b"\nMy later preference.\n"
        agents.write_bytes(installed + later)
        snapshot = Path(result["backup"]) / "installed/0"
        self.assertEqual(installed, snapshot.read_bytes())
        agents.write_bytes(snapshot.read_bytes())
        installer.rollback(self.home)
        agents.write_bytes(agents.read_bytes() + later)
        self.assertEqual(original + later, agents.read_bytes())

    def test_stale_plan_detects_target_change(self):
        plan = self.plan()
        agents = self.add_agents()
        original = agents.read_bytes()
        with self.assertRaisesRegex(installer.Conflict, "Plan is stale"):
            installer.apply_plan(plan)
        self.assertEqual(original, agents.read_bytes())
        self.assertFalse(self.skills.exists())

    def test_stale_plan_detects_source_change(self):
        plan = self.plan()
        self.edit_skill(self.source / "skills")
        with self.assertRaisesRegex(installer.Conflict, "Plan is stale"):
            installer.apply_plan(plan)
        self.assertFalse((self.home / "AGENTS.md").exists())

    def test_failure_during_write_restores_all_attempted_targets(self):
        agents = self.add_agents()
        original = agents.read_bytes()
        real_write = installer.install_operation

        def failing_write(operation, source, home, skills):
            real_write(operation, source, home, skills)
            if operation["key"] == "skill:maintainable-project-handoff":
                raise OSError("Injected disk error")

        with patch.object(installer, "install_operation", side_effect=failing_write):
            with self.assertRaisesRegex(OSError, "Injected disk error"):
                self.apply()
        self.assertEqual(original, agents.read_bytes())
        self.assertFalse(any((self.skills / name).exists() for name in installer.SKILLS))
        self.assertFalse(installer.state_path(self.home).exists())

    def test_guidance_only_reuses_plugin_skills(self):
        result = self.apply(components="guidance")
        self.assertEqual(["guidance"], result["changed"])
        self.assertFalse(self.skills.exists())

    def test_rollback_io_failure_preserves_installed_state(self):
        self.apply()
        agents = (self.home / "AGENTS.md").read_bytes()
        state = installer.state_path(self.home).read_bytes()
        real_restore = installer.restore_target
        calls = 0

        def failing_restore(*args):
            nonlocal calls
            calls += 1
            real_restore(*args)
            if calls == 2:
                raise OSError("Injected rollback error")

        with patch.object(installer, "restore_target", side_effect=failing_restore):
            with self.assertRaisesRegex(OSError, "Injected rollback error"):
                installer.rollback(self.home)
        self.assertEqual(agents, (self.home / "AGENTS.md").read_bytes())
        self.assertEqual(state, installer.state_path(self.home).read_bytes())
        self.assertTrue(all(item["state"] == "current" for item in installer.status(self.home)["targets"]))

    def test_existing_lock_blocks_mutation(self):
        directory = self.home / "readability-plugin"
        directory.mkdir(parents=True)
        (directory / "install.lock").write_text("123")
        with self.assertRaisesRegex(installer.Conflict, "Installer lock exists"):
            self.apply()
        self.assertFalse((self.home / "AGENTS.md").exists())
        self.assertEqual("123", (directory / "install.lock").read_text())

    def test_changed_backup_blocks_rollback(self):
        self.add_agents()
        result = self.apply()
        agents = (self.home / "AGENTS.md").read_bytes()
        (Path(result["backup"]) / "0").write_text("Changed backup.")
        with self.assertRaisesRegex(installer.Conflict, "Backup content changed"):
            installer.rollback(self.home)
        self.assertEqual(agents, (self.home / "AGENTS.md").read_bytes())

    def test_skills_only_preserves_agents(self):
        agents = self.add_agents()
        original = agents.read_bytes()
        self.apply(components="skills")
        self.assertEqual(original, agents.read_bytes())

    def test_legacy_skill_location_detected(self):
        legacy = self.home / "skills/reader-first-rewrite"
        legacy.mkdir(parents=True)
        (legacy / "SKILL.md").write_text("Legacy content.")
        with self.assertRaisesRegex(installer.Conflict, "Same-name Skill at"):
            self.plan()
        selected = installer.make_plan(self.source, self.home, self.home / "skills",
                                       replace=["reader-first-rewrite"])
        installer.apply_plan(selected)
        self.assertEqual(str(self.home / "skills"), installer.status(self.home)["skills_dir"])

    def test_malformed_markers_rejected(self):
        self.add_agents(installer.END + b"\n")
        with self.assertRaisesRegex(installer.Conflict, "incomplete"):
            self.plan()

    def test_plan_output_cannot_replace_configuration(self):
        plan = self.plan()
        for path in (self.home / "AGENTS.md", self.skills / "reader-first-rewrite/plan.json",
                     self.source / "guidance/reader-first.md"):
            with self.assertRaises(installer.Conflict):
                installer.check_plan_output(path, plan)
        installer.check_plan_output(self.root / "plan.json", plan)

    def test_symlink_targets_preserved(self):
        external = self.root / "external.md"
        external.write_text("External rules.")
        self.home.mkdir()
        try:
            (self.home / "AGENTS.md").symlink_to(external)
        except OSError:
            self.skipTest("Symlink creation unavailable for this account")
        with self.assertRaisesRegex(installer.Conflict, "Linked path"):
            self.plan()
        self.assertEqual("External rules.", external.read_text())

    def test_linked_source_content_rejected(self):
        external = self.root / "external.md"
        external.write_text("Original content.")
        try:
            (self.source / "skills/reader-first-rewrite/external.md").symlink_to(external)
        except OSError:
            self.skipTest("Symlink creation unavailable for this account")
        with self.assertRaisesRegex(installer.Conflict, "Linked content"):
            self.plan()

    def test_cli_plan_apply_status_rollback(self):
        plan_file = self.root / "plan.json"
        base = [sys.executable, "-X", "utf8", str(ROOT / "scripts/install.py")]

        def run(*args):
            result = subprocess.run(base + list(args), capture_output=True, text=True,
                                    encoding="utf-8", check=False)
            self.assertEqual(0, result.returncode, result.stderr)
            return json.loads(result.stdout)

        run("plan", "--codex-home", str(self.home), "--skills-dir", str(self.skills),
            "--output", str(plan_file))
        self.assertEqual("installed", run("apply", "--plan", str(plan_file))["result"])
        self.assertTrue(run("status", "--codex-home", str(self.home))["receipt"])
        self.assertEqual("rolled-back", run("rollback", "--codex-home", str(self.home))["result"])


if __name__ == "__main__":
    unittest.main()
