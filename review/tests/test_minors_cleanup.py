"""Tests for MINORS-CLEANUP (review Action part): one head-file helper.

MINORS-CLEANUP-AC03: `workspace.head_file(head, rel)` returns the resolved
path of a regular file inside the head tree, or None; it never raises and
never reads the file. The four hand-written checks in `fork.py`, `run.py`
(two) and `store.py` use it. A real git commit whose `specs-path` entry is a
symlink to an outside folder adds no spec to the review map.

`head_file` is looked up inside each test, so a missing helper is an
assertion failure, not a load error.
"""

from __future__ import annotations

import ast
import builtins
import inspect
import os
import shutil
import stat
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from specone_review import fork, mapping, run, store, workspace
from specone_review.diff import parse_diff
from specone_review.gitcmd import Git
from specone_review.specone_cli import SpeconeCli
from tests.support.git_repo import GIT_EXE, make_repo
from tests.support.real_specone import SPECONE_ARGV

SPECS = "specs/features"


def head_file_fn(case: unittest.TestCase) -> Callable[[Path, str], Path | None]:
    """Returns `workspace.head_file`, or fails the test when it is missing."""
    fn = getattr(workspace, "head_file", None)
    if fn is None:
        case.fail("specone_review.workspace.head_file missing")
    return fn  # type: ignore[no-any-return]


def symlink_or_skip(case: unittest.TestCase, target: str | Path, link: Path) -> None:
    """Makes a symlink, or skips the test where symlinks are not allowed."""
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        case.skipTest("os.symlink is not available here")


def spec_md(spec_id: str, code: str) -> str:
    """Returns a valid specone `spec.md` with one AC whose code glob is `code`."""
    return (
        "---\n"
        f"id: {spec_id}\n"
        f"title: {spec_id.title()}\n"
        "status: draft\n"
        "owner: someone\n"
        f"code: [{code}]\n"
        "tests: [tests/test_x.py]\n"
        "depends_on: []\n"
        "last_reviewed: 2026-12-01\n"
        "---\n\n"
        f"# {spec_id.title()}\n\n"
        "## Purpose\n\nA feature.\n\n"
        "## Users and scenarios\n\n- Someone uses it.\n\n"
        "## Requirements\n\n- The system shall work.\n\n"
        "## Acceptance criteria\n\n"
        f"### {spec_id}-AC01: It works\n\n"
        "- **Given** a thing\n- **When** it runs\n- **Then** it works\n\n"
        "## Constraints and non-goals\n\n- None.\n\n"
        "## Open questions\n\nNone.\n\n"
        "## History\n\n- 2026-12-01: Created.\n"
    )


