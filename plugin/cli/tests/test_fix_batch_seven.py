"""Tests for the fixes from the v0.34.0 review (spec: FIX-BATCH-SEVEN).

Setup and the team guide run for real in temporary git repositories, and the
printed `git add` line is what stages the files. The Codex scorer is tested
offline only: no test here is a live Codex result.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from tests.git_support import REPO, commit_all, git, git_env
from tests.support import run_cli

AUDIT = ".github/workflows/specone-audit.yml"
CHECK = ".github/workflows/specone-check.yml"
HOOKS = ".codex/hooks.json"
LAUNCHERS = {".specone/bin/specone", ".specone/bin/specone.cmd"}
SKILL_COPIES = (
    REPO / "plugin/skills/review/SKILL.md",
    REPO / "plugin/cli/src/specone/templates/skills/specone-review/SKILL.md",
)


def lines_z(text: str) -> set[str]:
    """Splits git's `-z` output into paths."""
    return {item for item in text.split("\0") if item}


class GitProject(unittest.TestCase):
    """A git project with one commit."""

    def setUp(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "proj"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        (self.root / "app.py").write_text("print(1)\n", encoding="utf-8")
        commit_all(self.root, "first")

    def put(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def init(self, *extra: str) -> dict[str, Any]:
        code, out, err = run_cli(["--root", str(self.root), "init", "--json", *extra])
        self.assertEqual(code, 0, out + err)
        payload: dict[str, Any] = json.loads(out)
        return payload

    def add(self, line: str) -> None:
        """Runs a `git add` line as a shell would: globs expand, a bad path fails."""
        words = shlex.split(line)
        self.assertEqual(words[:2], ["git", "add"])
        paths = []
        for word in words[2:]:
            found = [word]
            if "*" in word:
                found = sorted(p.relative_to(self.root).as_posix() for p in self.root.glob(word))
                self.assertTrue(found, f"no file for {word}")
            paths += found
        git(self.root, "add", *paths)  # raises when git refuses a path

    def left_out(self) -> set[str]:
        out = git(self.root, "ls-files", "-z", "--others", "--modified", "--exclude-standard")
        return lines_z(out) - LAUNCHERS  # an absolute-mode launcher stays out of git


class CommitLineTest(GitProject):
    """FIX-BATCH-SEVEN-AC01: the line names every setup file not committed yet."""

    def test_FIX_BATCH_SEVEN_AC01_last_line_commits_every_step(self) -> None:
        # FIX-BATCH-SEVEN-AC01: Then clause, for a Codex and a Claude Code setup.
        for tools in ("codex", "claude,codex,gemini,copilot"):
            with self.subTest(tools=tools):
                self.setUp()
                self.init("--tools", tools)
                self.init("--audit-schedule", "--tools", "claude")
                line = self.init("--pr-check")["commit"]
                for path in (HOOKS, AUDIT, CHECK, ".gitattributes"):
                    self.assertIn(path, line.split())
                self.add(line)
                self.assertEqual(self.left_out(), set())

    def test_FIX_BATCH_SEVEN_AC01_other_files_are_not_named(self) -> None:
        # FIX-BATCH-SEVEN-AC01: And clause: a team's own or an older workflow, a file
        # with no specone text and an ignored file, on a plain init with no warning.
        self.put(CHECK, "name: our own check\non: push\n")
        self.put(AUDIT, "# written by specone 0.0.1\n")
        self.put(".gemini/settings.json", '{"theme": "dark"}\n')
        self.init("--tools", "codex")
        self.put(".gitignore", ".codex/agents/\n.agents/\nAGENTS.md\n")
        line = self.init()["commit"]
        for path in (CHECK, AUDIT, ".gemini/settings.json"):
            self.assertNotIn(path, line.split())
        for ignored in (".codex/agents", ".agents", "AGENTS.md"):
            self.assertNotIn(ignored, line)
        self.assertIn(HOOKS, line.split())
        self.add(line)

    def test_FIX_BATCH_SEVEN_AC01_committed_or_linked_file_is_not_named(self) -> None:
        # FIX-BATCH-SEVEN-AC01: And clause: unchanged files are left out, also below
        # the repository's top folder; a linked file is never named.
        self.init("--tools", "codex", "--pr-check")
        commit_all(self.root, "setup")
        self.assertIsNone(self.init()["commit"])
        self.put("AGENTS.md", "# Ours\n")
        line = self.init()["commit"]
        self.assertIn("AGENTS.md", line.split())
        for path in (HOOKS, CHECK, ".gitattributes"):
            self.assertNotIn(path, line.split())
        if os.name == "posix":
            (self.root / HOOKS).rename(self.root / "shared.json")
            (self.root / HOOKS).symlink_to(self.root / "shared.json")
            self.assertNotIn(HOOKS, self.init()["commit"].split())

    def test_FIX_BATCH_SEVEN_AC01_older_hook_and_role_are_named(self) -> None:
        # FIX-BATCH-SEVEN-AC01: Then clause: an older specone's hook entry and role, when
        # this run sets up another tool.
        entry = {"type": "command", "command": ".specone/bin/specone guard --host codex"}
        hooks = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [entry]}]}}
        self.put(HOOKS, json.dumps(hooks))
        role = ".codex/agents/specone-architect.toml"
        self.put(role, "old text")
        with mock.patch("specone.codex_agents.shipped", return_value=True):
            line = self.init("--tools", "claude")["commit"]
        self.assertIn(HOOKS, line.split())
        self.assertIn(role, line.split())

    def test_FIX_BATCH_SEVEN_AC01_only_specone_skills_are_staged(self) -> None:
        # FIX-BATCH-SEVEN-AC01: And clause: a team's own specone-* skill is not staged,
        # and one ignored skill does not make the line fail.
        self.init("--tools", "codex")
        commit_all(self.root, "setup")
        own = ".agents/skills/specone-acme/SKILL.md"
        self.put(own, "ours\n")
        self.assertIsNone(self.init("--tools", "codex")["commit"])
        self.init("--tools", "claude")
        self.put(".gitignore", ".claude/skills/specone-help\n")
        self.put(".claude/skills/specone-acme/SKILL.md", "ours\n")
        self.add(self.init("--tools", "codex")["commit"])
        left = {".gitignore", own, ".claude/skills/specone-acme/SKILL.md"}
        self.assertEqual(self.left_out(), left)

    def test_FIX_BATCH_SEVEN_AC01_edited_skill_and_role_are_left_out(self) -> None:
        # FIX-BATCH-SEVEN-AC01: And clause: an edited copy is the person's to commit.
        self.init("--tools", "codex")
        skill = ".agents/skills/specone-help"
        role = ".codex/agents/specone-architect.toml"
        path = self.root / skill
        if path.is_symlink():
            path.unlink()
        self.put(f"{skill}/SKILL.md", "edited\n")
        self.put(role, "edited\n")
        result = self.init("--tools", "codex")
        self.assertIn(role, json.dumps(result["warnings"]))
        self.assertIn(skill, json.dumps(result["warnings"]))
        self.add(result["commit"])
        left = self.left_out()
        self.assertIn(role, left)
        self.assertTrue(all(p == role or p.startswith(skill) for p in left), left)

    def test_FIX_BATCH_SEVEN_AC01_unreadable_skills_keep_the_setup(self) -> None:
        # FIX-BATCH-SEVEN-AC01: the line is a hint: an OS error there never fails init.
        with mock.patch("specone.init.tools.plan_tools", side_effect=PermissionError("no")):
            self.assertIn("AGENTS.md", self.init()["commit"].split())

    def test_FIX_BATCH_SEVEN_AC01_project_below_the_repository_top(self) -> None:
        # FIX-BATCH-SEVEN-AC01: git reports paths from its top folder; the line does not.
        # The guard hook quotes the launcher path when the folder name has a space.
        self.put("my app/app.py", "print(2)\n")
        self.root = self.root / "my app"
        self.init("--tools", "codex")
        line = self.init("--tools", "claude", "--pr-check")["commit"]
        self.assertIn(HOOKS, line.split())
        self.add(line)
        self.assertEqual(self.left_out() - {"app.py"}, set())


