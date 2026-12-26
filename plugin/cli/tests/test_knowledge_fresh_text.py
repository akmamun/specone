"""Text tests for the done step's knowledge update (spec: KNOWLEDGE-FRESH).

KNOWLEDGE-FRESH-AC02: the knowledge-curator agent returns `replace` and
`drop` items for entries that cite a changed file, and the done skill's
knowledge part applies them. Every portable copy says the same. The texts
are compared after whitespace is collapsed (meaning, not layout).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_plugin_files import normalize

REPO = Path(__file__).resolve().parents[3]
TEMPLATES = "plugin/cli/src/specone/templates/skills"

# The curator agent and its portable reference copies.
AGENT_COPIES = (
    "plugin/agents/knowledge-curator.md",
    f"{TEMPLATES}/specone-done/references/knowledge-curator.md",
    f"{TEMPLATES}/specone-init/references/knowledge-curator.md",
)
# The done skill's knowledge part and its portable copy.
SKILL_COPIES = (
    "plugin/skills/done/knowledge.md",
    f"{TEMPLATES}/specone-done/knowledge.md",
)


def flat(rel: str) -> str:
    """Returns a copy's text with whitespace collapsed and quotes unified.

    Args:
        rel: The copy's path relative to the repository root.

    Returns:
        The normalized text; curly quotes become straight ones.
    """
    path = REPO / rel
    if not path.is_file():
        raise AssertionError(f"{rel} missing")
    text = path.read_text(encoding="utf-8")
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
    return normalize(text)


def near(text: str, first: str, second: str, window: int = 400) -> bool:
    """Tells whether two phrases appear within `window` characters.

    Args:
        text: Normalized text.
        first: A phrase (case-insensitive).
        second: Another phrase (case-insensitive).
        window: The largest distance between their starts.

    Returns:
        True when some occurrence of each is close to the other.
    """
    low = text.lower()
    a = [m.start() for m in re.finditer(re.escape(first.lower()), low)]
    b = [m.start() for m in re.finditer(re.escape(second.lower()), low)]
    return any(abs(i - j) <= window for i in a for j in b)


def has_action(text: str, action: str) -> bool:
    """Tells whether the text names `"action": "<action>"` (any spacing)."""
    return re.search(rf'"action"\s*:\s*"{action}"', text) is not None


class CuratorUpdateAC02Test(unittest.TestCase):
    """KNOWLEDGE-FRESH-AC02 (Then): the curator updates entries a spec touched."""

    def test_KNOWLEDGE_FRESH_AC02_curator_returns_replace_drop_add_items(self) -> None:
        # KNOWLEDGE-FRESH-AC02: read entries citing a changed file; a stale one
        # is `replace` (old + text) or `drop` (old); a new one is `add`, the
        # default when `action` is missing.
        for rel in AGENT_COPIES:
            with self.subTest(copy=rel):
                text = flat(rel)
                self.assertTrue(
                    near(text, "changed files", "cite"),
                    "never says to read the entries that cite a changed file",
                )
                for action in ("replace", "drop", "add"):
                    self.assertTrue(has_action(text, action), f'no "action": "{action}"')
                self.assertIn('"old"', text, 'no "old" field for replace and drop')
                self.assertTrue(
                    near(text, '"action": "replace"', '"old"')
                    and near(text, '"action": "replace"', '"text"'),
                    'replace does not carry "old" and "text"',
                )
                self.assertTrue(near(text, '"action": "drop"', '"old"'), 'drop has no "old"')
                self.assertTrue(
                    near(text, '"action": "add"', "default"),
                    '"add" is not named the default when action is missing',
                )

    def test_KNOWLEDGE_FRESH_AC02_curator_file_meaning_and_heading_rule(self) -> None:
        # KNOWLEDGE-FRESH-AC02: for replace/drop `file` is relative to the
        # app's knowledge folder; for add `patterns.md` still means the
        # spec's `patterns/<spec-id-lower>.md`; a heading is a short "how we
        # do X here" title of at most 80 characters with balanced backticks.
        for rel in AGENT_COPIES:
            with self.subTest(copy=rel):
                text = flat(rel)
                self.assertIn("`patterns/pattern-paths.md`", text, "no example of a per-spec file")
                self.assertTrue(
                    near(text, "relative", "knowledge folder"),
                    "`file` is not said to be relative to the app's knowledge folder",
                )
                self.assertIn("`patterns/<spec-id-lower>.md`", text)
                self.assertTrue(
                    near(text, "80 characters", "backticks"),
                    "the heading limit (80 characters, balanced backticks) is missing",
                )
                self.assertIn("balanced", text.lower())


class DoneAppliesAC02Test(unittest.TestCase):
    """KNOWLEDGE-FRESH-AC02 (And): the done step applies replace and drop."""

    def test_KNOWLEDGE_FRESH_AC02_done_applies_by_exact_old_and_lists_them(self) -> None:
        # KNOWLEDGE-FRESH-AC02: match `old` exactly in the named file, skip an
        # item whose `old` is not found; `--summary` lists replaced and dropped.
        for rel in SKILL_COPIES:
            with self.subTest(copy=rel):
                text = flat(rel)
                low = text.lower()
                self.assertIn("`replace`", text)
                self.assertIn("`drop`", text)
                self.assertTrue(near(text, "`old`", "exactly"), "`old` is not matched exactly")
                self.assertTrue(near(text, "`old`", "skip"), "no skip when `old` is not found")
                self.assertIn("not found", low)
                self.assertTrue(
                    near(text, "--summary", "replaced") and near(text, "--summary", "dropped"),
                    "the --summary does not list replaced and dropped entries",
                )

    def test_KNOWLEDGE_FRESH_AC02_done_fixes_moved_and_keeps_patterns_rule(self) -> None:
        # KNOWLEDGE-FRESH-AC02: fix each `knowledge_source_moved` warning for a
        # file the spec changed (cite the checked line or drop); new pattern
        # entries only into `patterns/<spec-id-lower>.md`; replace or drop may
        # change an entry in `patterns.md`.
        for rel in SKILL_COPIES:
            with self.subTest(copy=rel):
                text = flat(rel)
                self.assertIn("knowledge_source_moved", text)
                self.assertTrue(
                    near(text, "knowledge_source_moved", "changed"),
                    "the moved-citation fix is not limited to files the spec changed",
                )
                self.assertTrue(near(text, "knowledge_source_moved", "drop"))
                self.assertIn("`patterns/<spec-id-lower>.md`", text)
                self.assertIn("never add to the app's `patterns.md`", text)
                self.assertNotIn("never edit the app's `patterns.md`", text)
                self.assertTrue(
                    near(text, "`replace`", "`patterns.md`"),
                    "never says a replace or drop may change a `patterns.md` entry",
                )


class FileInsideFolderAC02Test(unittest.TestCase):
    """KNOWLEDGE-FRESH-AC02 (F7): replace and drop edit only the app's knowledge folder."""

    def test_KNOWLEDGE_FRESH_AC02_replace_drop_file_stays_in_knowledge_folder(self) -> None:
        # KNOWLEDGE-FRESH-AC02: the done step edits only "the file it names
        # (relative to the app's knowledge folder)"; a `file` that is absolute,
        # has `..` or is not a `.md` file is skipped (CWE-22, review F7), and
        # the curator is told the same limit.
        for rel in SKILL_COPIES + AGENT_COPIES:
            with self.subTest(copy=rel):
                text = flat(rel)
                self.assertTrue(
                    near(text, "`..`", "absolute"), "no limit on `..` or absolute paths"
                )
                self.assertTrue(near(text, "`..`", "`.md`"), "no limit to `.md` files")
                self.assertTrue(
                    near(text, "`..`", "knowledge folder"),
                    "the limit is not tied to the app's knowledge folder",
                )
                # The real path, links followed, must stay inside that folder too,
                # so a link cannot steer an edit elsewhere (SKILL-INIT review F2).
                self.assertIn("links followed", text)
        for rel in SKILL_COPIES:
            with self.subTest(copy=rel):
                self.assertTrue(near(flat(rel), "`..`", "skip"), "an outside `file` is not skipped")


if __name__ == "__main__":
    unittest.main()
