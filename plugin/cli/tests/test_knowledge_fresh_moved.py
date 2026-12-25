"""Tests for moved knowledge citations (spec: KNOWLEDGE-FRESH, AC01).

`specone validate` warns `knowledge_source_moved` when a cited line, plus or
minus 3 lines, holds none of the entry's backticked terms, and names the
nearest line of the cited file that holds one.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from tests.flow_support import write_state
from tests.schema_check import check, load_schema
from tests.test_fast_status import ReadCounter
from tests.test_knowledge import (
    LESSONS,
    PATH_TO_VERIFYING,
    PATTERNS,
    SPEC,
    KnowledgeCase,
)
from tests.test_map import refuse_opening

MOVED = "knowledge_source_moved"
SRC = "src/a.py"


def code_file(size: int = 40, terms: dict[int, str] | None = None) -> str:
    """Builds a code file of `size` lines with the given text on chosen lines."""
    terms = terms or {}
    return "".join(f"{terms.get(n, f'filler_{n:02d} = {n}')}\n" for n in range(1, size + 1))


def lesson(term: str, cite: str) -> str:
    """One lesson line that names `term` and cites `cite` in a source comment."""
    return f"- The helper `{term}` rounds. <!-- source: {cite}, updated: 2026-12-02 -->\n"


def numbers(text: str) -> set[int]:
    """The whole numbers in a text."""
    return {int(n) for n in re.findall(r"(?<!\d)\d+(?!\d)", text)}


class MovedCase(KnowledgeCase):
    """Helpers: the `knowledge_source_moved` warnings of `specone validate`."""

    def moved(self, root: Path, *ids: str) -> list[dict[str, Any]]:
        """Returns the `knowledge_source_moved` issues, schema-checked."""
        _code, payload = self.cli(root, "validate", *ids)
        self.assertEqual(check(payload, load_schema("validate-1")), [], payload)
        return [i for i in payload["issues"] if i["code"] == MOVED]

    def lines_of(self, root: Path) -> list[tuple[str, int]]:
        """Returns sorted (file, line) of the moved warnings."""
        return sorted((i["file"], i["line"]) for i in self.moved(root))


class MovedWarningAC01Test(MovedCase):
    """KNOWLEDGE-FRESH-AC01: a moved citation is a warning with the new line."""

    def test_KNOWLEDGE_FRESH_AC01_moved_citation_names_nearest_line(self) -> None:
        # KNOWLEDGE-FRESH-AC01: the term is now at line 28 (8 away) and 11 (9 away).
        code = code_file(terms={11: "def to_cents(): ...", 28: "def to_cents(): ..."})
        root = self.project({LESSONS: "# Lessons\n\n" + lesson("to_cents", f"{SRC}:20"), SRC: code})
        found = self.moved(root)
        self.assertEqual(
            [(i["file"], i["line"], i["severity"]) for i in found], [(LESSONS, 3, "warning")]
        )
        message = found[0]["message"]
        self.assertIn(f"{SRC}:20", message)
        rest = numbers(message.replace(f"{SRC}:20", ""))
        self.assertIn(28, rest, message)
        self.assertNotIn(11, rest, message)
        hint = found[0]["hint"].lower()
        self.assertIn("cite", hint)
        self.assertIn("drop", hint)

    def test_KNOWLEDGE_FRESH_AC01_tie_names_the_earlier_line(self) -> None:
        # KNOWLEDGE-FRESH-AC01: lines 12 and 28 are both 8 away from 20.
        code = code_file(terms={12: "def to_cents(): ...", 28: "def to_cents(): ..."})
        root = self.project({LESSONS: lesson("to_cents", f"{SRC}:20"), SRC: code})
        found = self.moved(root)
        self.assertEqual(len(found), 1, found)
        rest = numbers(found[0]["message"].replace(f"{SRC}:20", ""))
        self.assertIn(12, rest, found[0]["message"])
        self.assertNotIn(28, rest, found[0]["message"])

    def test_KNOWLEDGE_FRESH_AC01_no_line_holds_a_term_now(self) -> None:
        # KNOWLEDGE-FRESH-AC01: the term is gone from the file; matching is case-sensitive.
        code = code_file(terms={20: "def To_Cents(): ..."})
        root = self.project({LESSONS: lesson("to_cents", f"{SRC}:20"), SRC: code})
        found = self.moved(root)
        self.assertEqual(len(found), 1, found)
        self.assertIn("no line", found[0]["message"].lower())

    def test_KNOWLEDGE_FRESH_AC01_term_in_window_is_quiet(self) -> None:
        # KNOWLEDGE-FRESH-AC01: line 23 is inside 20 +/- 3, line 24 is not.
        inside = code_file(terms={23: "def to_cents(): ..."})
        outside = code_file(terms={24: "def to_cents(): ..."})
        root = self.project(
            {
                LESSONS: lesson("to_cents", f"{SRC}:20") + lesson("to_cents", "src/b.py:20"),
                SRC: inside,
                "src/b.py": outside,
            }
        )
        self.assertEqual(self.lines_of(root), [(LESSONS, 2)])

    def test_KNOWLEDGE_FRESH_AC01_source_only_line_takes_the_line_above(self) -> None:
        # KNOWLEDGE-FRESH-AC01: a line with only a source comment uses the line above.
        text = (
            "- The helper `to_cents` rounds.\n<!-- source: src/a.py:20, updated: 2026-12-02 -->\n"
        )
        root = self.project({LESSONS: text, SRC: code_file(terms={35: "def to_cents(): ..."})})
        found = self.moved(root)
        self.assertEqual([(i["file"], i["line"]) for i in found], [(LESSONS, 2)])
        self.assertIn(35, numbers(found[0]["message"].replace(f"{SRC}:20", "")))

    def test_KNOWLEDGE_FRESH_AC01_pattern_entry_is_its_block(self) -> None:
        # KNOWLEDGE-FRESH-AC01: in a pattern file the terms come from the whole `## ` block.
        patterns = (
            "# Patterns\n\n"
            "## How we round money\n\n"
            "- Use: `src/a.py:10` (the canonical example)\n"
            "- Helper: `to_cents` in `src/a.py`\n"
        )
        root = self.project({PATTERNS: patterns, SRC: code_file(terms={30: "def to_cents(): ..."})})
        found = self.moved(root)
        self.assertEqual([(i["file"], i["line"]) for i in found], [(PATTERNS, 5)])
        self.assertIn(30, numbers(found[0]["message"].replace(f"{SRC}:10", "")))

    def test_KNOWLEDGE_FRESH_AC01_app_file_resolves_from_the_app(self) -> None:
        # KNOWLEDGE-FRESH-AC01: the cited file is found as in CLI-KNOWLEDGE-AC01.
        config = '[[apps]]\nname = "web"\npath = "web"\n'
        app_file = ".specone/knowledge/apps/web/stack.md"
        files: dict[str, str | bytes] = {
            app_file: lesson("to_cents", "main.py:3"),
            "web/main.py": code_file(terms={30: "def to_cents(): ..."}),
        }
        root = self.project(files, config)
        found = self.moved(root)
        self.assertEqual([(i["file"], i["line"]) for i in found], [(app_file, 1)])
        self.assertIn(30, numbers(found[0]["message"].replace("main.py:3", "")))


class MovedSkipsAC01Test(MovedCase):
    """KNOWLEDGE-FRESH-AC01: what is not checked, read once, never blocking."""

    CONTROL = lesson("to_cents", f"{SRC}:20")  # line 1: always a moved warning

    def files(
        self, extra: str, more: dict[str, str | bytes] | None = None
    ) -> dict[str, str | bytes]:
        """The control lesson on line 1, then `extra` on line 2."""
        out: dict[str, str | bytes] = {
            LESSONS: self.CONTROL + extra,
            SRC: code_file(terms={35: "def to_cents(): ..."}),
        }
        out.update(more or {})
        return out

    def test_KNOWLEDGE_FRESH_AC01_entry_without_terms_not_checked(self) -> None:
        # KNOWLEDGE-FRESH-AC01: paths, globs, citations and short spans are not terms.
        extra = "- See `src/b.py`, `*.py`, `src/b.py:2` and `ab`. <!-- source: src/b.py:20 -->\n"
        root = self.project(self.files(extra, {"src/b.py": code_file()}))
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])

    def test_KNOWLEDGE_FRESH_AC01_citation_without_line_not_checked(self) -> None:
        extra = (
            "- The helper `to_cents` lives here. <!-- source: src/b.py, updated: 2026-12-02 -->\n"
        )
        root = self.project(self.files(extra, {"src/b.py": code_file()}))
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])

    def test_KNOWLEDGE_FRESH_AC01_secret_file_never_opened(self) -> None:
        extra = "- The key `NOT_A_SECRET` is set. <!-- source: .env:3, updated: 2026-12-02 -->\n"
        root = self.project(self.files(extra, {".env": "A=1\nB=2\nC=3\nD=4\n"}))
        with refuse_opening([root / ".env"]) as attempts:
            found = self.lines_of(root)
        self.assertEqual(attempts, [])
        self.assertEqual(found, [(LESSONS, 1)])

    def test_KNOWLEDGE_FRESH_AC01_file_over_1_mb_not_checked(self) -> None:
        big = code_file() + "# pad\n" * 200_000  # over 1 MB, no term anywhere
        extra = lesson("to_cents", "src/big.py:20")
        root = self.project(self.files(extra, {"src/big.py": big}))
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])

    def test_KNOWLEDGE_FRESH_AC01_cited_file_read_once(self) -> None:
        # KNOWLEDGE-FRESH-AC01: two moved citations of one file, one read per run.
        extra = lesson("to_cents", f"{SRC}:5")
        root = self.project(self.files(extra))
        counter = ReadCounter(root, [root / SRC])
        with counter.active():
            found = self.lines_of(root)
        self.assertEqual(found, [(LESSONS, 1), (LESSONS, 2)])
        self.assertEqual(dict(counter.opens), {SRC: 1})

    def test_KNOWLEDGE_FRESH_AC01_nothing_checked_with_spec_ids(self) -> None:
        root = self.project(self.files(""))
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])
        self.assertEqual(self.moved(root, SPEC), [])

    def test_KNOWLEDGE_FRESH_AC01_warning_never_blocks_knowledge_record(self) -> None:
        root = self.project(self.files(""))
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])
        code, payload = self.cli(root, "knowledge", "record", SPEC, "--summary", "rounding rule")
        self.assertEqual(code, 0, payload)

    def test_KNOWLEDGE_FRESH_AC01_warning_never_blocks_done(self) -> None:
        # KNOWLEDGE-FRESH-AC01: the done guard reads `source_issues`, which holds
        # no moved warning, so a recorded spec gets no `knowledge_missing`.
        from specone.knowledge import source_issues
        from specone.project import load_project

        root = self.project(self.files(""))
        record = {
            "at": "2026-12-01T09:00:00Z",
            "by": "specone",
            "summary": "x",
            "nothing_new": False,
            "reason": None,
            "move_index": len(PATH_TO_VERIFYING),
        }
        write_state(root, SPEC, state="verifying", history=PATH_TO_VERIFYING, knowledge=record)
        self.assertEqual(self.lines_of(root), [(LESSONS, 1)])
        guard_input = source_issues(load_project(str(root)))
        self.assertNotIn(MOVED, [i.code for i in guard_input], guard_input)
        _code, payload = self.cli(root, "state", "set", SPEC, "done")
        self.assertNotIn("knowledge_missing", [r["code"] for r in payload["refusals"]], payload)
