"""Tests for the pre-commit hook, `make setup` hook install and dup_check (AGENT-LOOP-AC04).

Every git command runs in a temporary repository with no global or system
config (`tests.git_support.git_env`); the real repository's config is never
read or changed.
"""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.git_support import REPO, git, git_env

HOOK = REPO / "scripts" / "hooks" / "pre-commit"
DUP_CHECK = REPO / "scripts" / "dup_check.py"
INSTALL = REPO / "scripts" / "install_hook.py"
RUFF = REPO / ".venv" / "bin" / "ruff"
GOOD = '"""Good module."""\n\nVALUE = 1\n'
BAD_LINT = '"""Bad module."""\n\nimport os\n'
BAD_FORMAT = '"""Bad module."""\n\nVALUE=1\n'

SIX = """

def helper(items, limit):
    total = 0
    seen = []
    for item in items:
        total += item
    seen.append(total)
    if total > limit:
        return seen
    return []
"""
SIX_RENAMED = """

def helper(values, cap):
    acc = 0
    found = []
    for value in values:
        acc += value
    found.append(acc)
    if acc > cap:
        return found
    return []
"""
FIVE = """

def small(items):
    total = len(items)
    total += 1
    total = total * 2
    print(total)
    return total
"""


def _recipe(target: str) -> str:
    """Returns the Makefile recipe text of one target (its tab-indented lines)."""
    lines = (REPO / "Makefile").read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    inside = False
    for line in lines:
        if re.match(rf"^{re.escape(target)}:", line):
            inside = True
            continue
        if inside:
            if line.startswith("\t"):
                out.append(line)
            else:
                break
    return "\n".join(out)


@unittest.skipIf(sys.platform == "win32", "the hook test uses a POSIX .venv/bin layout")
class HookTest(unittest.TestCase):
    """The pre-commit hook on a temporary repository (AGENT-LOOP-AC04)."""

    def setUp(self) -> None:
        if not RUFF.exists():
            self.skipTest(".venv/bin/ruff is not installed (run make setup)")
        if not HOOK.is_file():
            self.fail("scripts/hooks/pre-commit missing")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        hooks = self.repo / "scripts" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(HOOK, hooks / "pre-commit")
        mode = (hooks / "pre-commit").stat().st_mode
        (hooks / "pre-commit").chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        shutil.copy(REPO / "plugin" / "cli" / "pyproject.toml", self.repo / "pyproject.toml")
        (self.repo / ".gitignore").write_text(".venv/\n", encoding="utf-8")
        self.env = git_env()
        git(self.repo, "init", "-q", env=self.env)
        git(self.repo, "add", ".", env=self.env)
        git(self.repo, "commit", "-q", "-m", "init", env=self.env)
        git(self.repo, "config", "core.hooksPath", "scripts/hooks", env=self.env)
        self.with_ruff()

    def with_ruff(self) -> None:
        """Links the repository's ruff into the temporary repository's .venv."""
        bin_dir = self.repo / ".venv" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        (bin_dir / "ruff").symlink_to(RUFF.resolve())

    def write(self, name: str, text: str) -> None:
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "commit", "-m", "change"],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def run_hook(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.repo / "scripts" / "hooks" / "pre-commit")],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def head_count(self) -> int:
        return int(git(self.repo, "rev-list", "--count", "HEAD", env=self.env))

    def test_AGENT_LOOP_AC04_bad_staged_file_stops_commit(self) -> None:
        self.write("bad.py", BAD_LINT)
        git(self.repo, "add", "bad.py", env=self.env)
        proc = self.commit()
        self.assertNotEqual(proc.returncode, 0, "a staged lint error must stop the commit")
        self.assertIn("F401", proc.stdout + proc.stderr, "the hook shows ruff's message")
        self.assertEqual(self.head_count(), 1)

    def test_AGENT_LOOP_AC04_bad_format_staged_stops_commit(self) -> None:
        self.write("fmt.py", BAD_FORMAT)
        git(self.repo, "add", "fmt.py", env=self.env)
        proc = self.commit()
        self.assertNotEqual(proc.returncode, 0, "a staged format error must stop the commit")
        self.assertEqual(self.head_count(), 1)

    def test_AGENT_LOOP_AC04_good_staged_bad_working_copy_passes(self) -> None:
        self.write("mod.py", GOOD)
        git(self.repo, "add", "mod.py", env=self.env)
        self.write("mod.py", BAD_LINT)
        proc = self.commit()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.head_count(), 2)

    def test_AGENT_LOOP_AC04_unstaged_bad_file_does_not_stop(self) -> None:
        self.write("ok.py", GOOD)
        git(self.repo, "add", "ok.py", env=self.env)
        git(self.repo, "commit", "-q", "--no-verify", "-m", "ok", env=self.env)
        self.write("ok.py", BAD_LINT)
        self.write("untracked.py", BAD_LINT)
        self.write("other.py", GOOD)
        git(self.repo, "add", "other.py", env=self.env)
        proc = self.commit()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.head_count(), 3)

    def test_AGENT_LOOP_AC04_no_staged_py_exits_zero_with_one_line(self) -> None:
        self.write("README.md", "# readme\n")
        git(self.repo, "add", "README.md", env=self.env)
        proc = self.run_hook()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        lines = [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, f"one line that says why, got {lines!r}")

    def test_AGENT_LOOP_AC04_no_ruff_exits_zero_with_one_line(self) -> None:
        (self.repo / ".venv" / "bin" / "ruff").unlink()
        self.write("bad.py", BAD_LINT)
        git(self.repo, "add", "bad.py", env=self.env)
        proc = self.run_hook()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        lines = [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, f"one line that says why, got {lines!r}")