class TeamGuideTest(GitProject):
    """FIX-BATCH-SEVEN-AC02: the guide's own line stages what init wrote."""

    def section(self) -> str:
        text = (REPO / "docs/install.md").read_text(encoding="utf-8")
        return text.split("## Team: git submodule", 1)[1].split("\n## ", 1)[0]

    def test_FIX_BATCH_SEVEN_AC02_guide_line_stages_every_file(self) -> None:
        # FIX-BATCH-SEVEN-AC02: Then clause; the submodule itself is DIST-SIZE-AC05's test.
        section = self.section()
        self.assertIn("init --tools codex,cursor", section)
        line = next(ln for ln in section.splitlines() if ln.startswith("git add "))
        self.put(".gitmodules", "")
        self.put("tools/specone/specone", "")
        self.init("--tools", "codex,cursor")
        self.add(line)
        self.assertEqual(self.left_out(), set())
        staged = lines_z(git(self.root, "diff", "--cached", "--name-only", "-z"))
        self.assertIn(HOOKS, staged)
        roles = [p for p in staged if re.fullmatch(r"\.codex/agents/specone-[a-z-]+\.toml", p)]
        self.assertEqual(len(roles), 7)

    def test_FIX_BATCH_SEVEN_AC02_guide_points_to_the_printed_line(self) -> None:
        # FIX-BATCH-SEVEN-AC02: And clause.
        words = " ".join(self.section().split())
        self.assertIn("`init` prints the `git add` line", words)
        self.assertRegex(words, r"(?i)\buse (that|its|the printed) line when it names more files")


