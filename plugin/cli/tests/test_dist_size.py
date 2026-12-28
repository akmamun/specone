"""Tests for `scripts/dist.py size`, the dist size budget (spec: DIST-SIZE).

DIST-SIZE-AC01: `scripts/dist.py size --repo .` measures the tree `make dist`
builds from `HEAD`, prints one size line with the budget and the change since
the local `dist-v<prev>` tag, and fails over the budget. Every git test runs in
a temporary repository with a throwaway identity; `scripts/dist.py` is loaded
by file path, so a missing action fails only these tests.

DIST-SIZE-AC03: `make dist` leaves the plugin's developer `plugin/README.md` off
the `dist` branch, keeps it in the repository, and still ships the root README.
"""

from __future__ import annotations

import contextlib
import io
import math
import re
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.git_support import commit_all, git
from tests.test_dist import (
    FIRST_COMMIT_HINT,
    DistTestCase,
    dist_module,
    git_environment,
    ls_tree,
)

SIZE_LINE = re.compile(r"^dist: \d+ files, \d+ KB \(budget ", re.MULTILINE)
OVER = "dist is over its size budget"
PREV = "v0.2.0"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def run_size(repo: Path, **extra: str) -> tuple[int, str]:
    """Runs `dist.main(["size", "--repo", repo])` in-process.

    Args:
        repo: The repository to measure.
        **extra: More environment variables.

    Returns:
        The exit code and stdout + stderr (an argparse exit is returned as its code).
    """
    dist = dist_module()
    out = io.StringIO()
    with (
        git_environment(**extra),
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(out),
    ):
        try:
            code = dist.main(["size", "--repo", str(repo)])
        except SystemExit as exc:  # argparse rejects an unknown action
            code = exc.code if isinstance(exc.code, int) else 2
    return int(code), out.getvalue()


