"""Tests for LOOP-SPEED: a faster agent loop without dropping checks.

AC01 and AC07 run the CLI in-process on temporary projects. AC02 to AC06
check the skill texts and their portable copies after whitespace is
collapsed (meaning, not layout), and the repo files the ACs name.
"""

from __future__ import annotations

import re
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import workflow
from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.support import PY, make_project
from tests.test_plugin_files import normalize

REPO = Path(__file__).resolve().parents[3]
SKILLS = REPO / "plugin" / "skills"
TEMPLATES = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
SPEC = "DEMO"
APP_DIR = ".specone/knowledge/apps/api"
CONFIG = '[[apps]]\nname = "api"\npath = "services/api"\ntest = "true"\n'


def texts(skill: str, part: str) -> dict[str, str]:
    """Returns a skill part and its portable copy, whitespace collapsed.

    Args:
        skill: The skill folder name, such as `done`.
        part: The file in it, such as `knowledge.md`.

    Returns:
        The two normalized texts by their repo-relative path.
    """
    found = {}
    for path in (SKILLS / skill / part, TEMPLATES / f"specone-{skill}" / part):
        text = path.read_text(encoding="utf-8").replace("\u2019", "'")
        found[path.relative_to(REPO).as_posix()] = normalize(text)
    return found


def section(text: str, start: str, end: str | None = None) -> str:
    """Returns the part of a normalized text from `start` up to `end`."""
    if start not in text:
        raise AssertionError(f"{start!r} not found")
    begin = text.index(start)
    stop = text.find(end, begin + len(start)) if end else -1
    return text[begin:] if stop < 0 else text[begin:stop]


def pattern_file(tokens: int) -> str:
    """Builds a patterns.md of exactly `tokens` tokens (characters / 4)."""
    head = "# Patterns (api)\n\n## A way\n\n- "
    return head + "w" * (tokens * 4 - len(head) - 1) + "\n"


