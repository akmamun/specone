"""Tests for DOCS-GAPS: the docs agree with the CLI and cover everyday situations.

AC01: eight audited doc items describe the CLI as it behaves.
AC02: docs/troubleshooting.md has an "Everyday situations" section, and its
      removal entry covers every path `specone init` creates.
AC03: docs/spec-format.md explains specs that name several apps.
AC04: every CLI module and subpackage is named in plugin/cli/ARCHITECTURE.md.

Files are read as plain text and normalized (line breaks, emphasis), so the
tests check meaning, not layout.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.git_support import git_env
from tests.support import copy_fixture, run_cli
from tests.test_fix_deps_init import table_row
from tests.test_smoke_docs import section, squash

REPO = Path(__file__).resolve().parents[3]
README = REPO / "README.md"
GUIDE = REPO / "docs" / "guide.md"
CLI_JSON = REPO / "docs" / "cli-json.md"
INSTALL = REPO / "docs" / "install.md"
SECURITY_DOC = REPO / "docs" / "security.md"
SECURITY_MD = REPO / "SECURITY.md"
TROUBLE = REPO / "docs" / "troubleshooting.md"
SPEC_FORMAT = REPO / "docs" / "spec-format.md"
ARCH = REPO / "plugin" / "cli" / "ARCHITECTURE.md"
SRC = REPO / "plugin" / "cli" / "src" / "specone"
REVIEW_README = REPO / "review" / "README.md"
ACTION = REPO / "review" / "action.yml"

FORBIDDEN_NETWORK = (
    "only network call",
    "only network code",
    "only command that uses the network",
)
STATES = (
    "draft",
    "spec_review",
    "approved",
    "planned",
    "implementing",
    "reviewing",
    "verifying",
    "done",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def plain(text: str) -> str:
    """Squashes text and drops Markdown emphasis and code marks."""
    return squash(re.sub(r"[`*]", "", text))


def blocks(text: str) -> list[str]:
    """Splits Markdown into paragraphs, list items and table rows."""
    out: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        starts_item = bool(re.match(r"^(- |\* |\d+\. |\|)", stripped))
        if not stripped or starts_item:
            if current:
                out.append("\n".join(current))
            current = [line] if stripped else []
            if stripped.startswith("|"):
                out.append(line)
                current = []
            continue
        current.append(line)
    if current:
        out.append("\n".join(current))
    return out


def row(text: str, first_cell: str) -> str:
    """Returns the cells of the row whose first cell is `first_cell`, joined, or ''."""
    return " | ".join(table_row(text, first_cell) or [])


def subsections(body: str) -> dict[str, str]:
    """Maps each `### ` heading inside a section to its body."""
    found: dict[str, str] = {}
    heading = None
    lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("### "):
            if heading is not None:
                found[heading] = "\n".join(lines)
            heading, lines = line[4:].strip(), []
        elif heading is not None:
            lines.append(line)
    if heading is not None:
        found[heading] = "\n".join(lines)
    return found


def everyday_entry(*words: str) -> str:
    """Returns the "Everyday situations" entry whose heading has all `words`."""
    body = section(read(TROUBLE), "## Everyday situations")
    for heading, text in subsections(body).items():
        if all(w in heading.lower() for w in words):
            return text
    return ""


def missing_modules(src: Path, notes: str) -> list[str]:
    """Returns the modules and subpackages of `src` not named in `notes`.

    Raises:
        AssertionError: when `src` holds no module at all.
    """
    names = [
        f"{p.name}"
        for p in sorted(src.glob("*.py"))
        if p.name not in {"__init__.py", "__main__.py"}
    ]
    names += [f"{p.name}/" for p in sorted(src.iterdir()) if (p / "__init__.py").is_file()]
    if not names:
        raise AssertionError(f"no module found in {src}")
    return [n for n in names if f"`{n}`" not in notes]


class DocsMatchCliTest(unittest.TestCase):
    """DOCS-GAPS-AC01: the docs match the CLI."""

    longMessage = False

    def test_DOCS_GAPS_AC01_item1_readme_no_ai_tool_runs_init_first(self) -> None:
        tip = next((b for b in blocks(read(README)) if "No AI tool?" in b), "")
        self.assertTrue(tip, "README has no 'No AI tool?' tip")
        text = plain(tip)
        self.assertIn("specone init", text, "item 1: tip does not name specone init")
        self.assertIn("specone new", text, "item 1: tip does not name specone new")
        self.assertLess(
            text.index("specone init"),
            text.index("specone new"),
            "item 1: specone init is not before specone new",
        )

    def test_DOCS_GAPS_AC01_item2_network_use_names_audit_and_approve_pr(self) -> None:
        places = {
            "SECURITY.md": [b for b in blocks(read(SECURITY_MD)) if "network" in b.lower()],
            "docs/security.md": [b for b in blocks(read(SECURITY_DOC)) if "network" in b.lower()],
            "docs/install.md": [section(read(INSTALL), "## Network use")],
            "docs/cli-json.md": [row(read(CLI_JSON), "`specone.audit/1`")],
            "ARCHITECTURE.md": [row(read(ARCH), "`audit.py`")],
        }
        for name, parts in places.items():
            with self.subTest(place=name):
                text = plain("\n".join(parts))
                self.assertTrue(text, f"item 2: {name} describes no network use")
                for needed in ("specone audit", "osv", "specone approve --pr", "github"):
                    self.assertIn(needed, text, f"item 2: {name} does not name {needed}")
                self.assertIn("`gh`", squash("\n".join(parts)), f"item 2: {name} lacks gh")
                for phrase in FORBIDDEN_NETWORK:
                    self.assertNotIn(phrase, text, f"item 2: {name} says '{phrase}'")

    def test_DOCS_GAPS_AC01_item3_handoff_row_names_takeover_and_by(self) -> None:
        text = row(read(CLI_JSON), "`specone.handoff/1`")
        self.assertTrue(text, "item 3: no specone.handoff/1 row")
        for flag in ("--takeover", "--by"):
            self.assertIn(flag, text, f"item 3: handoff row lacks {flag}")

    def test_DOCS_GAPS_AC01_item4_sarif_file_empty_in_analyze(self) -> None:
        readme_row = plain(row(read(REVIEW_README), "`sarif-file`"))
        lines = read(ACTION).splitlines()
        start = next((i for i, line in enumerate(lines) if line.strip() == "sarif-file:"), None)
        self.assertIsNotNone(start, "item 4: action.yml has no sarif-file output")
        assert start is not None
        description = next(
            (line for line in lines[start + 1 : start + 4] if "description:" in line), ""
        )
        for name, text in (("review/README.md", readme_row), ("action.yml", plain(description))):
            with self.subTest(place=name):
                self.assertIn("empty", text, f"item 4: {name} sarif-file not empty")
                self.assertIn("mode: analyze", text, f"item 4: {name} lacks mode: analyze")

    def test_DOCS_GAPS_AC01_item5_review_readme_explains_smoke_job(self) -> None:
        found = [
            plain(b)
            for b in blocks(read(REVIEW_README))
            if "smoke" in b.lower() and "SPECONE_REVIEW_SMOKE" in b
        ]
        self.assertTrue(found, "item 5: no smoke job text with SPECONE_REVIEW_SMOKE")
        text = " ".join(found)
        for needed in ("mode: analyze", "pull request", "true"):
            self.assertIn(needed, text, f"item 5: smoke job text lacks {needed}")

    def test_DOCS_GAPS_AC01_item6_guide_state_list_has_reviewing(self) -> None:
        lists = [
            plain(b)
            for b in blocks(read(GUIDE))
            if all(s in plain(b) for s in ("draft", "implementing", "verifying", "done"))
        ]
        self.assertTrue(lists, "item 6: the guide has no list of states")
        self.assertTrue(
            any(all(s in text for s in STATES) for text in lists),
            "item 6: the guide's list of states lacks reviewing or another state",
        )

    def test_DOCS_GAPS_AC01_item7_guide_files_list_reports(self) -> None:
        text = plain(section(read(GUIDE), "## The files"))
        for needed in (".specone/reports/", "generated reports", ".specone/.gitignore"):
            self.assertIn(needed, text, f"item 7: The files lacks {needed}")

    def test_DOCS_GAPS_AC01_item8_guide_stall_hours_not_written_and_read(self) -> None:
        guide = read(GUIDE)
        cells = table_row(guide, "`[agents]` `stall_hours`")
        self.assertTrue(cells, "item 8: no stall_hours row")
        assert cells is not None
        self.assertEqual(plain(cells[1]), "6 (not written)", "item 8: wrong stall_hours default")
        reads = [plain(b) for b in blocks(guide) if "the cli reads" in plain(b)]
        self.assertTrue(reads, "item 8: no sentence on what the CLI reads")
        sentence = reads[0].split("the cli reads", 1)[1].split("the skills read", 1)[0]
        self.assertIn("stall_hours", sentence, "item 8: CLI-reads sentence lacks stall_hours")


class EverydaySituationsTest(unittest.TestCase):
    """DOCS-GAPS-AC02: troubleshooting covers everyday situations."""

    longMessage = False

    ENTRIES: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
        (
            "1 remove",
            ("remove",),
            (
                ".specone/",
                "specone-*",
                "claude.md",
                ".claude/claude.md",
                "specone:rule",
                "agents.md",
                "## specone",
                ".claude/settings.json",
                "deny",
                "specs/features/",
                "keep",
                "install.md",
                "uninstall",
            ),
        ),
        ("2 cancel", ("cancel",), ("cancelled", "final", "new spec", "new id")),
        (
            "3 rename or split",
            ("rename", "split"),
            ("before approval", "after approval", "cancel", "never reused", "renumbered"),
        ),
        ("4 reopen", ("reopen",), ("specone state set <id> draft", "approve")),
        (
            "5 another machine",
            ("another machine",),
            ("commit", "push", "pull", "specone next <id>", ".specone/state/", "handoff"),
        ),
        ("6 re-tagged release", ("re-tagged",), ("uninstall", "install", "uv tool", "install.md")),
    )

    def test_DOCS_GAPS_AC02_troubleshooting_has_everyday_entries(self) -> None:
        self.assertTrue(
            section(read(TROUBLE), "## Everyday situations").strip(),
            "no Everyday situations section",
        )
        for name, words, needed in self.ENTRIES:
            with self.subTest(entry=name):
                raw = everyday_entry(*words)
                text = plain(raw)
                self.assertTrue(text, f"entry {name} is missing")
                for item in needed:
                    # plain() drops `*`, so a glob is looked up in the squashed raw text.
                    where = squash(raw) if "*" in item else text
                    self.assertIn(item, where, f"entry {name} lacks {item}")

    def test_DOCS_GAPS_AC02_reopen_entry_reapproves_through_spec_review(self) -> None:
        # DOCS-GAPS-AC02 item 4 (review F2): `specone approve` refuses outside
        # `spec_review`, so the re-approval goes through it.
        text = plain(everyday_entry("reopen"))
        self.assertIn("spec_review", text, "entry 4 reopen lacks spec_review")
        self.assertLess(
            text.index("specone state set <id> draft"),
            text.index("spec_review"),
            "entry 4 reopen: spec_review is not after draft",
        )

    def test_DOCS_GAPS_AC02_remove_entry_covers_init_paths(self) -> None:
        entry = everyday_entry("remove")
        named = [n.rstrip("/") for n in re.findall(r"`([^`]+)`", entry) if re.search(r"[/.*]", n)]
        self.assertTrue(named, "entry 1 names no path")
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_fixture("python-stdlib", Path(tmp))
            subprocess.run(["git", "init", "-q"], cwd=root, env=git_env(), check=True)
            code, out, _err = run_cli(
                ["--root", str(root), "init", "--dry-run", "--json", "--tools", "claude"]
            )
            self.assertEqual(code, 0, "init --dry-run failed")
            payload = json.loads(out)
        paths = [*payload["created"], *payload["updated"], *(t["path"] for t in payload["tools"])]
        self.assertTrue(paths, "init --dry-run lists no path")

        def covered(path: str) -> bool:
            path = path.rstrip("/")
            parts = path.split("/")
            prefixes = ["/".join(parts[: i + 1]) for i in range(len(parts))]
            return any(fnmatch.fnmatchcase(p, n) for n in named for p in prefixes)

        missing = [p for p in paths if not covered(p)]
        self.assertEqual(missing, [], f"entry 1 does not cover: {missing}")


class SeveralAppsTest(unittest.TestCase):
    """DOCS-GAPS-AC03: specs that name two apps are explained."""

    longMessage = False

    def test_DOCS_GAPS_AC03_app_row_explains_first_app(self) -> None:
        text = read(SPEC_FORMAT)
        app_row = row(text, "`app`")
        self.assertTrue(app_row, "no app row in spec-format.md")
        lines = text.splitlines()
        index = next(i for i, line in enumerate(lines) if table_row(line, "`app`"))
        after = lines[index:]
        end = next((i for i, line in enumerate(after) if not line.strip().startswith("|")), None)
        under = ""
        if end is not None:
            rest = blocks("\n".join(after[end:]))
            under = rest[0] if rest and "`app`" in rest[0] else ""
        candidates = [plain(app_row), plain(under)]
        needed = ("list", "red", "green", "verify", "first", "test", "check")
        self.assertTrue(
            any(all(n in c for n in needed) for c in candidates),
            "app row or paragraph under the table does not explain several apps",
        )


class ModulesNamedTest(unittest.TestCase):
    """DOCS-GAPS-AC04: every CLI module is named in the architecture notes."""

    longMessage = False

    def test_DOCS_GAPS_AC04_every_module_named(self) -> None:
        missing = missing_modules(SRC, read(ARCH))
        self.assertEqual(missing, [], f"not in ARCHITECTURE.md: {missing}")

    def test_DOCS_GAPS_AC04_no_module_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "__init__.py").write_text("", encoding="utf-8")
            with self.assertRaises(AssertionError):
                missing_modules(Path(tmp), "")

    def test_DOCS_GAPS_AC04_helper_names_missing_module_and_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            (src / "one.py").write_text("", encoding="utf-8")
            (src / "pkg").mkdir()
            (src / "pkg" / "__init__.py").write_text("", encoding="utf-8")
            (src / "templates").mkdir()
            self.assertEqual(missing_modules(src, "`one.py`"), ["pkg/"])


if __name__ == "__main__":
    unittest.main()
