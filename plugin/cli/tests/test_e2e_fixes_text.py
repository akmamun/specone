"""Tests for E2E-FIXES-AC08: help, docs and reports say what they mean.

- `specone help [cmd]` is an alias of `specone [cmd] --help`, not a command;
  docs/cli-json.md says `--help` prints text even with `--json`.
- A framework with no resolved version shows its declared constraint or
  `unpinned`; one dependency reads `1 dependency`; the spec template has no
  `D00nn` references and uses the local date.
- The `specone status` text table has no `SPEC STATUS` column.

Doc text is normalized (whitespace, line breaks) so the tests check meaning,
not layout.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import tempfile
import time
import unittest
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from tests.support import make_project, run_cli

REPO = Path(__file__).resolve().parents[3]
CLI_JSON = REPO / "docs" / "cli-json.md"
STACK_MD = ".specone/knowledge/apps/{app}/stack.md"


def squash(text: str) -> str:
    """Joins lines and collapses whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str) -> list[str]:
    """Splits normalized doc text into sentences and table cells."""
    return [s for s in re.split(r"(?<=\.)\s|\|", squash(text)) if s.strip()]


@contextmanager
def local_zone(name: str) -> Iterator[None]:
    """Sets the process time zone (POSIX `TZ`) inside the block."""
    old = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = old
        time.tzset()


class TextCase(unittest.TestCase):
    """Shared helpers."""

    def tmp(self) -> Path:
        """Returns a fresh temporary folder, removed after the test."""
        return Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def project(self, files: Mapping[str, str]) -> Path:
        """Writes a project into a temporary folder."""
        return make_project(self.tmp(), files)


class HelpAliasTest(TextCase):
    """E2E-FIXES-AC08 (first Then): `help` is an alias of `--help`."""

    def test_E2E_FIXES_AC08_help_prints_top_level_help(self) -> None:
        # E2E-FIXES-AC08: `specone help` prints the same text as `specone --help`,
        # and `help` is not listed as a command.
        want = run_cli(["--help"])
        got = run_cli(["help"])
        self.assertEqual(got[0], 0, got)
        self.assertEqual(got[1], want[1])
        self.assertNotRegex(want[1], r"(?m)^\s+help\s", "help listed as a command")
        code, out, _ = run_cli(["--version", "--json"])
        self.assertEqual(code, 0, out)
        self.assertNotIn("help", json.loads(out)["commands"])

    def test_E2E_FIXES_AC08_help_command_and_unknown(self) -> None:
        # E2E-FIXES-AC08: `specone help <command>` equals `<command> --help`;
        # `help <unknown>` exits 2 with the same error as `<unknown> --help`.
        want = run_cli(["status", "--help"])
        got = run_cli(["help", "status"])
        self.assertEqual(got[0], 0, got)
        self.assertEqual(got[1], want[1])
        want = run_cli(["nosuchcmd", "--help"])
        got = run_cli(["help", "nosuchcmd"])
        self.assertEqual(want[0], 2, want)
        self.assertEqual(got[0], 2, got)
        self.assertEqual(got[2], want[2])

    def test_E2E_FIXES_AC08_cli_json_says_help_is_text(self) -> None:
        # E2E-FIXES-AC08: docs/cli-json.md says `--help` prints text even with `--json`.
        text = CLI_JSON.read_text(encoding="utf-8")
        hits = [
            s
            for s in sentences(text)
            if "--help" in s and "--json" in s and re.search(r"\btext\b", s)
        ]
        self.assertTrue(hits, "docs/cli-json.md does not say --help prints text with --json")


