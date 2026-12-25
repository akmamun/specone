"""Tests for the shallow team submodule in docs/install.md (spec: DIST-SIZE).

DIST-SIZE-AC05: the `## Team: git submodule` section first clones the `dist`
branch with `--depth 1`, then adds that clone as a submodule, then marks it
shallow in `.gitmodules`, all before the `git add` line, and gives `file://`
lines for a local folder. A round trip with a local `dist` repository whose
default branch is `main` runs the commands read from the docs: the submodule is
shallow, and a teammate's `git clone --recursive` after `dist` moved on is
shallow and checks out the recorded commit. URLs come from `Path.as_uri()` and
every git call sets `protocol.file.allow=always`, so it runs on every OS.
"""

from __future__ import annotations

import re
import shlex
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.git_support import REPO, git
from tests.support import rmtree_force

INSTALL = REPO / "docs" / "install.md"
SECTION = "## Team: git submodule"
REMOTE = "https://github.com/visieai/specone.git"
CLONE = f"git clone --depth 1 -b dist {REMOTE} tools/specone"
ADD = f"git submodule add -b dist {REMOTE} tools/specone"
CONFIG = "git config -f .gitmodules submodule.tools/specone.shallow true"
LOCAL_CLONE = "git clone --depth 1 -b dist file:///path/to/specone tools/specone"
LOCAL_ADD = (
    "git -c protocol.file.allow=always submodule add -b dist "
    "file:///path/to/specone tools/specone"
)
FILE_OK = ("-c", "protocol.file.allow=always")


def norm(text: str) -> str:
    """Collapses runs of whitespace to one space.

    Args:
        text: Any text.

    Returns:
        The text with single spaces, stripped.
    """
    return re.sub(r"\s+", " ", text).strip()


def section_lines() -> list[str]:
    """Reads the team submodule section of docs/install.md.

    Returns:
        Its lines, whitespace-normalized, empty lines dropped; empty when the
        section is missing.
    """
    text = INSTALL.read_text(encoding="utf-8")
    start = text.find(SECTION)
    if start < 0:
        return []
    rest = text[start + len(SECTION) :]
    end = rest.find("\n## ")
    body = rest if end < 0 else rest[:end]
    return [norm(line) for line in body.splitlines() if line.strip()]


def index_of(lines: list[str], wanted: str) -> int:
    """Finds the first line that is exactly one command.

    Args:
        lines: Normalized lines.
        wanted: The normalized command.

    Returns:
        The line index, or -1.
    """
    for i, line in enumerate(lines):
        if line == wanted:
            return i
    return -1


class SubmoduleDocsTest(unittest.TestCase):
    """DIST-SIZE-AC05: the docs lines for a shallow submodule."""

    def test_DIST_SIZE_AC05_clone_add_then_shallow_config_before_git_add(self) -> None:
        # DIST-SIZE-AC05: Then clause (clone, add, config lines, then `git add`).
        lines = section_lines()
        self.assertTrue(lines, f"{SECTION} missing from docs/install.md")
        clone = index_of(lines, CLONE)
        self.assertGreaterEqual(clone, 0, f"clone line missing: {CLONE}")
        add = index_of(lines, ADD)
        self.assertGreater(add, clone, f"`{ADD}` must follow the clone line")
        config = index_of(lines, CONFIG)
        self.assertGreater(config, add, f"`{CONFIG}` must follow the add line")
        git_add = next(
            (
                i
                for i, line in enumerate(lines)
                if line.startswith("git add ") and ".gitmodules" in line.split()
            ),
            -1,
        )
        self.assertGreater(git_add, config, "the shallow config must come before `git add`")
        self.assertFalse(
            any("submodule add --depth" in line for line in lines),
            "git refuses `submodule add --depth 1 -b dist`; the line must not be documented",
        )

    def test_DIST_SIZE_AC05_local_folder_lines_use_file_url(self) -> None:
        # DIST-SIZE-AC05: And clause (the local-folder clone and add lines).
        body = norm(" ".join(section_lines()))
        self.assertIn(LOCAL_CLONE, body, "local-folder shallow clone line with file:// missing")
        self.assertIn(LOCAL_ADD, body, "local-folder submodule add line with file:// missing")
        self.assertLess(
            body.find(LOCAL_CLONE), body.find(LOCAL_ADD), "local clone must come before local add"
        )


