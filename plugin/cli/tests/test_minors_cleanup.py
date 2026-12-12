"""Tests for the CLI part of MINORS-CLEANUP (AC01, AC02).

AC01: `spec_folder(project, id, spec=s)` picks the same folder as without `s`.
AC02: `secrets.git_text` is the CLI's one text git helper; `workflow.git` is
gone and outputs stay the same on a detached HEAD and outside git.

Code under test is imported inside the tests, so missing code is an assertion
failure, not a load error.
"""

from __future__ import annotations

import ast
import dataclasses
import os
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import read_state, spec_md, write_state
from tests.git_support import git, git_env
from tests.support import make_project
from tests.test_workflow import AC1, AC2, SPEC, GuardHelpers, path_to, py_cmd

SRC = Path(__file__).resolve().parents[1] / "src" / "specone"
FEATURES = "specs/features"


def _tmp(unit: unittest.TestCase) -> Path:
    """Returns a resolved temporary folder removed after the test."""
    return Path(unit.enterContext(tempfile.TemporaryDirectory())).resolve()


def _symlink(unit: unittest.TestCase, link: Path, target: Path) -> None:
    """Makes a folder symlink, or skips the test when the OS refuses."""
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        unit.skipTest("os.symlink is not available here")


class SpecFolderAC01Test(unittest.TestCase):
    """MINORS-CLEANUP-AC01: a loaded spec never changes the chosen folder."""

    def setUp(self) -> None:
        self.root = make_project(
            _tmp(self),
            {
                f"{FEATURES}/alpha/spec.md": spec_md("ALPHA"),  # (a) lower-cased folder
                f"{FEATURES}/beta-renamed/spec.md": spec_md("BETA"),  # (b) other name
                f"{FEATURES}/beta/spec.md": spec_md("DECOY"),  # the guess holds another ID
                "docs/gamma-real/spec.md": spec_md("GAMMA"),  # (c) behind an inside link
                f"{FEATURES}/other/spec.md": spec_md("OTHER"),
            },
        )

    def project(self) -> Any:
        from specone.project import load_project

        return load_project(str(self.root))

    def loaded(self, rel: str) -> Any:
        """Parses `<root>/<rel>` as the caller's loaded spec."""
        from specone.spec import parse_spec

        path = self.root / rel
        return parse_spec(path.read_text(encoding="utf-8"), path, self.root)

    def candidates(self, matching: Any | None) -> dict[str, Any]:
        """The `spec=` values to try: matching, another spec's, and moved."""
        other = self.loaded(f"{FEATURES}/other/spec.md")
        found: dict[str, Any] = {"other spec": other}
        if matching is not None:
            found["matching"] = matching
            moved = self.root / FEATURES / "elsewhere" / "spec.md"
            found["moved path"] = dataclasses.replace(matching, path=moved)
        decoy = self.loaded(f"{FEATURES}/beta/spec.md")
        found["id mismatch at the guess"] = decoy
        return found

    def assert_same(self, spec_id: str, matching: Any | None, expected: Path) -> None:
        from specone.state import spec_folder

        project = self.project()
        plain = spec_folder(project, spec_id)
        self.assertEqual(plain.resolve(), expected.resolve())
        for label, given in self.candidates(matching).items():
            with self.subTest(spec_id=spec_id, spec=label):
                self.assertEqual(spec_folder(project, spec_id, spec=given), plain)

    def test_MINORS_CLEANUP_AC01_lower_cased_folder(self) -> None:
        # MINORS-CLEANUP-AC01 (a): the lower-cased folder, with and without spec=.
        matching = self.loaded(f"{FEATURES}/alpha/spec.md")
        self.assert_same("ALPHA", matching, self.root / FEATURES / "alpha")

    def test_MINORS_CLEANUP_AC01_folder_name_differs_from_id(self) -> None:
        # MINORS-CLEANUP-AC01 (b): the folder named by the front matter wins,
        # even when the lower-cased guess holds another spec.
        matching = self.loaded(f"{FEATURES}/beta-renamed/spec.md")
        self.assert_same("BETA", matching, self.root / FEATURES / "beta-renamed")

    def test_MINORS_CLEANUP_AC01_symlink_inside_project(self) -> None:
        # MINORS-CLEANUP-AC01 (c): a spec folder that is a symlink inside the project.
        from specone.state import spec_folder

        _symlink(self, self.root / FEATURES / "gamma", self.root / "docs" / "gamma-real")
        matching = self.loaded(f"{FEATURES}/gamma/spec.md")
        plain = spec_folder(self.project(), "GAMMA")
        self.assertTrue(plain.resolve().is_relative_to(self.root))
        self.assert_same("GAMMA", matching, plain)

    def test_MINORS_CLEANUP_AC01_symlink_outside_project_raises(self) -> None:
        # MINORS-CLEANUP-AC01 (d): a folder leading outside raises SpeconeError both ways.
        from specone.command import SpeconeError
        from specone.state import spec_folder

        outside = _tmp(self) / "delta"
        outside.mkdir()
        (outside / "spec.md").write_text(spec_md("DELTA"), encoding="utf-8")
        _symlink(self, self.root / FEATURES / "delta", outside)
        project = self.project()
        with self.assertRaises(SpeconeError):
            spec_folder(project, "DELTA")
        matching = self.loaded(f"{FEATURES}/delta/spec.md")
        for label, given in self.candidates(matching).items():
            with self.subTest(spec=label), self.assertRaises(SpeconeError):
                spec_folder(project, "DELTA", spec=given)

    def test_MINORS_CLEANUP_AC01_id_with_no_spec_yet(self) -> None:
        # MINORS-CLEANUP-AC01 (e): an ID with no spec gets the lower-cased folder.
        self.assert_same("EPSILON", None, self.root / FEATURES / "epsilon")


