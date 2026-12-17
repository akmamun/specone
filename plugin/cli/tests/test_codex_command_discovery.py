"""Check Codex command discovery without making one skill per CLI command."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from specone.cli import command_names
from tests.support import run_cli


class CodexCommandDiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        code, out, err = run_cli(["--root", temp.name, "init", "--tools", "codex"])
        self.assertEqual(code, 0, out + err)
        self.help_skill = self.root / ".agents/skills/specone-help/SKILL.md"
        self.repo = Path(__file__).resolve().parents[3]

    def skill_text(self) -> str:
        return self.help_skill.read_text(encoding="utf-8")

    def test_common_help_is_short_and_points_to_full_help(self) -> None:
        # covers: CODEX-COMMAND-DISCOVERY-AC01
        help_text = self.skill_text()
        common = help_text.split("6. **All", maxsplit=1)[0]
        readme = (self.repo / "README.md").read_text(encoding="utf-8")

        self.assertIn("20 lines", help_text)
        self.assertIn("main commands", common.lower())
        self.assertIn("$specone-help all", readme)
        self.assertIn("$specone-help all", common)
        for path in self.help_skill.parents[1].glob("specone-*/SKILL.md"):
            with self.subTest(skill=path.parent.name):
                self.assertIn("$specone-<name>", path.read_text(encoding="utf-8"))
        for name in ("spec", "fix", "help", "status", "security", "init"):
            self.assertIn(f"`$specone-{name}", readme)
        self.assertNotIn("testrun", common)

    def test_all_commands_uses_the_complete_grouped_cli_inventory(self) -> None:
        # covers: CODEX-COMMAND-DISCOVERY-AC02
        help_text = self.skill_text()
        code, output, error = run_cli(["--root", str(self.root), "--help"])
        self.assertEqual(code, 0, output + error)
        self.assertIn("you use:", output.lower())
        self.assertIn("used by the skills:", output.lower())
        self.assertEqual(
            set(re.findall(r"^  ([a-z][a-z-]*) +", output, re.M)), set(command_names())
        )
        for name in command_names():
            with self.subTest(command=name):
                code, command_help, error = run_cli(["--root", str(self.root), name, "--help"])
                self.assertEqual(code, 0, f"{name}: {command_help}{error}")
        self.assertIn("in parallel", help_text)
        self.assertIn("one root help call", help_text)
        self.assertIn("specone --help", help_text)
        self.assertIn("<command> --help", help_text)

    def test_uncommon_command_uses_help_and_keeps_command_gates(self) -> None:
        # covers: CODEX-COMMAND-DISCOVERY-AC03
        help_text = self.skill_text().lower()

        for instruction in (
            "read its `--help`",
            "project launcher",
            "human-only",
            "approve",
            "unknown command",
            "cli error",
        ):
            with self.subTest(instruction=instruction):
                self.assertIn(instruction, help_text)


if __name__ == "__main__":
    unittest.main()
