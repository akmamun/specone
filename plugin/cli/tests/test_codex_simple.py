"""Check the instructions a new Codex project receives."""

import tempfile
import unittest
from pathlib import Path

from tests.support import run_cli


class CodexSimpleTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        code, out, err = run_cli(["--root", temp.name, "init", "--tools", "codex"])
        self.assertEqual(code, 0, out + err)
        self.skill = self.root / ".agents/skills/specone-spec"

    def guidance(self, name: str) -> str:
        return " ".join((self.skill / name).read_text(encoding="utf-8").split())

    def test_plain_request(self) -> None:
        # covers: CODEX-SIMPLE-AC01
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        repo = Path(__file__).resolve().parents[3]
        for text in (agents, (repo / "README.md").read_text(encoding="utf-8")):
            self.assertIn("Add CSV export for the current report", text)
            self.assertIn("specone-spec", text)
        self.assertIn("questions and reviews", " ".join(agents.split()))
        self.assertIn("Route bug reports to `specone-fix`.", " ".join(agents.split()))

    def test_missing_decisions(self) -> None:
        # covers: CODEX-SIMPLE-AC02
        text = self.guidance("new-spec.md")
        self.assertIn("one batch of blocking questions", text)
        self.assertIn("no safe default", text)
        self.assertIn("without asking for confirmation", text)

    def test_summary(self) -> None:
        # covers: CODEX-SIMPLE-AC03
        text = self.guidance("review-and-approval.md")
        for term in (
            "one approval summary",
            "goal",
            "exclusions",
            "defaults",
            "lane",
            "AC ID",
            "link to",
            "explicit yes",
        ):
            self.assertIn(term, text)

    def test_build(self) -> None:
        # covers: CODEX-SIMPLE-AC04
        text = self.guidance("review-and-approval.md")
        for term in (
            "recorded approval",
            "current step",
            "quick lane",
            "test-first",
            "verification",
            "check results",
            "fresh approval",
        ):
            self.assertIn(term, text)