class StackTextTest(TextCase):
    """E2E-FIXES-AC08 (first And): framework versions and the dependency count."""

    def detect(self, root: Path) -> tuple[str, str]:
        """Runs `stack detect --write` and returns its text and the app's stack.md."""
        code, out, err = run_cli(["stack", "detect", "--write", "--root", str(root)])
        self.assertEqual(code, 0, (out, err))
        files = list((root / ".specone/knowledge/apps").glob("*/stack.md"))
        self.assertEqual(len(files), 1, files)
        return out, files[0].read_text(encoding="utf-8")

    def test_E2E_FIXES_AC08_framework_shows_constraint_and_one_dependency(self) -> None:
        # E2E-FIXES-AC08: an unresolved framework shows its declared constraint,
        # never `-`; one dependency reads `1 dependency`.
        root = self.project(
            {"package.json": '{"name": "web", "dependencies": {"express": "^4.18.0"}}\n'}
        )
        out, stack_md = self.detect(root)
        for where, text in (("detect text", out), ("stack.md", stack_md)):
            flat = squash(text)
            self.assertIn("express ^4.18.0", flat, where)
            self.assertNotIn("express -", flat, where)
            self.assertRegex(flat, r"\b1 dependency\b", where)
            self.assertNotIn("1 dependencies", flat, where)

    def test_E2E_FIXES_AC08_framework_without_constraint_is_unpinned(self) -> None:
        # E2E-FIXES-AC08: a framework with no resolved version and no constraint
        # shows `unpinned`, never `-`.
        root = self.project({"requirements.txt": "fastapi\n"})
        out, stack_md = self.detect(root)
        for where, text in (("detect text", out), ("stack.md", stack_md)):
            flat = squash(text)
            self.assertIn("fastapi unpinned", flat, where)
            self.assertNotIn("fastapi -", flat, where)


class TemplateTest(TextCase):
    """E2E-FIXES-AC08 (first And): the new-spec template."""

    def new_spec(self, root: Path) -> str:
        """Runs `specone new` and returns the spec text."""
        code, out, err = run_cli(
            ["new", "LOGIN", "--title", "Sign in", "--owner", "anna", "--root", str(root)]
        )
        self.assertEqual(code, 0, (out, err))
        return (root / "specs/features/login/spec.md").read_text(encoding="utf-8")

    def test_E2E_FIXES_AC08_template_has_no_decision_refs(self) -> None:
        # E2E-FIXES-AC08: a new spec's template has no `D00nn` references.
        text = self.new_spec(self.project({}))
        self.assertEqual(re.findall(r"\bD\d{4}\b", text), [])

    @unittest.skipUnless(hasattr(time, "tzset"), "needs time.tzset (POSIX)")
    def test_E2E_FIXES_AC08_template_uses_local_date(self) -> None:
        # E2E-FIXES-AC08: `last_reviewed` and the History date are the local date
        # (as `specone amend` writes), not the UTC date. The zone is picked so the
        # local date differs from the UTC date right now.
        utc = datetime.datetime.now(datetime.UTC)
        if utc.hour >= 10:
            zone, offset = "Etc/GMT-14", 14  # UTC+14
        else:
            zone, offset = "Etc/GMT+12", -12  # UTC-12
        local = (utc + datetime.timedelta(hours=offset)).date().isoformat()
        self.assertNotEqual(local, utc.date().isoformat())
        root = self.project({})
        with local_zone(zone):
            text = self.new_spec(root)
        self.assertIn(f"last_reviewed: {local}\n", text)
        self.assertIn(f"- {local}: Created.", text)


class StatusTableTest(TextCase):
    """E2E-FIXES-AC08 (second And): the status text table."""

    def test_E2E_FIXES_AC08_status_text_has_no_spec_status_column(self) -> None:
        # E2E-FIXES-AC08: columns are ID, STATE, LANE, TESTED, WAITING FOR;
        # `--json` keeps `status`.
        root = self.project({})
        code, out, err = run_cli(["new", "LOGIN", "--title", "Sign in", "--root", str(root)])
        self.assertEqual(code, 0, (out, err))
        code, out, err = run_cli(["status", "--root", str(root)])
        self.assertEqual(code, 0, (out, err))
        header = re.split(r"\s{2,}", out.splitlines()[0].strip())
        self.assertEqual(header, ["ID", "STATE", "LANE", "TESTED", "WAITING FOR"])
        code, out, _ = run_cli(["status", "--root", str(root), "--json"])
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["specs"][0]["status"], "draft")

    def test_E2E_FIXES_AC08_cli_json_status_row_drops_column(self) -> None:
        # E2E-FIXES-AC08: the status line in docs/cli-json.md follows.
        rows = [
            line
            for line in CLI_JSON.read_text(encoding="utf-8").splitlines()
            if line.startswith("| `specone.status/1`")
        ]
        self.assertEqual(len(rows), 1, rows)
        self.assertNotIn("SPEC STATUS", rows[0])


if __name__ == "__main__":
    unittest.main()
