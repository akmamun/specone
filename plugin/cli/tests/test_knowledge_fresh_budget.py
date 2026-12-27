"""Tests for the pattern budget and heading checks (spec: KNOWLEDGE-FRESH, AC04).

Fixture files use made-up text only; no fixture cites a source path, so
`knowledge_source_missing` never mixes into the checked warnings.
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

from tests.flow_support import spec_md, spec_rel
from tests.schema_check import check, load_schema
from tests.support import make_project, run_cli
from tests.test_knowledge import KnowledgeCase

REPO = Path(__file__).resolve().parents[3]
GUIDE = REPO / "docs" / "guide.md"
CLI_JSON = REPO / "docs" / "cli-json.md"

SPEC = "DEMO"
CONFIG = '[[apps]]\nname = "api"\npath = "services/api"\ntest = "pytest -q"\n'
APP = ".specone/knowledge/apps/api"
COMMON = ".specone/knowledge/common"
DEFAULT_BUDGET = 8000


def entry(title: str, words: int = 3) -> str:
    """Builds one pattern entry with a `## ` heading and a plain body.

    Args:
        title: The heading text.
        words: How many filler words the body holds.

    Returns:
        The entry text.
    """
    return f"## {title}\n\n- {'word ' * words}\n"


def tokens(*texts: str) -> int:
    """Returns the tokens of files together: characters / 4, rounded up."""
    return (sum(len(t) for t in texts) + 3) // 4


def sized(title: str, approx_tokens: int) -> str:
    """Builds a patterns file of about `approx_tokens` tokens.

    Args:
        title: The `# ` title of the file.
        approx_tokens: The wanted size in tokens.

    Returns:
        The file text.
    """
    return f"# {title}\n\n" + entry("A short way", words=approx_tokens * 4 // 5)


class BudgetCase(KnowledgeCase):
    """Runs `specone validate --json` with no IDs on a project of app `api`."""

    def validate(self, files: dict[str, str | bytes], config: str = CONFIG) -> list[dict[str, Any]]:
        """Returns the validate issues of a project.

        Args:
            files: The knowledge files.
            config: The config text.

        Returns:
            The issues.
        """
        root = self.project({spec_rel(SPEC): spec_md(SPEC, app="api"), **files}, config)
        _code, payload = self.cli(root, "validate")
        self.assertEqual(check(payload, load_schema("validate-1")), [], payload)
        return list(payload["issues"])

    def coded(self, issues: list[dict[str, Any]], code: str) -> list[dict[str, Any]]:
        """Returns the issues with the given code."""
        return [i for i in issues if i["code"] == code]


class OverBudgetAC04Test(BudgetCase):
    """KNOWLEDGE-FRESH-AC04: one `patterns_over_budget` warning per app over the budget."""

    def test_KNOWLEDGE_FRESH_AC04_all_pattern_files_together_over_budget_hint_merge(self) -> None:
        # KNOWLEDGE-FRESH-AC04: each file alone is under 8,000 tokens, both
        # together are over; the hint says to merge the per-spec files.
        main = sized("Patterns (api)", 5000)
        per_spec = sized("Patterns: OTHER-SPEC", 5000)
        issues = self.validate(
            {f"{APP}/patterns.md": main, f"{APP}/patterns/other-spec.md": per_spec}
        )
        found = self.coded(issues, "patterns_over_budget")
        self.assertEqual(len(found), 1, issues)
        warning = found[0]
        self.assertEqual(warning["severity"], "warning")
        text = f"{warning['file'] or ''} {warning['message']}"
        self.assertIn(APP, text)
        self.assertIn(str(tokens(main, per_spec)), warning["message"])
        self.assertIn(str(DEFAULT_BUDGET), warning["message"].replace(",", ""))
        hint = warning["hint"].lower()
        self.assertIn("merge", hint)
        self.assertIn("patterns.md", hint)
        self.assertTrue("shorten" in hint or "drop" in hint, hint)

    def test_KNOWLEDGE_FRESH_AC04_over_budget_without_per_spec_files_no_merge_hint(self) -> None:
        # KNOWLEDGE-FRESH-AC04: with only patterns.md the hint says to shorten
        # or drop entries, and does not say to merge.
        main = sized("Patterns (api)", 9000)
        issues = self.validate({f"{APP}/patterns.md": main})
        found = self.coded(issues, "patterns_over_budget")
        self.assertEqual(len(found), 1, issues)
        hint = found[0]["hint"].lower()
        self.assertNotIn("merge", hint)
        self.assertTrue("shorten" in hint or "drop" in hint, hint)

    def test_KNOWLEDGE_FRESH_AC04_budget_from_config_and_bad_value_falls_back(self) -> None:
        # KNOWLEDGE-FRESH-AC04: `[knowledge] patterns_token_budget` sets the
        # budget; a missing, non-integer or non-positive value means 8,000.
        main = sized("Patterns (api)", 2000)
        files: dict[str, str | bytes] = {f"{APP}/patterns.md": main}
        found = self.coded(
            self.validate(files, CONFIG + "\n[knowledge]\npatterns_token_budget = 1000\n"),
            "patterns_over_budget",
        )
        self.assertEqual(len(found), 1, found)
        self.assertIn("1000", found[0]["message"].replace(",", ""))
        for bad in ('"1000"', "0", "-5", "true", "1000.5"):
            with self.subTest(value=bad):
                config = CONFIG + f"\n[knowledge]\npatterns_token_budget = {bad}\n"
                self.assertEqual(
                    self.coded(self.validate(files, config), "patterns_over_budget"), []
                )
        big: dict[str, str | bytes] = {f"{APP}/patterns.md": sized("Patterns (api)", 9000)}
        config = CONFIG + "\n[knowledge]\npatterns_token_budget = 0\n"
        found = self.coded(self.validate(big, config), "patterns_over_budget")
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(DEFAULT_BUDGET), found[0]["message"].replace(",", ""))

    def test_KNOWLEDGE_FRESH_AC04_common_patterns_get_no_budget_check(self) -> None:
        # KNOWLEDGE-FRESH-AC04: the common folder's patterns.md is never
        # checked against the budget.
        issues = self.validate({f"{COMMON}/patterns.md": sized("Patterns", 9000)})
        self.assertEqual(self.coded(issues, "patterns_over_budget"), [])


class HeadingAC04Test(BudgetCase):
    """KNOWLEDGE-FRESH-AC04: bad pattern headings are `pattern_heading_bad` warnings."""

    def test_KNOWLEDGE_FRESH_AC04_odd_backticks_and_long_headings_in_app_and_common(self) -> None:
        # KNOWLEDGE-FRESH-AC04: an odd backtick count or more than 80
        # characters after `## ` warns with file and line, in the app's
        # patterns.md, its patterns/*.md and the common patterns.md.
        long_title = "L" * 81
        ok_title = "K" * 80
        app_main = "# Patterns (api)\n\n" + entry("Use `a` and `b` well") + entry("Odd `tick here")
        per_spec = "# Patterns: OTHER-SPEC\n\n" + entry(long_title)
        common = "# Patterns\n\n" + entry(ok_title) + entry("Three ` ` ` ticks")
        files: dict[str, str | bytes] = {
            f"{APP}/patterns.md": app_main,
            f"{APP}/patterns/other-spec.md": per_spec,
            f"{COMMON}/patterns.md": common,
        }
        found = self.coded(self.validate(files), "pattern_heading_bad")
        got = sorted((i["file"], i["line"], i["severity"]) for i in found)

        def line_of(text: str, title: str) -> int:
            return text.splitlines().index(f"## {title}") + 1

        want = sorted(
            [
                (f"{APP}/patterns.md", line_of(app_main, "Odd `tick here"), "warning"),
                (f"{APP}/patterns/other-spec.md", line_of(per_spec, long_title), "warning"),
                (f"{COMMON}/patterns.md", line_of(common, "Three ` ` ` ticks"), "warning"),
            ]
        )
        self.assertEqual(got, want, found)

    def test_KNOWLEDGE_FRESH_AC04_starter_placeholder_heading_not_flagged(self) -> None:
        # KNOWLEDGE-FRESH-AC04: the starter's `<...>` placeholder entry is not
        # a pattern, so it is not checked.
        main = "# Patterns (api)\n\n" + entry("<" + "x" * 90 + " `>")
        self.assertEqual(
            self.coded(self.validate({f"{APP}/patterns.md": main}), "pattern_heading_bad"), []
        )


class ContextBudgetAC04Test(KnowledgeCase):
    """KNOWLEDGE-FRESH-AC04: pattern files get no `file_over_budget` from `specone context`."""

    def test_KNOWLEDGE_FRESH_AC04_3000_token_patterns_give_no_file_over_budget(self) -> None:
        # KNOWLEDGE-FRESH-AC04: a 3,000-token patterns.md (and patterns/*.md)
        # gives no file_over_budget; another knowledge file of that size does.
        big = sized("Patterns (api)", 3000)
        self.assertGreater(tokens(big), 1500)
        files: dict[str, str | bytes] = {
            spec_rel(SPEC): spec_md(SPEC, app="api"),
            f"{APP}/patterns.md": big,
            f"{APP}/patterns/other-spec.md": big,
            f"{APP}/lessons.md": big,
            f"{COMMON}/patterns.md": big,
        }
        root = self.project(files, CONFIG)
        code, payload = self.cli(root, "context", SPEC)
        self.assertEqual(code, 0, payload)
        warned = {w["file"] for w in payload["warnings"] if w["code"] == "file_over_budget"}
        self.assertIn(f"{APP}/lessons.md", warned)
        for rel in (f"{APP}/patterns.md", f"{APP}/patterns/other-spec.md", f"{COMMON}/patterns.md"):
            with self.subTest(file=rel):
                self.assertNotIn(rel, warned)


class InitAC04Test(KnowledgeCase):
    """KNOWLEDGE-FRESH-AC04: `specone init` reads `patterns_token_budget` as a real setting."""

    def test_KNOWLEDGE_FRESH_AC04_init_gives_no_unread_setting_for_patterns_budget(self) -> None:
        # KNOWLEDGE-FRESH-AC04: the new key is read by validate, so init's
        # unread-setting warnings never name it.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        config = "[knowledge]\nfile_token_budget = 1500\npatterns_token_budget = 6000\n"
        root = make_project(
            tmp, {"pyproject.toml": '[project]\nname = "proj"\n', ".specone/config.toml": config}
        )
        code, out, _err = run_cli(["--root", str(root), "init", "--json"])
        self.assertEqual(code, 0, out)
        payload = json.loads(out)
        unread = [w["message"] for w in payload["warnings"] if w["code"] == "unread_setting"]
        self.assertEqual([m for m in unread if "patterns_token_budget" in m], [], unread)


def flat(text: str) -> str:
    """Collapses whitespace so doc checks ignore line breaks."""
    return re.sub(r"\s+", " ", text)


class DocsAC04Test(KnowledgeCase):
    """KNOWLEDGE-FRESH-AC04: the docs name the new key and codes."""

    def test_KNOWLEDGE_FRESH_AC04_guide_names_patterns_budget_next_to_file_budget(self) -> None:
        rows = [
            ln for ln in GUIDE.read_text(encoding="utf-8").splitlines() if "file_token_budget" in ln
        ]
        self.assertTrue(rows, "docs/guide.md does not name file_token_budget")
        self.assertTrue(
            any("patterns_token_budget" in r and "8000" in r.replace(",", "") for r in rows),
            "docs/guide.md: no file_token_budget row names patterns_token_budget and 8000",
        )

    def test_KNOWLEDGE_FRESH_AC04_cli_json_validate_row_names_codes(self) -> None:
        rows = [
            flat(ln)
            for ln in CLI_JSON.read_text(encoding="utf-8").splitlines()
            if ln.startswith("| `specone.validate/1`")
        ]
        self.assertEqual(len(rows), 1, "docs/cli-json.md: one specone.validate/1 row expected")
        for code in ("knowledge_source_moved", "patterns_over_budget", "pattern_heading_bad"):
            with self.subTest(code=code):
                self.assertIn(code, rows[0])
