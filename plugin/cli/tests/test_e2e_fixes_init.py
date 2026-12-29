"""Tests for the init fixes of the end-to-end sweep (spec: E2E-FIXES, AC02 and AC03).

`specone init` runs in process through `run_cli` in temporary folders. The
code under test is reached only through the CLI, so missing behavior shows up
as an assertion failure, not as an import error.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

from tests.git_support import commit_all, git, git_env
from tests.support import run_cli

SETTINGS = ".claude/settings.json"
DRIVER_KEY = "merge.specone-state.driver"
KEPT = re.compile(r"^kept (\d+) files and (\d+) skills unchanged$")
KEPT_FILES = re.compile(r"^kept (\d+) files unchanged$")
KEPT_ANY = re.compile(r"^kept \d+ (files?|skills?)\b.*unchanged$")
GUIDANCE = (
    "developers.openai.com/codex/cli",
    "docs.github.com/en/copilot",
    "codex completion <shell>",
    "copilot completion <shell>",
    "Shell completion:",
)


@contextmanager
def project(*, in_git: bool, files: dict[str, str] | None = None) -> Iterator[Path]:
    """Creates a temporary project, a git repository when `in_git`.

    Args:
        in_git: Whether to run `git init` in it.
        files: Extra files to write (relative path to text).

    Yields:
        The resolved project root.
    """
    with tempfile.TemporaryDirectory() as name:
        root = Path(name).resolve() / "proj"
        root.mkdir()
        for rel, text in (files or {}).items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        if in_git:
            git(root, "init", "-q", "-b", "main")
        yield root


class InitTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))

    def text(self, root: Path, *extra: str) -> list[str]:
        """Runs `specone init` with the text report; returns its lines."""
        code, out, err = run_cli(["--root", str(root), "init", *extra])
        self.assertEqual(code, 0, out + err)
        return out.splitlines()

    def payload(self, root: Path, *extra: str) -> dict[str, Any]:
        """Runs `specone init --json`; returns the payload."""
        code, out, err = run_cli(["--root", str(root), "init", "--json", *extra])
        self.assertEqual(code, 0, out + err)
        data: dict[str, Any] = json.loads(out)
        return data

    @staticmethod
    def commit_lines(lines: list[str]) -> list[str]:
        return [ln for ln in lines if "commit: " in ln]

    @staticmethod
    def git_add(lines: list[str]) -> list[str]:
        line = next((ln for ln in lines if "commit: git add " in ln), "")
        return line.split("commit: git add ", 1)[1].split() if line else []


# ---------------------------------------------------------------- AC02


class CommitStepTests(InitTestBase):
    """E2E-FIXES-AC02: the commit step names what init wrote, only when there is work."""

    def test_E2E_FIXES_AC02_git_add_names_created_or_updated_claude_settings(self) -> None:
        # E2E-FIXES-AC02 Then: `.claude/settings.json` is in the git add step when
        # init created it or updated it, in the text and in `--json` `commit`.
        old = json.dumps({"permissions": {"deny": []}})
        for case, files, action in (
            ("created", {"app.py": "print(1)\n"}, "created"),
            ("updated", {"app.py": "print(1)\n", SETTINGS: old}, "updated"),
        ):
            with self.subTest(case=case), project(in_git=True, files=files) as root:
                lines = self.text(root, "--tools", "claude")
                self.assertIn(f"{action} {SETTINGS}", lines)
                self.assertIn(SETTINGS, self.git_add(lines), "\n".join(lines))
            with self.subTest(case=f"{case} json"), project(in_git=True, files=files) as root:
                data = self.payload(root, "--tools", "claude")
                self.assertIsNotNone(data["commit"])
                self.assertIn(SETTINGS, str(data["commit"]).split())

    def test_E2E_FIXES_AC02_no_commit_step_outside_git(self) -> None:
        # E2E-FIXES-AC02 And: outside a git work tree there is no `commit:` step;
        # `--json` `commit` is null.
        with project(in_git=False, files={"app.py": "print(1)\n"}) as root:
            lines = self.text(root, "--tools", "claude")
            self.assertEqual(self.commit_lines(lines), [], "\n".join(lines))
        with project(in_git=False, files={"app.py": "print(1)\n"}) as root:
            self.assertIsNone(self.payload(root)["commit"])

    def test_E2E_FIXES_AC02_no_commit_step_when_nothing_named_changed(self) -> None:
        # E2E-FIXES-AC02 And: inside git the step is printed only when
        # `git status --porcelain` lists a path it names; after a commit of
        # everything init wrote, a re-run prints none and `commit` is null.
        with project(in_git=True, files={"app.py": "print(1)\n"}) as root:
            first = self.text(root, "--tools", "claude")
            self.assertEqual(len(self.commit_lines(first)), 1, "\n".join(first))
            commit_all(root, "chore: specone init")
            again = self.text(root, "--tools", "claude")
            self.assertEqual(self.commit_lines(again), [], "\n".join(again))
            self.assertIsNone(self.payload(root, "--tools", "claude")["commit"])
            # A named path differs after init: the step comes back. Init keeps
            # the user's AGENTS.md text and adds its section, so the file differs
            # from the commit.
            (root / "AGENTS.md").write_text("# Team notes\n", encoding="utf-8")
            back = self.text(root, "--tools", "claude")
            self.assertEqual(len(self.commit_lines(back)), 1, "\n".join(back))


# ---------------------------------------------------------------- AC03


class ShortRerunTests(InitTestBase):
    """E2E-FIXES-AC03: a re-run of init is short."""

    def test_E2E_FIXES_AC03_rerun_reports_kept_files_and_skills_as_one_line(self) -> None:
        # E2E-FIXES-AC03 Then: kept files and skills are counted in one line,
        # `kept <n> files and <m> skills unchanged`, not one line each; the
        # sweep case (claude and codex recorded, no app) prints 15 lines or fewer.
        with project(in_git=True) as root:
            self.text(root, "--tools", "claude,codex")
            lines = self.text(root)
            report = "\n".join(lines)
            kept = [m for m in (KEPT.match(ln.strip()) for ln in lines) if m]
            self.assertEqual(len(kept), 1, report)
            self.assertFalse([ln for ln in lines if ln.startswith("skipped ")], report)
            self.assertFalse([ln for ln in lines if ln.strip().startswith("unchanged ")], report)
            # Amended by HOST-FILE-TOOLS (AC05): the kept host hook adds a guard_hook_local warning.
            self.assertLessEqual(len(lines), 16, report)
            data = self.payload(root)
            skill_paths = {i["path"] for i in data["tools"] if i["method"] == "unchanged"}
            self.assertEqual(int(kept[0].group(1)), len(data["skipped"]), report)
            self.assertEqual(int(kept[0].group(2)), len(skill_paths), report)

    def test_E2E_FIXES_AC03_kept_line_uses_the_ac_wording_for_one(self) -> None:
        # E2E-FIXES-AC03 Then (review F10): the line is
        # `kept <n> files and <m> skills unchanged`, also when a count is 1.
        from specone.init import InitPlan, _kept_lines

        plan = SimpleNamespace(
            files=[SimpleNamespace(action="skip")],
            tools=[SimpleNamespace(path="a/specone-spec", method="unchanged")],
        )
        self.assertEqual(_kept_lines(cast(InitPlan, plan)), ["kept 1 files and 1 skills unchanged"])

    def test_E2E_FIXES_AC03_zero_part_left_out_and_changes_still_named(self) -> None:
        # E2E-FIXES-AC03 Then: a part with 0 is left out; a file init updates
        # is still named on its own line.
        with project(in_git=False, files={"app.py": "print(1)\n"}) as root:
            self.text(root)
            (root / "AGENTS.md").write_text("# Team notes\n", encoding="utf-8")
            lines = self.text(root)
            report = "\n".join(lines)
            self.assertEqual(len([ln for ln in lines if KEPT_FILES.match(ln.strip())]), 1, report)
            self.assertFalse([ln for ln in lines if "skills unchanged" in ln], report)
            self.assertIn("updated AGENTS.md", lines)
            self.assertFalse([ln for ln in lines if KEPT_ANY.match(ln.strip()) and " 0 " in ln])

    def test_E2E_FIXES_AC03_driver_line_only_when_set_or_kept(self) -> None:
        # E2E-FIXES-AC03 Then: the merge-driver line is printed only when the
        # driver was set or kept with a warning; not when unchanged or skipped.
        def driver_lines(lines: list[str]) -> list[str]:
            return [ln for ln in lines if DRIVER_KEY in ln and not ln.startswith("warning:")]

        with project(in_git=True) as root:
            self.assertEqual(len(driver_lines(self.text(root))), 1)
            self.assertEqual(driver_lines(self.text(root)), [])
        with project(in_git=True) as root:
            git(root, "config", DRIVER_KEY, "my-driver %A")
            self.assertEqual(len(driver_lines(self.text(root))), 1)
        with project(in_git=False) as root:
            self.assertEqual(driver_lines(self.text(root)), [])

    def test_E2E_FIXES_AC03_guidance_only_on_the_placing_run(self) -> None:
        # E2E-FIXES-AC03 And: Codex and Copilot prompt and completion guidance is
        # printed only on the run that links or copies their skills.
        with project(in_git=False, files={"app.py": "print(1)\n"}) as root:
            first = "\n".join(self.text(root, "--tools", "codex,copilot"))
            for text in GUIDANCE:
                self.assertIn(text, first)
            again = "\n".join(self.text(root, "--tools", "codex,copilot"))
            for text in GUIDANCE:
                self.assertNotIn(text, again)

    def test_E2E_FIXES_AC03_json_fields_unchanged_on_rerun(self) -> None:
        # E2E-FIXES-AC03 And: `--json` keeps `created`, `skipped`, `tools`,
        # `prompt_guidance` and `completion_guidance` as they are.
        with project(in_git=False, files={"app.py": "print(1)\n"}) as root:
            self.text(root, "--tools", "codex,copilot")
            data = self.payload(root, "--tools", "codex,copilot")
            self.assertEqual(data["created"], [])
            self.assertIn("AGENTS.md", data["skipped"])
            self.assertTrue(data["tools"])
            self.assertEqual({i["method"] for i in data["tools"]}, {"unchanged"})
            self.assertEqual([r["tool"] for r in data["prompt_guidance"]], ["codex", "copilot"])
            self.assertEqual(
                data["completion_guidance"],
                [
                    {"tool": "codex", "command": "codex completion <shell>"},
                    {"tool": "copilot", "command": "copilot completion <shell>"},
                ],
            )


if __name__ == "__main__":
    unittest.main()