@unittest.skipIf(sys.platform == "win32", "the setup test checks POSIX file modes")
class SetupInstallHookTest(unittest.TestCase):
    """`make setup` copies the hook into the git hooks folder (AGENT-LOOP-AC04, fix F1)."""

    def setUp(self) -> None:
        if not INSTALL.is_file():
            self.fail("scripts/install_hook.py missing")
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        hooks = self.tmp / "scripts" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(INSTALL, self.tmp / "scripts" / "install_hook.py")
        shutil.copy(HOOK, hooks / "pre-commit")
        self.env = git_env()
        git(self.tmp, "init", "-q", env=self.env)
        self.installed = self.tmp / ".git" / "hooks" / "pre-commit"

    def install(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "scripts/install_hook.py"],
            cwd=self.tmp,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def hooks_path(self) -> str:
        return subprocess.run(
            ["git", "config", "--get", "core.hooksPath"],
            cwd=self.tmp,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        ).stdout.strip()

    def test_AGENT_LOOP_AC04_make_setup_runs_install_hook_not_hooks_path(self) -> None:
        recipe = " ".join(_recipe("setup").split())
        self.assertIn("scripts/install_hook.py", recipe)
        self.assertNotIn("core.hooksPath scripts/hooks", recipe)

    def test_AGENT_LOOP_AC04_setup_copies_hook_and_later_edit_not_picked_up(self) -> None:
        proc = self.install()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.installed.read_bytes(), HOOK.read_bytes())
        self.assertTrue(self.installed.stat().st_mode & stat.S_IXUSR, "the copy is executable")
        self.assertEqual(self.hooks_path(), "")
        (self.tmp / "scripts" / "hooks" / "pre-commit").write_text(
            "#!/bin/sh\necho changed\n", encoding="utf-8"
        )
        self.assertEqual(self.installed.read_bytes(), HOOK.read_bytes())

    def test_AGENT_LOOP_AC04_setup_unsets_old_hooks_path(self) -> None:
        git(self.tmp, "config", "core.hooksPath", "scripts/hooks", env=self.env)
        proc = self.install()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.hooks_path(), "")
        self.assertEqual(self.installed.read_bytes(), HOOK.read_bytes())

    def test_AGENT_LOOP_AC04_setup_keeps_other_hooks_path(self) -> None:
        git(self.tmp, "config", "core.hooksPath", ".githooks", env=self.env)
        proc = self.install()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.hooks_path(), ".githooks")
        self.assertIn("core.hooksPath is .githooks; not changed", proc.stdout + proc.stderr)
        self.assertFalse(self.installed.exists())
        self.assertFalse((self.tmp / ".githooks" / "pre-commit").exists())

    def test_AGENT_LOOP_AC04_setup_keeps_other_pre_commit(self) -> None:
        self.installed.parent.mkdir(parents=True, exist_ok=True)
        self.installed.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        proc = self.install()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.installed.read_text(encoding="utf-8"), "#!/bin/sh\nexit 0\n")
        self.assertRegex(proc.stdout + proc.stderr, r"pre-commit exists; not changed")

    def test_AGENT_LOOP_AC04_setup_replaces_older_copy(self) -> None:
        self.installed.parent.mkdir(parents=True, exist_ok=True)
        self.installed.write_text(
            '#!/usr/bin/env python3\n"""old hook (AGENT-LOOP-AC04)."""\n', encoding="utf-8"
        )
        proc = self.install()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.installed.read_bytes(), HOOK.read_bytes())


