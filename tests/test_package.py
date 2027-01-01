"""Validate the package's entry points and local references."""

import json
from pathlib import Path
import re
import unittest

try:
    import yaml
except ImportError:
    yaml = None


ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_manifest_entry_points(self):
        manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual("codex-readability", manifest["name"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        path = manifest["extensions"]["com.openai"]["onboardingSkill"]
        self.assertTrue((ROOT / path).is_file())

    @unittest.skipIf(yaml is None, "Install requirements-dev.txt to validate YAML metadata")
    def test_skill_metadata_and_manual_invocation(self):
        for path in sorted((ROOT / "skills").iterdir()):
            content = (path / "SKILL.md").read_text(encoding="utf-8")
            metadata = yaml.safe_load(content.split("---", 2)[1])
            self.assertEqual(path.name, metadata["name"])
            self.assertTrue(metadata["description"].strip())
            ui = yaml.safe_load((path / "agents/openai.yaml").read_text(encoding="utf-8"))
            self.assertIn("$" + path.name, ui["interface"]["default_prompt"])
            self.assertTrue(25 <= len(ui["interface"]["short_description"]) <= 64)
            implicit = ui.get("policy", {}).get("allow_implicit_invocation", True)
            self.assertEqual(path.name != "reader-first-rewrite", implicit)

    def test_relative_markdown_links(self):
        for path in ROOT.rglob("*.md"):
            if ".git" in path.parts or ".local" in path.relative_to(ROOT).parts:
                continue
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if "://" in link or link.startswith("#"):
                    continue
                target = link.split("#", 1)[0]
                self.assertTrue((path.parent / target).exists(), f"{path}: missing {link}")


if __name__ == "__main__":
    unittest.main()