class Case(unittest.TestCase):
    """Temporary projects with the spec `DEMO` of app `api`."""

    def project(self, files: dict[str, str] | None = None, config: str = CONFIG) -> Path:
        """Writes a project.

        Args:
            files: More files.
            config: The config text.

        Returns:
            The project root.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        base = {
            spec_rel(SPEC): spec_md(SPEC, app="api"),
            ".specone/config.toml": config,
            "services/api/README.md": "api\n",
        }
        base.update(files or {})
        return make_project(tmp, base)

    def cli(self, root: Path, *args: str) -> tuple[int, dict[str, Any]]:
        """Runs a command with `--root` and JSON output."""
        return json_out([*args, "--root", str(root)])


class RecordBudgetAC01Test(Case):
    """LOOP-SPEED-AC01: the record is refused while the app is over budget."""

    FORMS = (("--summary", "learned"), ("--nothing-new", "--reason", "none"))

    def test_LOOP_SPEED_AC01_over_budget_refuses_both_forms(self) -> None:
        files = {
            f"{APP_DIR}/patterns.md": pattern_file(60),
            f"{APP_DIR}/patterns/demo.md": "## B\n\n- " + "x" * 30 + "\n",
            ".specone/config.toml": CONFIG + "\n[knowledge]\npatterns_token_budget = 50\n",
        }
        root = self.project(files, files[".specone/config.toml"])
        for form in self.FORMS:
            with self.subTest(form=form[0]):
                code, payload = self.cli(root, "knowledge", "record", SPEC, *form)
                self.assertEqual(code, 1, payload)
                message = str(payload.get("error"))
                for part in ("patterns_over_budget", APP_DIR, "70", "50", "patterns.md"):
                    self.assertIn(part, message)
                self.assertIn("record again", message)
                self.assertRegex(message, r"(?i)merge")
                self.assertRegex(message, r"(?i)shorten")
                self.assertFalse((root / spec_rel(SPEC, "state.json")).exists())

    def test_LOOP_SPEED_AC01_at_budget_or_no_files_or_common_records(self) -> None:
        big_common = "# Patterns\n\n## C\n\n- " + "c" * 40000 + "\n"
        cases = {
            "at budget": {f"{APP_DIR}/patterns.md": pattern_file(8000)},
            "no pattern files": {},
            "common only": {".specone/knowledge/common/patterns.md": big_common},
        }
        for name, files in cases.items():
            with self.subTest(case=name):
                root = self.project(files)
                write_state(root, SPEC, state="verifying")
                code, payload = self.cli(root, "knowledge", "record", SPEC, "--summary", "x")
                self.assertEqual(code, 0, payload)
                self.assertEqual(payload["knowledge"]["summary"], "x")

    def test_LOOP_SPEED_AC01_cli_json_names_the_refusal(self) -> None:
        row = next(
            line
            for line in (REPO / "docs" / "cli-json.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("| `specone.knowledge/1`")
        )
        self.assertIn("patterns_over_budget", row)


class DoneBudgetAC02Test(unittest.TestCase):
    """LOOP-SPEED-AC02: the done step checks the pattern budget after writing."""

    def test_LOOP_SPEED_AC02_validate_again_merge_and_three_rounds(self) -> None:
        for rel, text in texts("done", "knowledge.md").items():
            with self.subTest(copy=rel):
                start = "After writing the knowledge files (new entries"
                part = section(text, start, "Record the step")
                self.assertIn("`replace` and `drop`", part)
                self.assertIn("`specone validate --json` again", part)
                self.assertIn("`patterns_over_budget`", part)
                self.assertIn("`# Patterns (<app>)`", part)
                for word in ("merge", "shorten", "drop repeated", "superseded", "approved AC"):
                    self.assertIn(word, part)
                self.assertIn("remove each merged per-spec file", part)
                self.assertIn("at most 3 rounds", part)
                self.assertLess(text.index("at most 3 rounds"), text.index("Record the step"))

    def test_LOOP_SPEED_AC02_blocked_question_and_default_place(self) -> None:
        question = (
            '"Patterns for <app> are <tokens> tokens, over the <budget> budget. Drop the '
            "entries I name, or raise `[knowledge] patterns_token_budget`? Recommended: "
            '<one, with a reason>"'
        )
        for rel, text in texts("done", "knowledge.md").items():
            with self.subTest(copy=rel):
                self.assertIn("after 3 rounds, return `blocked`", text)
                self.assertIn(question, text)
                self.assertIn("`patterns/<spec-id-lower>.md`", text)


class RepoPatternTestAC03Test(unittest.TestCase):
    """LOOP-SPEED-AC03: the repo test no longer refuses per-spec pattern files."""

    def test_LOOP_SPEED_AC03_per_spec_check_removed_others_kept(self) -> None:
        from tests import test_knowledge_fresh_repo as repo_test

        names = {n for n in dir(repo_test.KnowledgeFreshRepoTest) if n.startswith("test_")}
        self.assertNotIn("test_ac03_no_per_spec_pattern_files_left", names)
        for kept in (
            "test_ac03_each_patterns_md_starts_with_app_heading",
            "test_ac03_validate_lists_no_pattern_warnings",
            "test_ac03_no_merge_command_or_schema",
        ):
            self.assertIn(kept, names)


class LintBeforeGreenAC04Test(unittest.TestCase):
    """LOOP-SPEED-AC04: lint and typecheck run before the green run."""

    def test_LOOP_SPEED_AC04_step_8_points_to_the_rule(self) -> None:
        for rel, text in texts("implement", "SKILL.md").items():
            with self.subTest(copy=rel):
                step = section(text, "8. **Green run.**", "9. **Move on.**")
                self.assertIn("**Lint and typecheck**", step)
                self.assertLess(step.index("**Lint and typecheck**"), step.index("--phase green"))

    def test_LOOP_SPEED_AC04_rule_and_fix_mode(self) -> None:
        for rel, text in texts("implement", "when-stuck.md").items():
            with self.subTest(copy=rel):
                rule = section(text, "## Lint and typecheck", "## ")
                for part in (
                    "`app.lint`",
                    "`app.typecheck`",
                    "`specone context <ID> --json`",
                    "once from the app folder",
                    "not through `specone testrun`",
                    "no run is recorded",
                    "fresh implementer fixes a non-test file",
                    "fresh test-writer fixes a test file",
                    "without changing what a test checks",
                    "one round is one run of each set command",
                    "a command that cannot start fails the round",
                    "after 3 failed rounds",
                    "stop in `implementing`",
                    "unset command is skipped without a message",
                ):
                    self.assertIn(part, rule)
                fix = section(text, "## Fix mode", "## Without")
                self.assertIn("**Lint and typecheck**", fix)
                self.assertLess(fix.index("**Lint and typecheck**"), fix.index("--phase green"))

    def test_LOOP_SPEED_AC04_repo_config_sets_cli_lint_and_typecheck(self) -> None:
        config = tomllib.loads((REPO / ".specone" / "config.toml").read_text(encoding="utf-8"))
        cli = next(app for app in config["apps"] if app["name"] == "cli")
        self.assertEqual(cli.get("lint"), "make -C ../.. lint")
        self.assertEqual(cli.get("typecheck"), "make -C ../.. typecheck")


class ReviewAsksAC05Test(unittest.TestCase):
    """LOOP-SPEED-AC05: a review fix that adds behavior asks once."""

    QUESTION = (
        '"<id>: the fix adds <behavior>, which no AC names. Fix it and name it in '
        '<AC-ID>? Recommended: yes"'
    )

    def test_LOOP_SPEED_AC05_decide_asks_in_the_same_batch(self) -> None:
        for rel, text in texts("review", "findings.md").items():
            with self.subTest(copy=rel):
                decide = section(text, "## Decide", "## What to ask")
                self.assertIn(self.QUESTION, decide)
                self.assertIn("a new AC ID when no AC fits", decide)
                self.assertIn("same question batch", decide)
                self.assertIn("never fixed silently", decide)
                self.assertIn('`next: "spec"` with the finding ID and the behavior', decide)
                self.assertIn("an AC already names is fixed without a question", decide)
                self.assertIn("fix it or change the spec", decide)

    def test_LOOP_SPEED_AC05_reopen_adds_the_behavior(self) -> None:
        for rel, text in texts("spec", "reopen.md").items():
            with self.subTest(copy=rel):
                self.assertRegex(
                    text,
                    r"review \"fix it and name it\" answer.{0,200}add the behavior to that AC"
                    r".{0,200}`specone amend <ID> --note -`",
                )
                self.assertIn("test-first under the amended AC", text)


class NoBehaviorGreenAC06Test(unittest.TestCase):
    """LOOP-SPEED-AC06: a no-behavior fix runs only the spec's own tests."""

    CALL = "`specone testrun <ID> --phase green --json`"

    def test_LOOP_SPEED_AC06_fix_steps_run_spec_scoped_green(self) -> None:
        for skill, part, start in (
            ("implement", "when-stuck.md", "## Fix mode"),
            ("verify", "failures.md", "5. **Fix**"),
        ):
            for rel, text in texts(skill, part).items():
                with self.subTest(copy=rel):
                    step = section(text, start, "## ")
                    self.assertIn(self.CALL, step)
                    self.assertIn("no `--cmd`", step)
                    self.assertNotIn("--skip-proven", step)
                    self.assertNotIn('"skipped": "proven"', step)

    def test_LOOP_SPEED_AC06_no_green_run_skips_proven(self) -> None:
        pattern = re.compile(r"--phase green[^`]*--skip-proven")
        found = [
            path.relative_to(REPO).as_posix()
            for root in (SKILLS, TEMPLATES)
            for path in sorted(root.rglob("*.md"))
            if pattern.search(normalize(path.read_text(encoding="utf-8")))
        ]
        self.assertEqual(found, [])