class SubmoduleRoundTripTest(unittest.TestCase):
    """DIST-SIZE-AC05: the docs commands give a shallow submodule."""

    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(rmtree_force, self.tmp)

    def doc_commands(self, url: str) -> list[list[str]]:
        """Reads the clone, add and config commands from the docs, in order.

        Args:
            url: The URL that replaces the public specone URL.

        Returns:
            Three argv lists (without the leading `git`).
        """
        lines = section_lines()
        clone = next(
            (ln for ln in lines if ln.startswith("git clone ") and REMOTE in ln.split()), ""
        )
        add = next(
            (ln for ln in lines if ln.startswith("git submodule add ") and REMOTE in ln.split()),
            "",
        )
        config = next((ln for ln in lines if ln.startswith("git config -f .gitmodules ")), "")
        self.assertIn("--depth 1", clone, "the docs have no shallow `git clone` line")
        self.assertTrue(add, "the docs have no `git submodule add` line with the public URL")
        self.assertTrue(config, "the docs have no `git config -f .gitmodules` line")
        self.assertLess(lines.index(clone), lines.index(add), "clone must come before add")
        self.assertLess(lines.index(add), lines.index(config), "add must come before config")
        argvs = []
        for line in (clone, add, config):
            words = [url if w == REMOTE else w for w in shlex.split(line)]
            argvs.append(words[1:])
        return argvs

    def test_DIST_SIZE_AC05_docs_commands_give_shallow_submodule_round_trip(self) -> None:
        # DIST-SIZE-AC05: And clause (a local `dist` repository proves the lines).
        source = self.tmp / "specone"
        source.mkdir()
        git(source, *FILE_OK, "init", "-q")
        git(source, "symbolic-ref", "HEAD", "refs/heads/main")  # default branch is not dist
        (source / "README.md").write_text("main\n", encoding="utf-8")
        git(source, "add", "README.md")
        git(source, "commit", "-q", "-m", "main")
        git(source, "checkout", "-q", "-b", "dist")
        for n in (1, 2):
            (source / "launcher").write_text(f"dist {n}\n", encoding="utf-8")
            git(source, "add", "launcher")
            git(source, "commit", "-q", "-m", f"dist {n}")
        git(source, "checkout", "-q", "main")

        superproject = self.tmp / "app"
        superproject.mkdir()
        git(superproject, *FILE_OK, "init", "-q")
        (superproject / "app.txt").write_text("app\n", encoding="utf-8")
        git(superproject, "add", "app.txt")
        git(superproject, "commit", "-q", "-m", "app")

        for argv in self.doc_commands(source.as_uri()):
            git(superproject, *FILE_OK, *argv)  # protocol.file.allow=always on every command
        sub = superproject / "tools" / "specone"
        self.assertEqual(git(sub, *FILE_OK, "rev-parse", "--is-shallow-repository"), "true")
        self.assertEqual(git(sub, *FILE_OK, "rev-list", "--count", "HEAD"), "1")
        self.assertEqual(
            git(superproject, "config", "-f", ".gitmodules", "submodule.tools/specone.shallow"),
            "true",
        )
        git(superproject, *FILE_OK, "add", ".gitmodules", "tools/specone")
        git(superproject, *FILE_OK, "commit", "-q", "-m", "chore: add specone")
        recorded = git(superproject, "rev-parse", "HEAD:tools/specone")

        git(source, "checkout", "-q", "dist")
        (source / "launcher").write_text("dist 3\n", encoding="utf-8")
        git(source, "add", "launcher")
        git(source, "commit", "-q", "-m", "dist 3")
        tip = git(source, "rev-parse", "HEAD")
        self.assertNotEqual(tip, recorded)

        git(self.tmp, *FILE_OK, "clone", "-q", "--recursive", superproject.as_uri(), "mate")
        mate_sub = self.tmp / "mate" / "tools" / "specone"
        self.assertEqual(git(mate_sub, *FILE_OK, "rev-parse", "HEAD"), recorded)
        self.assertEqual(git(mate_sub, *FILE_OK, "rev-parse", "--is-shallow-repository"), "true")


if __name__ == "__main__":
    unittest.main()
