"""Tests for the README's security check section (spec: README-SECURITY).

Every test name carries the AC it covers. Text checks join whitespace, so
line wrapping never matters; only the line limit counts source lines.

DOCS-SITE-TIDY-AC03 amends AC01 (at most 8 lines, the link is
`docs/security.md#run-the-security-check`, no command table row) and moves
the AC02 facts and the AC04 example to the `## Run the security check`
section of docs/security.md; AC03 stays in the README.
"""

from __future__ import annotations

import re
import unittest

from tests.git_support import REPO

README = (REPO / "README.md").read_text(encoding="utf-8")
SECURITY_DOC = (REPO / "docs" / "security.md").read_text(encoding="utf-8")
HEADINGS = [line for line in README.splitlines() if line.startswith("## ")]


def section_lines(text: str = README, heading: str = "## Security check") -> list[str]:
    """The source lines from `heading` up to the next `## ` heading."""
    lines = text.splitlines()
    if heading not in lines:
        return []
    start = lines.index(heading)
    ends = [i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")]
    return lines[start : ends[0] if ends else len(lines)]


SECTION = " ".join(" ".join(section_lines()).split())
# DOCS-SITE-TIDY-AC03: the moved facts and the example live in docs/security.md.
MOVED_LINES = section_lines(SECURITY_DOC, "## Run the security check")
MOVED = " ".join(" ".join(MOVED_LINES).split())


def text_blocks() -> list[list[str]]:
    """The fenced `text` blocks of the moved section, as lists of lines."""
    blocks: list[list[str]] = []
    current: list[str] | None = None
    for line in MOVED_LINES:
        if current is None and line.strip() == "```text":
            current = []
        elif current is not None and line.strip() == "```":
            blocks.append(current)
            current = None
        elif current is not None:
            current.append(line)
    return blocks


class ShortSectionAC01(unittest.TestCase):
    """README-SECURITY-AC01: a short section after Commands."""

    def test_README_SECURITY_AC01_heading_after_quick_start_and_commands(self) -> None:
        self.assertIn("## Security check", HEADINGS)
        index = HEADINGS.index("## Security check")
        self.assertLess(HEADINGS.index("## Quick start"), index)
        self.assertLess(HEADINGS.index("## Commands"), index)

    def test_README_SECURITY_AC01_at_most_30_lines_with_link(self) -> None:
        # DOCS-SITE-TIDY-AC03 amends README-SECURITY-AC01: at most 8 lines; the link to
        # docs/security.md is docs/security.md#run-the-security-check. The command
        # table row is dropped with the table (the section keeps the command forms).
        self.assertLessEqual(len(section_lines()), 8)
        self.assertIn("](docs/security.md#run-the-security-check)", SECTION)


class AccurateAC02(unittest.TestCase):
    """README-SECURITY-AC02: it says what the check does, accurately."""

    def test_README_SECURITY_AC02_required_strings(self) -> None:
        # DOCS-SITE-TIDY-AC03: read from docs/security.md, which needs no "docs/security.md".
        for words in (
            "OSV",
            "osv.dev",
            "/specone:fix",
            ".specone/reports/",
            "specone init --audit-schedule",
            "https://github.com/visieai/specone#check-every-pull-request",
            "[audit] private_packages",
            "fix/secure-",
        ):
            with self.subTest(words=words):
                self.assertIn(words, MOVED)

    def test_README_SECURITY_AC02_no_overclaim(self) -> None:
        # DOCS-SITE-TIDY-AC03: neither the README section nor the moved one overclaims.
        for text in (SECTION, MOVED):
            for words in ("every vulnerability", "all vulnerabilities", "fully secure"):
                with self.subTest(words=words):
                    self.assertNotIn(words, text.lower())

    def test_README_SECURITY_AC02_names_each_fact(self) -> None:
        # DOCS-SITE-TIDY-AC03: the facts are in docs/security.md "Run the security check".
        lower = MOVED.lower()
        for pattern in (
            r"read-only reviewer",
            r"second pass .*reproduce",
            r"python, node and go",
            r"private registry",
            r"does not record",
            r"needs the network",
            r"offline",
            r"needs your reason",
            r"test that fails first",
            r"not committed",
            r"replaced \(or removed\), mitigated in code, or waived with a reason",
            r"sarif report",
            r"weekly",
            r"can miss problems",
        ):
            with self.subTest(pattern=pattern):
                self.assertRegex(lower, pattern)


class StartAC03(unittest.TestCase):
    """README-SECURITY-AC03: how to start it in each tool."""

    def test_README_SECURITY_AC03_command_per_tool_and_scope(self) -> None:
        self.assertIn("/specone:security [folder]", SECTION)
        self.assertIn("$specone-security", SECTION)
        self.assertIn("ask for the skill `specone-security`", SECTION)
        self.assertRegex(SECTION, r"whole project or one folder")
        self.assertIn("dependency check is always project-wide", SECTION)


class ExampleAC04(unittest.TestCase):
    """README-SECURITY-AC04: an example result in the shown format."""

    def one_block(self) -> list[str]:
        """The one `text` block (fails when there is not exactly one)."""
        blocks = text_blocks()
        self.assertEqual(len(blocks), 1, "not one text block")
        return blocks[0]

    def test_README_SECURITY_AC04_one_short_text_block(self) -> None:
        blocks = text_blocks()
        self.assertEqual(len(blocks), 1)
        self.assertLessEqual(len(blocks[0]), 12)
        self.assertRegex(
            blocks[0][0],
            r"^\d+ code issues? \(\d+ (critical|high|unknown|medium|low)[^)]*\) and "
            r"\d+ vulnerable packages? \([^)]*\)\.$",
        )

    def test_README_SECURITY_AC04_finding_and_advisory_with_lines(self) -> None:
        block = self.one_block()
        severity = r"(critical|high|unknown|medium|low)"
        self.assertTrue(any(re.match(rf"^F\d+ {severity} \S+:\d+ ", ln) for ln in block))
        self.assertTrue(
            any(re.match(rf"^GHSA-0000-0000-0000 {severity} \S+:\d+ ", ln) for ln in block)
        )
        self.assertGreaterEqual(sum(ln.startswith("Why it matters: ") for ln in block), 2)
        self.assertGreaterEqual(sum(ln.startswith("Fix: ") for ln in block), 2)

    def test_README_SECURITY_AC04_ends_with_open_item_and_next(self) -> None:
        block = self.one_block()
        self.assertIn("...", block)
        tail = block[block.index("...") + 1 :]
        self.assertGreaterEqual(len(tail), 2)
        self.assertIn("/specone:fix ", tail[-2])
        self.assertRegex(tail[-1], r"^Next: /specone:fix .+ \(\S+:\d+\)$")

    def test_README_SECURITY_AC04_placeholders_only(self) -> None:
        block = self.one_block()
        text = "\n".join(block)
        self.assertIn("example-lib", text)
        self.assertIn("sk_live_****", text)
        self.assertNotRegex(text, r"sk_live_[A-Za-z0-9]")
        self.assertEqual(set(re.findall(r"GHSA-[\w-]+", text)), {"GHSA-0000-0000-0000"})