class HeadFileTest(unittest.TestCase):
    """MINORS-CLEANUP-AC03: the head-file helper's answers."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="specone-review-head-file-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.head = self.root / "head"
        (self.head / "a").mkdir(parents=True)
        self.file = self.head / "a" / "b.txt"
        self.file.write_text("inside\n", encoding="utf-8")
        self.outside = self.root / "outside.txt"
        self.outside.write_text("outside\n", encoding="utf-8")

    def test_MINORS_CLEANUP_AC03_regular_file_gives_resolved_path(self) -> None:
        head_file = head_file_fn(self)
        self.assertEqual(head_file(self.head, "a/b.txt"), self.file.resolve())

    def test_MINORS_CLEANUP_AC03_inside_symlink_gives_resolved_target(self) -> None:
        head_file = head_file_fn(self)
        symlink_or_skip(self, Path("a") / "b.txt", self.head / "link.txt")
        self.assertEqual(head_file(self.head, "link.txt"), self.file.resolve())

    def test_MINORS_CLEANUP_AC03_symlinked_head_gives_resolved_path(self) -> None:
        head_file = head_file_fn(self)
        linked_head = self.root / "linked-head"
        symlink_or_skip(self, self.head, linked_head)
        self.assertEqual(head_file(linked_head, "a/b.txt"), self.file.resolve())

    def test_MINORS_CLEANUP_AC03_rejected_paths_give_none(self) -> None:
        head_file = head_file_fn(self)
        cases = {
            "absolute outside": str(self.outside),
            "absolute inside": str(self.file),
            "empty": "",
            "dot-dot": "../outside.txt",
            "dot-dot inside a path": "a/../../outside.txt",
            "missing": "a/missing.txt",
            "folder": "a",
            "head itself": ".",
            "NUL byte": "a/b\x00.txt",
        }
        for name, rel in cases.items():
            with self.subTest(name):
                self.assertIsNone(head_file(self.head, rel))

    def test_MINORS_CLEANUP_AC03_outward_symlink_gives_none(self) -> None:
        head_file = head_file_fn(self)
        symlink_or_skip(self, self.outside, self.head / "out.txt")
        self.assertIsNone(head_file(self.head, "out.txt"))

    def test_MINORS_CLEANUP_AC03_outward_folder_symlink_gives_none(self) -> None:
        head_file = head_file_fn(self)
        symlink_or_skip(self, self.root, self.head / "up")
        self.assertIsNone(head_file(self.head, "up/outside.txt"))

    def test_MINORS_CLEANUP_AC03_symlink_loop_gives_none(self) -> None:
        # MINORS-CLEANUP-AC03: a path through a symlink loop gives None, never raises.
        head_file = head_file_fn(self)
        symlink_or_skip(self, "b", self.head / "loop-a")
        symlink_or_skip(self, "loop-a", self.head / "b")
        self.assertIsNone(head_file(self.head, "loop-a/x.txt"))

        # Before Python 3.13, `Path.resolve` raises RuntimeError on a loop;
        # make that happen on every version so the answer is checked everywhere.
        real_resolve = Path.resolve
        loop = self.head / "loop-a" / "x.txt"

        def loop_resolve(path: Path, *args: Any, **kwargs: Any) -> Path:
            if path == loop:
                raise RuntimeError("Symlink loop from 'loop-a'")
            return real_resolve(path, *args, **kwargs)

        with mock.patch.object(Path, "resolve", loop_resolve):
            try:
                found = head_file(self.head, "loop-a/x.txt")
            except RuntimeError:
                self.fail("head_file raised on a symlink loop instead of giving None")
        self.assertIsNone(found)

    def test_MINORS_CLEANUP_AC03_never_reads_the_file(self) -> None:
        head_file = head_file_fn(self)

        def no_read(*_args: Any, **_kwargs: Any) -> Any:
            raise AssertionError("head_file read a file")

        with (
            mock.patch.object(builtins, "open", no_read),
            mock.patch.object(Path, "open", no_read),
            mock.patch.object(Path, "read_bytes", no_read),
            mock.patch.object(Path, "read_text", no_read),
        ):
            found = head_file(self.head, "a/b.txt")
        self.assertEqual(found, self.file.resolve())

    @unittest.skipIf(os.name == "nt", "chmod cannot remove read access on Windows")
    def test_MINORS_CLEANUP_AC03_unreadable_file_still_gives_path(self) -> None:
        head_file = head_file_fn(self)
        self.file.chmod(0)
        self.addCleanup(self.file.chmod, stat.S_IRUSR | stat.S_IWUSR)
        self.assertEqual(head_file(self.head, "a/b.txt"), self.file.resolve())


def _calls_name(func: Callable[..., Any], name: str) -> bool:
    """Whether the source of `func` calls `name` (as `name(...)` or `x.name(...)`)."""
    tree = ast.parse(inspect.getsource(func).lstrip())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            callee = node.func
            if isinstance(callee, ast.Name) and callee.id == name:
                return True
            if isinstance(callee, ast.Attribute) and callee.attr == name:
                return True
    return False


HEAD_FILE_USERS: dict[str, Callable[..., Any]] = {
    "fork._read_texts": fork._read_texts,
    "run._texts": run._texts,
    "run._ac_lines": run._ac_lines,
    "store._code_at_head": store._code_at_head,
}
"""The four head-file checks MINORS-CLEANUP-AC03 moves onto `head_file`."""


class HeadFileUsersTest(unittest.TestCase):
    """MINORS-CLEANUP-AC03: the four head-file checks use the one helper."""

    def test_MINORS_CLEANUP_AC03_four_checks_call_head_file(self) -> None:
        for name, func in HEAD_FILE_USERS.items():
            with self.subTest(name):
                self.assertTrue(_calls_name(func, "head_file"), f"{name} does not call head_file")

    def test_MINORS_CLEANUP_AC03_four_checks_drop_their_own_check(self) -> None:
        for name, func in HEAD_FILE_USERS.items():
            with self.subTest(name):
                self.assertFalse(
                    _calls_name(func, "is_relative_to"), f"{name} still checks by hand"
                )

    def test_MINORS_CLEANUP_AC03_fork_still_reports_non_utf8_files(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="specone-review-fork-texts-"))
        self.addCleanup(shutil.rmtree, root, True)
        head = root / "head"
        head.mkdir()
        (head / "ok.md").write_text("fine\n", encoding="utf-8")
        (head / "bad.bin").write_bytes(b"\xff\xfe\x00bad")
        (head / "dir").mkdir()
        texts, not_text = fork._read_texts(head, {"ok.md", "bad.bin", "missing.md", "dir", ""})
        self.assertEqual(texts, {"ok.md": "fine\n"})
        self.assertEqual(not_text, ["bad.bin"])


@unittest.skipIf(GIT_EXE is None, "git is not installed")
class SymlinkSpecsPathTest(unittest.TestCase):
    """MINORS-CLEANUP-AC03 regression: a symlinked `specs-path` adds no outside spec."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="specone-review-symlink-specs-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.outside = self.root / "outside-specs"
        (self.outside / "evil").mkdir(parents=True)
        (self.outside / "evil" / "spec.md").write_text(spec_md("EVIL", "src/**"), encoding="utf-8")
        probe = self.root / "probe"
        symlink_or_skip(self, self.outside, probe)
        probe.unlink()

    def test_MINORS_CLEANUP_AC03_symlinked_specs_path_adds_no_outside_spec(self) -> None:
        base = {
            ".specone/config.toml": f'specs_dir = "{SPECS}"\n'.encode(),
            "README.md": b"# demo\n",
        }
        head = {**base, "src/app.py": b"x = 1\n"}
        repo = make_repo(self.root, base, head, symlinks={SPECS: str(self.outside)})
        git = Git(repo.work)
        trees = self.root / "trees"
        base_dir = workspace.materialize(git, repo.base_sha, trees / "base")
        head_dir = workspace.materialize(git, repo.head_sha, trees / "head")
        diff = parse_diff(git.diff(repo.base_sha, repo.head_sha))
        self.assertIn(SPECS, {f.path for f in diff}, "the symlink is not in the commit")

        result = mapping.build_map(base_dir, head_dir, diff, SpeconeCli(SPECONE_ARGV), SPECS)

        self.assertFalse((head_dir / SPECS).exists())
        self.assertNotIn("EVIL", result.touched)
        self.assertNotIn("EVIL", result.spec_files)
        self.assertNotIn("EVIL", result.hunks)
        self.assertEqual([c.spec_id for c in result.spec_changes], [])
        self.assertIn("src/app.py", result.not_covered)


if __name__ == "__main__":
    unittest.main()