class DocsAndLintTest(unittest.TestCase):
    """CONTRIBUTING and `make lint` text (AGENT-LOOP-AC04)."""

    def test_AGENT_LOOP_AC04_contributing_setup_names_hook_and_no_verify(self) -> None:
        text = (REPO / "CONTRIBUTING.md").read_text(encoding="utf-8")
        match = re.search(r"^## Setup\n(.*?)(?=^## )", text, re.S | re.M)
        section = " ".join(match.group(1).split()) if match else ""
        self.assertIn("git commit --no-verify", section)
        self.assertRegex(section, r"(?i)pre-commit|hook")
        self.assertIn("ruff", section)
        self.assertRegex(section, r"(?i)changed hook.{0,80}make setup|make setup.{0,80}again")

    def test_AGENT_LOOP_AC04_make_lint_runs_dup_check(self) -> None:
        recipe = " ".join(_recipe("lint").split())
        self.assertIn("scripts/dup_check.py", recipe)
        line = next((ln for ln in _recipe("lint").splitlines() if "dup_check" in ln), "")
        for folder in ("src", "review", "scripts"):
            self.assertIn(folder, line)


class DupCheckTest(unittest.TestCase):
    """scripts/dup_check.py warns about copied helpers and never fails (AGENT-LOOP-AC04)."""

    def run_dup(self, *args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
        if not DUP_CHECK.is_file():
            self.fail("scripts/dup_check.py missing")
        return subprocess.run(
            [sys.executable, str(DUP_CHECK), *args],
            cwd=cwd,
            env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"},
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def test_AGENT_LOOP_AC04_dup_check_one_pair_in_temp_folder(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "a.py").write_text('"""A."""' + SIX + FIVE, encoding="utf-8")
        (tmp / "b.py").write_text('"""B."""' + SIX_RENAMED + FIVE, encoding="utf-8")
        proc = self.run_dup(str(tmp), cwd=tmp)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        dups = [ln for ln in proc.stdout.splitlines() if ln.startswith("duplicate: ")]
        self.assertEqual(len(dups), 1, proc.stdout)
        self.assertRegex(dups[0], r"^duplicate: \S*a\.py:\d+ helper = \S*b\.py:\d+ helper$")

    def test_AGENT_LOOP_AC04_dup_check_real_repo_prints_glob_ends(self) -> None:
        proc = self.run_dup("plugin/cli/src", "review/src", "scripts", cwd=REPO)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        dups = [ln for ln in proc.stdout.splitlines() if ln.startswith("duplicate: ")]
        # AGENT-LOOP-AC04: it prints the one known pair, and only that one.
        self.assertEqual(len(dups), 1, proc.stdout)
        self.assertTrue(
            any(
                ln.count("_glob_ends") == 2 and "secrets.py" in ln and "review/src" in ln
                for ln in dups
            ),
            proc.stdout,
        )


if __name__ == "__main__":
    unittest.main()