class AppTimeoutAC07Test(Case):
    """LOOP-SPEED-AC07: the app's `timeout_s` sets the testrun limit."""

    def limit(self, config: str, *extra: str) -> tuple[int, Any]:
        """Runs a green testrun with `_execute` stubbed and returns its timeout.

        Args:
            config: The config text.
            *extra: More testrun arguments.

        Returns:
            The exit code and the timeout `_execute` got (None when not called).
        """
        root = self.project(config=config)
        write_state(root, SPEC, state="implementing")
        seen: list[int] = []

        def fake(_command: str, _cwd: Path, timeout: int) -> tuple[int | None, bool, str]:
            seen.append(timeout)
            return 0, False, "ok\n"

        with mock.patch.object(workflow, "_execute", fake):
            code, _payload = self.cli(root, "testrun", SPEC, "--phase", "green", *extra)
        return code, (seen[0] if seen else None)

    def test_LOOP_SPEED_AC07_timeout_s_used_and_flag_wins(self) -> None:
        config = CONFIG + "timeout_s = 1800\n"
        self.assertEqual(self.limit(config), (0, 1800))
        self.assertEqual(self.limit(config, "--timeout", "30"), (0, 30))
        self.assertEqual(self.limit(CONFIG), (0, 900))

    def test_LOOP_SPEED_AC07_bad_timeout_s_is_a_config_error(self) -> None:
        for value in ("true", "0", '"60"', "1.5", "-5"):
            with self.subTest(value=value):
                root = self.project(config=CONFIG + f"timeout_s = {value}\n")
                code, payload = self.cli(root, "testrun", SPEC, "--phase", "verify")
                self.assertEqual(code, 1, payload)
                message = str(payload.get("error"))
                self.assertIn("timeout_s", message)
                self.assertIn('"api"', message)

    def test_LOOP_SPEED_AC07_timed_out_run_still_fails(self) -> None:
        root = self.project(config=CONFIG + "timeout_s = 1\n")
        write_state(root, SPEC, state="implementing")
        slow = f'{PY} -c "import time; time.sleep(5)"'  # portable to Windows
        argv = ["testrun", SPEC, "--phase", "green", "--cmd", slow]
        code, payload = self.cli(root, *argv)
        self.assertEqual(code, 1, payload)
        self.assertTrue(payload["run"]["timed_out"])

    def test_LOOP_SPEED_AC07_repo_config_and_docs(self) -> None:
        config = tomllib.loads((REPO / ".specone" / "config.toml").read_text(encoding="utf-8"))
        cli = next(app for app in config["apps"] if app["name"] == "cli")
        self.assertEqual(cli.get("timeout_s"), 1800)
        guide = normalize((REPO / "docs" / "guide.md").read_text(encoding="utf-8"))
        self.assertIn("| `[[apps]]` `timeout_s` |", guide)
        row = next(
            line
            for line in (REPO / "docs" / "cli-json.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("| `specone.testrun/1`")
        )
        self.assertIn("timeout_s", row)
        contributing = normalize((REPO / "CONTRIBUTING.md").read_text(encoding="utf-8"))
        for text in (guide, contributing):
            self.assertRegex(text, r"test slot.{0,200}before `specone testrun`")
            self.assertRegex(text, r"never inside `--cmd`.{0,120}counts toward the timeout")


if __name__ == "__main__":
    unittest.main()