def build_dist(repo: Path) -> None:
    """Runs the plain `make dist` build in-process, so the `dist` branch exists."""
    dist = dist_module()
    out = io.StringIO()
    with git_environment(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = dist.main(["--repo", str(repo)])
    assert code == 0, out.getvalue()


def tree_measure(repo: Path, ref: str) -> tuple[int, int]:
    """Returns (files, ceil(bytes / 1024)) of a commit's tree, from `git ls-tree -r -l`."""
    files = 0
    size = 0
    for line in git(repo, "ls-tree", "-r", "-l", "--full-tree", ref).splitlines():
        meta = line.split("\t", 1)[0].split()
        if meta[1] != "blob":
            continue
        files += 1
        size += int(meta[3])
    return files, math.ceil(size / 1024)


def signed(value: int) -> str:
    """Formats a change with its sign, `+0` when equal."""
    return f"+{value}" if value >= 0 else str(value)


class DistSizeTest(DistTestCase):
    """DIST-SIZE-AC01: the size line, the budget and the exits."""

    def budget(self) -> tuple[Any, int, int]:
        """Returns the module and its budget constants, failing when they are missing."""
        dist = dist_module()
        if not hasattr(dist, "DIST_MAX_FILES") or not hasattr(dist, "DIST_MAX_KB"):
            self.fail("scripts/dist.py has no DIST_MAX_FILES / DIST_MAX_KB")
        return dist, dist.DIST_MAX_FILES, dist.DIST_MAX_KB

    def released_repo(self, *, dist_tag: bool) -> tuple[Path, str]:
        """A repo with release `v0.2.0` at the first commit and, optionally, its dist tag.

        A `v9.0.0` tag above `__version__` is also there, so the pick rule must skip it.

        Returns:
            The repository and the first commit.
        """
        repo = self.specone_repo(commit=True)
        first = git(repo, "rev-parse", "HEAD")
        build_dist(repo)
        git(repo, "tag", "v0.1.0", first)
        git(repo, "tag", PREV, first)
        git(repo, "tag", "v9.0.0", first)
        if dist_tag:
            git(repo, "tag", f"dist-{PREV}", "dist")
            # An older release's dist tag with an empty tree: picking it would change the delta.
            git(repo, "tag", "dist-v0.1.0", git(repo, "commit-tree", "-m", "x", EMPTY_TREE))
        return repo, first

    def expected_now(self, repo: Path) -> tuple[int, int]:
        """Builds `dist` from HEAD and measures it: what `size` must report."""
        build_dist(repo)
        return tree_measure(repo, "dist")

    def test_DIST_SIZE_AC01_size_line_has_files_kb_budget_and_signed_change(self) -> None:
        # DIST-SIZE-AC01 (budget 2400 KB since the owner decision of 2026-12-28,
        # docs/proposals/2026-12-28-dist-budget.md): one line
        # `dist: F files, K KB (budget 185 files, 2400 KB);
        # since dist-v<prev>: +n files, +m KB`, K = ceil(B / 1024), prev by `pick`.
        repo, _ = self.released_repo(dist_tag=True)
        old_files, old_kb = tree_measure(repo, f"dist-{PREV}")
        extra = repo / "plugin" / "cli" / "src" / "specone" / "size_extra"
        extra.mkdir()
        (extra / "a.txt").write_bytes(b"a" * 5000)
        (extra / "b.txt").write_bytes(b"b" * 1)
        commit_all(repo, "grow")
        code, out = run_size(repo)
        files, kb = self.expected_now(repo)
        self.assertEqual(files - old_files, 2)
        line = (
            f"dist: {files} files, {kb} KB (budget 185 files, 2400 KB); "
            f"since dist-{PREV}: {signed(files - old_files)} files, {signed(kb - old_kb)} KB"
        )
        self.assertIn(line, out.splitlines())
        self.assertEqual(code, 0, out)

    def test_DIST_SIZE_AC01_unchanged_tree_shows_plus_zero(self) -> None:
        # DIST-SIZE-AC01: equal values show `+0`.
        repo, _ = self.released_repo(dist_tag=True)
        (repo / "docs" / "a.md").write_text("only a dev file changed\n", encoding="utf-8")
        commit_all(repo, "dev only")
        code, out = run_size(repo)
        files, kb = self.expected_now(repo)
        line = (
            f"dist: {files} files, {kb} KB (budget 185 files, 2400 KB); "
            f"since dist-{PREV}: +0 files, +0 KB"
        )
        self.assertIn(line, out.splitlines())
        self.assertEqual(code, 0, out)

    def test_DIST_SIZE_AC01_over_budget_exits_1_and_at_budget_exits_0(self) -> None:
        # DIST-SIZE-AC01: F > DIST_MAX_FILES or K > DIST_MAX_KB exits 1 with
        # `dist is over its size budget`; exactly at the budget exits 0.
        dist, max_files, max_kb = self.budget()
        self.assertEqual((max_files, max_kb), (185, 2400))
        repo, _ = self.released_repo(dist_tag=True)
        files, kb = tree_measure(repo, "dist")
        cases = [
            (files, kb, 0),
            (files - 1, kb, 1),
            (files, kb - 1, 1),
        ]
        for limit_files, limit_kb, want in cases:
            with (
                self.subTest(files=limit_files, kb=limit_kb),
                mock.patch.object(dist, "DIST_MAX_FILES", limit_files),
                mock.patch.object(dist, "DIST_MAX_KB", limit_kb),
            ):
                code, out = run_size(repo)
                self.assertEqual(code, want, out)
                self.assertIn(
                    f"dist: {files} files, {kb} KB (budget {limit_files} files, {limit_kb} KB)",
                    out,
                )
                if want:
                    self.assertIn(OVER, out)
                else:
                    self.assertNotIn(OVER, out)

    def test_DIST_SIZE_AC01_missing_dist_tag_prints_fetch_line_without_fetching(self) -> None:
        # DIST-SIZE-AC01: no local dist-v<prev> tag: the part after `;` names the
        # `git fetch` line; the budget check still runs and nothing is fetched.
        repo, _ = self.released_repo(dist_tag=False)
        # Move HEAD past the release: the pick rule skips a tag on HEAD.
        (repo / "docs" / "a.md").write_text("only a dev file changed\n", encoding="utf-8")
        commit_all(repo, "dev only")
        origin = self.tmp() / "origin"
        git(origin.parent, "init", "-q", str(origin))
        (origin / "f").write_text("x\n", encoding="utf-8")
        commit_all(origin, "o")
        git(origin, "tag", f"dist-{PREV}")
        git(repo, "remote", "add", "origin", str(origin))
        code, out = run_size(repo)
        files, kb = self.expected_now(repo)
        line = (
            f"dist: {files} files, {kb} KB (budget 185 files, 2400 KB); "
            f"no local dist-{PREV} tag; run git fetch origin tag dist-{PREV}"
        )
        self.assertIn(line, out.splitlines())
        self.assertEqual(code, 0, out)
        self.assertEqual(git(repo, "tag", "--list", f"dist-{PREV}"), "")
        dist, _, _ = self.budget()
        with mock.patch.object(dist, "DIST_MAX_FILES", files - 1):
            code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn(OVER, out)

    def test_DIST_SIZE_AC01_no_previous_release(self) -> None:
        # DIST-SIZE-AC01: with no v* tag at or below __version__ (other than HEAD's),
        # the part after `;` reads `no previous release`; the budget check is the same.
        repo = self.specone_repo(commit=True)
        git(repo, "tag", "v9.0.0")
        build_dist(repo)
        files, kb = tree_measure(repo, "dist")
        code, out = run_size(repo)
        line = f"dist: {files} files, {kb} KB (budget 185 files, 2400 KB); no previous release"
        self.assertIn(line, out.splitlines())
        self.assertEqual(code, 0, out)
        dist, _, _ = self.budget()
        with mock.patch.object(dist, "DIST_MAX_KB", kb - 1):
            code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn(OVER, out)
        self.assertIn("; no previous release", out)

    def test_DIST_SIZE_AC01_outside_git_or_without_git_exits_2(self) -> None:
        # DIST-SIZE-AC01: outside a git repository, or with git missing, exit 2.
        folder = self.tmp()
        code, out = run_size(folder, GIT_CEILING_DIRECTORIES=str(folder.parent))
        self.assertEqual(code, 2, out)
        self.assertNotIn("invalid choice", out)
        self.assertIn("not a git repository", out)
        repo = self.specone_repo(commit=True)
        empty = self.tmp()
        code, out = run_size(repo, PATH=str(empty))
        self.assertEqual(code, 2, out)
        self.assertNotIn("invalid choice", out)
        self.assertIn("git is not installed", out)

    def test_DIST_SIZE_AC01_no_commit_exits_1_without_size_line(self) -> None:
        # DIST-SIZE-AC01: with no commit, exit 1 with make dist's own message.
        repo = self.specone_repo(commit=False)
        code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn(FIRST_COMMIT_HINT, out)
        self.assertIsNone(SIZE_LINE.search(out), out)

    def test_DIST_SIZE_AC01_stale_portable_skills_exit_1_without_size_line(self) -> None:
        # DIST-SIZE-AC01: when make dist would refuse (stale portable skills),
        # exit 1 with its message and no size line.
        repo = self.specone_repo(commit=False)
        skill = repo / "plugin" / "skills" / "help" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8")
        commit_all(repo, "main")
        code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn("specone-help", out)
        self.assertIn("make skills", out)
        self.assertIsNone(SIZE_LINE.search(out), out)

    def test_DIST_SIZE_AC01_version_not_x_y_z_exits_1_without_size_line(self) -> None:
        # DIST-SIZE-AC01: a `__version__` that is not X.Y.Z exits 1 with the
        # reason and prints no size line.
        repo, _ = self.released_repo(dist_tag=True)
        version = repo / "plugin" / "cli" / "src" / "specone" / "__init__.py"
        body = re.sub(
            r'^__version__\s*=\s*["\'][^"\']*["\']',
            '__version__ = "1.0"',
            version.read_text(encoding="utf-8"),
            count=1,
            flags=re.MULTILINE,
        )
        self.assertIn('__version__ = "1.0"', body)
        version.write_text(body, encoding="utf-8")
        commit_all(repo, "version 1.0")
        code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn("'1.0' is not X.Y.Z", out)
        self.assertIsNone(SIZE_LINE.search(out), out)

    def test_DIST_SIZE_AC01_unreadable_version_file_exits_1_without_size_line(self) -> None:
        # DIST-SIZE-AC01: when plugin/cli/src/specone/__init__.py cannot be read,
        # exit 1 with the reason and no size line. A directory in its place makes
        # the read raise OSError on every OS; HEAD still holds the committed file.
        repo, _ = self.released_repo(dist_tag=True)
        version = repo / "plugin" / "cli" / "src" / "specone" / "__init__.py"
        version.unlink()
        version.mkdir()
        code, out = run_size(repo)
        self.assertEqual(code, 1, out)
        self.assertIn("cannot read plugin/cli/src/specone/__init__.py", out)
        self.assertIsNone(SIZE_LINE.search(out), out)


class DistPluginReadmeTest(DistTestCase):
    """DIST-SIZE-AC03: the plugin's developer README is not on dist."""

    def test_DIST_SIZE_AC03_plugin_readme_not_on_dist_but_kept_in_repo(self) -> None:
        # DIST-SIZE-AC03: given a commit with plugin/README.md, make dist builds a
        # dist branch without it, and the file stays in the repository.
        repo = self.specone_repo(commit=False)
        plugin_readme = repo / "plugin" / "README.md"
        text = "# plugin dev notes\n\nSee [README](../README.md#install).\n"
        plugin_readme.write_text(text, encoding="utf-8")
        head = commit_all(repo, "main")
        build_dist(repo)
        self.assertFalse("plugin/README.md" in ls_tree(repo, "dist"), "plugin/README.md is on dist")
        self.assertFalse((repo / "build" / "dist" / "plugin" / "README.md").exists())
        self.assertIn("plugin/README.md", ls_tree(repo, "HEAD"))
        self.assertEqual(git(repo, "rev-parse", "HEAD"), head)
        self.assertEqual(plugin_readme.read_text(encoding="utf-8"), text)

    def test_DIST_SIZE_AC03_root_readme_still_on_dist_with_links_and_skip_removed(self) -> None:
        # DIST-SIZE-AC03: the root README.md is still on dist, with dist:skip blocks
        # removed; links to files that do not ship become GitHub links (amended by
        # DIST-COMPLETE-AC02).
        repo = self.specone_repo(commit=False)
        (repo / "README.md").write_text(
            "# specone\n\nSee [use cases](docs/USE_CASES.md#x), [license](LICENSE) "
            "and [plugin notes](plugin/README.md).\n"
            "<!-- dist:skip -->\nMaintainers run make dist.\n<!-- /dist:skip -->\nEnd.\n",
            encoding="utf-8",
        )
        (repo / "plugin" / "README.md").write_text("dev notes\n", encoding="utf-8")
        commit_all(repo, "main")
        build_dist(repo)
        self.assertIn("README.md", ls_tree(repo, "dist"))
        readme = " ".join(git(repo, "show", "dist:README.md").split())
        blob = "https://github.com/visieai/specone/blob/main/"
        self.assertIn(
            f"See [use cases]({blob}docs/USE_CASES.md#x), [license](LICENSE) "
            f"and [plugin notes]({blob}plugin/README.md).",
            readme,
        )
        self.assertNotIn("Maintainers", readme)
        self.assertNotIn("dist:skip", readme)
        self.assertIn("End.", readme)
        self.assertFalse("plugin/README.md" in ls_tree(repo, "dist"), "plugin/README.md is on dist")


if __name__ == "__main__":
    unittest.main()
