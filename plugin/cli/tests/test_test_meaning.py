"""Tests for TEST-MEANING: the test-writer and implementer agents' layout rule."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
AGENTS = REPO / "plugin" / "agents"
COPIES = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"


def rules(path: Path) -> str:
    """Gives an agent file's Rules section with whitespace flattened."""
    text = path.read_text(encoding="utf-8")
    section = text.split("## Rules", 1)[1].split("\n## ", 1)[0]
    return re.sub(r"\s+", " ", section)


class AgentRuleAC01Test(unittest.TestCase):
    """TEST-MEANING-AC01: both agents carry the rule."""

    def test_TEST_MEANING_AC01_test_writer_checks_facts_not_layout(self) -> None:
        # TEST-MEANING-AC01: normalize layout before asserting, unless the AC
        # itself is about layout.
        text = rules(AGENTS / "test-writer.md")
        self.assertIn("facts, not layout", text)
        self.assertRegex(text, r"(?i)normali[sz]e")
        for word in ("whitespace", "line breaks", "quoting"):
            with self.subTest(word=word):
                self.assertIn(word, text)
        self.assertRegex(text, r"(?i)unless the AC itself is about layout")

    def test_TEST_MEANING_AC01_implementer_blocks_instead_of_reshaping(self) -> None:
        # TEST-MEANING-AC01: the existing test-looks-wrong rule names the case.
        text = rules(AGENTS / "implementer.md")
        bullet = next(b for b in text.split(" - ") if "Never edit test files" in b)
        self.assertIn("laid out differently", bullet)
        self.assertIn("blocked", bullet)
        self.assertRegex(bullet, r"(?i)never reshape")

    def test_TEST_MEANING_AC01_portable_copies_are_identical(self) -> None:
        # TEST-MEANING-AC01: each portable copy is byte-identical to its agent.
        pairs = {
            "specone-implement/references/test-writer.md": "test-writer.md",
            "specone-implement/references/implementer.md": "implementer.md",
            "specone-fix/references/test-writer.md": "test-writer.md",
        }
        for copy, agent in pairs.items():
            with self.subTest(copy=copy):
                self.assertEqual((COPIES / copy).read_bytes(), (AGENTS / agent).read_bytes())


if __name__ == "__main__":
    unittest.main()