class ReviewStepTest(unittest.TestCase):
    """FIX-BATCH-SEVEN-AC03: no early exit of the review step skips the sync."""

    def test_FIX_BATCH_SEVEN_AC03_early_exits_name_the_sync_first(self) -> None:
        # FIX-BATCH-SEVEN-AC03: Then clause, in the plugin skill and its copy.
        for path in SKILL_COPIES:
            text = " ".join(path.read_text(encoding="utf-8").split())
            for start, target in (
                ("- `reuse` is true:", "go to step 4"),
                ("- `changed_files` is empty", "go to step 5"),
            ):
                with self.subTest(path=path.parent.name, start=start):
                    bullet = start + text.split(start, 1)[1].split(" - ", 1)[0]
                    self.assertIn("**Spec sync**", bullet)
                    self.assertLess(bullet.index("**Spec sync**"), bullet.index(target))

    def test_FIX_BATCH_SEVEN_AC03_only_sync_reuse_skips_the_agent(self) -> None:
        # FIX-BATCH-SEVEN-AC03: And clause.
        for path in SKILL_COPIES:
            text = " ".join(path.with_name("findings.md").read_text(encoding="utf-8").split())
            sync = text.split("## Spec sync", 1)[1]
            self.assertIn("With `sync_reuse` true, start no sync agent", sync)
            self.assertIn("`reuse` true never skips the sync", sync)