def _is_git_call(node: ast.AST) -> bool:
    """True for `git(...)` or `<x>.git(...)` (the raw runner), not `git_text`."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == "git") or (
        isinstance(func, ast.Attribute) and func.attr == "git"
    )


def _git_source(node: ast.AST, names: set[str]) -> bool:
    """True when `node` is git output: a git call, `git(...) or b""`, or a name bound to one."""
    if _is_git_call(node):
        return True
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        return _git_source(node.values[0], names)
    return isinstance(node, ast.Name) and node.id in names


def _decoded_git_text(func: ast.FunctionDef | ast.AsyncFunctionDef) -> list[int]:
    """Lines in `func` (not its nested functions) that decode and strip git output."""
    own: list[ast.AST] = []
    todo: list[ast.AST] = list(func.body)
    while todo:
        node = todo.pop()
        own.append(node)
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
            todo.extend(ast.iter_child_nodes(node))
    names = {
        target.id
        for node in own
        if isinstance(node, ast.Assign) and _is_git_call(node.value)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    lines = []
    for node in own:
        # `<decoded>.strip()`: text, not a parsed `-z` listing.
        if not (isinstance(node, ast.Attribute) and node.attr == "strip"):
            continue
        call = node.value
        if not isinstance(call, ast.Call):
            continue
        fn = call.func
        if isinstance(fn, ast.Attribute) and fn.attr == "fsdecode" and call.args:
            source: ast.AST = call.args[0]
        elif isinstance(fn, ast.Attribute) and fn.attr == "decode":
            source = fn.value
        else:
            continue
        if _git_source(source, names):
            lines.append(node.lineno)
    return lines


# Text reads the design keeps on the raw runner (its file list names only
# approve.py:766 and :935, branch.py, map.py, tools.py and workflow.py): for
# example an empty `--show-prefix` means the repository root, so `git_text`'s
# None would change behaviour. Each entry is `module:function`.
KEPT_ON_RAW_GIT = {
    "approve.py:_baseline_fields",
    "context.py:changed_files",
    "context.py:secret_renames",
    "context.py:_secret_copies",
    "context.py:uncommitted_files",
    "context.py:_sparse_checkout",
    "findings.py:_older_changed",
}


def _scan() -> dict[str, list[int]]:
    """Maps `module:function` to the lines that decode and strip git output."""
    found: dict[str, list[int]] = {}
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                lines = _decoded_git_text(node)
                if lines:
                    found[f"{path.relative_to(SRC).as_posix()}:{node.name}"] = lines
    return found


class OneTextGitHelperAC02Test(unittest.TestCase):
    """MINORS-CLEANUP-AC02: `secrets.git_text` is the one text git helper (source checks)."""

    def test_MINORS_CLEANUP_AC02_workflow_git_is_gone(self) -> None:
        # MINORS-CLEANUP-AC02: `specone.workflow.git` does not exist.
        from specone import workflow

        self.assertFalse(hasattr(workflow, "git"), "specone.workflow.git still exists")

    def test_MINORS_CLEANUP_AC02_git_text_is_the_text_helper(self) -> None:
        # MINORS-CLEANUP-AC02: git_text returns stripped text, or None for empty output.
        from specone import secrets

        root = _tmp(self)
        with mock.patch.dict(os.environ, git_env(), clear=True):
            self.assertIsNone(secrets.git_text(root, "rev-parse", "HEAD"))  # outside git
            git(root, "init", "-q", "-b", "main")
            git(root, "commit", "-q", "--allow-empty", "-m", "x")
            head = git(root, "rev-parse", "HEAD")
            self.assertEqual(secrets.git_text(root, "rev-parse", "HEAD"), head)
            git(root, "checkout", "-q", "--detach")
            self.assertIsNone(secrets.git_text(root, "branch", "--show-current"))
        self.assertIsNone(secrets.git_text(None, "rev-parse", "HEAD"))

    def test_MINORS_CLEANUP_AC02_no_other_decoded_git_text(self) -> None:
        # MINORS-CLEANUP-AC02: outside `secrets.git_text`, no function decodes and
        # strips git output (the source test). `-z` listings are parsed, not text.
        found = _scan()
        self.assertIn("secrets.py:git_text", found, "the scan no longer sees git_text")
        stale = sorted(KEPT_ON_RAW_GIT - set(found))
        self.assertEqual(stale, [], "allow-list entries that no longer decode git text")
        extra = {
            name: lines
            for name, lines in found.items()
            if name != "secrets.py:git_text" and name not in KEPT_ON_RAW_GIT
        }
        self.assertEqual(extra, {}, "decode git output with secrets.git_text instead")


class DetachedAndOutsideGitAC02Test(GuardHelpers):
    """MINORS-CLEANUP-AC02: outputs stay the same on a detached HEAD and outside git."""

    def setUp(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))

    def detached(self) -> tuple[Path, str]:
        """DEMO committed in a repository whose HEAD is detached; returns root and HEAD."""
        root = self.git_ready()
        git(root, "config", "user.name", "Anna Example")
        git(root, "config", "user.email", "anna@example.invalid")
        git(root, "checkout", "-q", "--detach")
        self.assertEqual(git(root, "branch", "--show-current"), "")
        return root, git(root, "rev-parse", "HEAD")

    def outside(self) -> Path:
        """DEMO in a folder that is not in git."""
        return self.project(
            config='[[apps]]\nname = "app"\npath = "."\ntest = "true"\n',
            extra={"tests/test_demo.py": f"# covers {AC1} and {AC2}\n", "src.py": "x = 1\n"},
        )

    def each(self) -> list[tuple[str, Path, str | None]]:
        root, head = self.detached()
        return [("detached HEAD", root, head), ("outside git", self.outside(), None)]

    def test_MINORS_CLEANUP_AC02_context_same(self) -> None:
        # MINORS-CLEANUP-AC02: `context` works the same on a detached HEAD and outside git.
        for label, root, _head in self.each():
            with self.subTest(label):
                write_state(root, SPEC, state="implementing", history=path_to("implementing"))
                code, payload = self.cli(root, "context", SPEC, "--task", "1.1")
                self.assertEqual(code, 0, payload)
                self.assertIs(payload["ok"], True)
                self.assertEqual(payload["id"], SPEC)
                self.assertEqual(payload["state"]["state"], "implementing")

    def test_MINORS_CLEANUP_AC02_testrun_commit_same(self) -> None:
        # MINORS-CLEANUP-AC02: a run records HEAD when detached, and None outside git.
        for label, root, head in self.each():
            with self.subTest(label):
                write_state(root, SPEC, state="implementing", history=path_to("implementing"))
                _code, payload = self.cli(root, "testrun", SPEC, "--phase", "red")
                self.assertEqual(payload["run"]["commit"], head)
                self.assertEqual(read_state(root, SPEC)["runs"][-1]["commit"], head)

    def test_MINORS_CLEANUP_AC02_done_same(self) -> None:
        # MINORS-CLEANUP-AC02: `done` gives the same result on a detached HEAD and outside git.
        results: dict[str, tuple[int, list[str]]] = {}
        for label, root, _head in self.each():
            with self.subTest(label):
                self.ready_for_done(root)
                code, payload = self.cli(
                    root, "testrun", SPEC, "--phase", "verify", "--cmd", py_cmd("print(1)")
                )
                self.assertEqual(code, 0, payload)
                code, payload = self.move(root, SPEC, "done")
                results[label] = (code, sorted(self.codes(payload.get("refusals") or [])))
        self.assertEqual(results, EXPECTED_DONE)

    def test_MINORS_CLEANUP_AC02_git_user_same(self) -> None:
        # MINORS-CLEANUP-AC02: the approver name is read the same way.
        from specone.approve import git_identity
        from specone.project import load_project

        root, _head = self.detached()
        self.assertEqual(
            git_identity(load_project(str(root))),
            {"name": "Anna Example", "email": "anna@example.invalid"},
        )
        self.assertEqual(
            git_identity(load_project(str(self.outside()))), {"name": None, "email": None}
        )

    def test_MINORS_CLEANUP_AC02_new_owner_same(self) -> None:
        # MINORS-CLEANUP-AC02: `new` takes its owner from `git config user.name`
        # on a detached HEAD, and from the login name outside git.
        cases: list[tuple[str, Path, Callable[[], str]]] = [
            ("detached HEAD", self.detached()[0], lambda: "Anna Example"),
            ("outside git", self.outside(), lambda: "login-name"),
        ]
        for label, root, owner in cases:
            with self.subTest(label), mock.patch("getpass.getuser", return_value="login-name"):
                code, payload = self.cli(root, "new", "OWNERCHECK", "--title", "Owner check")
                self.assertEqual(code, 0, payload)
                spec_file = root / payload["file"]
                self.assertIn(f"owner: {owner()}", spec_file.read_text(encoding="utf-8"))


EXPECTED_DONE: dict[str, tuple[int, list[str]]] = {
    "detached HEAD": (0, []),
    # Outside git a verify run has no commit, so it does not count (CLI-WORKFLOW-AC03).
    "outside git": (1, ["done_verify_missing"]),
}
"""`done` before this spec: exit code and refusal codes."""


if __name__ == "__main__":
    unittest.main()