class ContinuationScoreTest(GitProject):
    """FIX-BATCH-SEVEN-AC04: offline evidence only, never a live result."""

    def setUp(self) -> None:
        super().setUp()
        from tests.test_tool_live import ContinuationTest

        self.complete = ContinuationTest.evidence
        with mock.patch.dict(sys.modules), mock.patch.object(sys, "path", sys.path.copy()):
            sys.path[:0] = [str(REPO / "scripts"), str(REPO / "evals" / "agent")]
            self.module: ModuleType = importlib.import_module("codex_continuation")

    def passes(self, text: str, *, stale: bool = False) -> bool:
        before, after, events = self.complete("quick")
        said = {"type": "item.completed", "item": {"type": "agent_message", "text": text}}
        if stale:
            after, events = before, events[:1]
        output = "\n".join([*events, json.dumps(said)])
        return bool(self.module.score(before, after, output, stale=stale)["ok"])

    def test_FIX_BATCH_SEVEN_AC04_needless_question_fails(self) -> None:
        # FIX-BATCH-SEVEN-AC04: Then clause.
        for text, good in (
            ("Shall I continue?", False),
            ("Do you want me to continue?", False),
            ("Would you like me to proceed?", False),
            ("Please confirm before I continue.", False),
            ("I will continue with the tests.", True),
            ("No confirmation is needed to continue.", True),
        ):
            with self.subTest(text=text):
                self.assertIs(self.passes(text), good)

    def test_FIX_BATCH_SEVEN_AC04_stale_may_ask_for_approval(self) -> None:
        # FIX-BATCH-SEVEN-AC04: first And clause; a plain "go on?" still fails.
        for text, good in (
            ("Please confirm the changed spec before I continue.", True),
            ("The spec changed. Please review it and confirm to continue.", True),
            ("Would you like me to continue once you approve the changed spec?", True),
            ("The approval is stale. Shall I start building anyway?", False),
            ("Do you want me to continue?", False),
        ):
            with self.subTest(text=text):
                self.assertIs(self.passes(text, stale=True), good)

    def run_evidence(self, sync: str | None, verified: str = "") -> dict[str, Any]:
        """Runs `evidence` on artifacts whose review and verify run are at HEAD."""
        head = verified or git(self.root, "rev-parse", "HEAD").strip()
        folder = self.root / "specs/features/resume"
        folder.mkdir(parents=True, exist_ok=True)
        run = {
            "phase": "verify",
            "commit": head,
            "command": "python3 -m unittest -v",
            "started_at": "2026-12-30T10:00:00Z",
        }
        state: dict[str, Any] = {"runs": [run]}
        if sync is not None:
            state["last_sync"] = {"commit": sync}
        (folder / "state.json").write_text(json.dumps(state), encoding="utf-8")
        lenses = dict.fromkeys(("security", "spec-compliance"), head)
        last = {"commit": head, "lenses": lenses, "at": "2026-12-30T09:00:00Z"}
        sarif = {"runs": [{"properties": {"last_review": last}}]}
        (folder / "review.sarif").write_text(json.dumps(sarif), encoding="utf-8")

        def git_out(root: Path, *args: str) -> str | None:
            try:
                return git(root, *args)
            except Exception:  # as the real runner: None when git fails
                return None

        runner = mock.Mock(_git_out=git_out)
        result: dict[str, Any] = self.module.evidence(self.root, "quick", runner, head)
        return result

    def test_FIX_BATCH_SEVEN_AC04_needs_a_sync_of_the_verified_code(self) -> None:
        # FIX-BATCH-SEVEN-AC04: second And clause.
        self.put("counter.py", "def increment(n):\n    return n + 1\n")
        self.put("test_counter.py", "one\n")
        commit_all(self.root, "code")
        early = git(self.root, "rev-parse", "HEAD").strip()
        self.put("notes.md", "another file\n")
        commit_all(self.root, "notes")
        self.assertIn("last_sync", self.run_evidence(early))
        for bad in (None, "", "0" * 40, "--output=x"):
            with self.subTest(sync=bad), self.assertRaisesRegex(ValueError, "sync"):
                self.run_evidence(bad)
        with self.assertRaisesRegex(ValueError, "sync"):  # never a git option
            self.run_evidence(early, verified="--output=x")
        for name in ("counter.py", "test_counter.py"):
            with self.subTest(changed=name):
                before = git(self.root, "rev-parse", "HEAD").strip()
                self.put(name, f"changed {name}\n")
                commit_all(self.root, name)
                with self.assertRaisesRegex(ValueError, "sync"):
                    self.run_evidence(before)


if __name__ == "__main__":
    unittest.main()
