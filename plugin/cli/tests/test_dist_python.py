"""Tests for the shipped Python and `make dist-test` (spec: DIST-SIZE).

DIST-SIZE-AC06: `make dist` leaves comments and docstrings out of the Python files it
ships, keeps every line number, and refuses a file it cannot prove equal. `make
dist-test` runs the CLI tests on these files in a copy of the repository.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import shutil
import subprocess
import sys
import tokenize
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.git_support import commit_all, git
from tests.test_dist import DistTestCase, dist_module, git_environment, ls_tree, run_dist
from tests.test_dist_size import run_size, tree_measure

REPO = Path(__file__).resolve().parents[3]
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
CLI = "plugin/cli/src/specone/cli.py"
EXTRA = "plugin/cli/src/specone/extra_mod.py"


def dist_test_module() -> Any:
    """Loads `scripts/dist_test.py` by path (typed `Any`: it may not exist yet)."""
    dist_module()
    path = REPO / "scripts" / "dist_test.py"
    spec = importlib.util.spec_from_file_location("specone_dist_test_script", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def comments(text: str) -> list[str]:
    """Returns the comments of a Python text."""
    tokens = tokenize.generate_tokens(io.StringIO(text).readline)
    return [t.string for t in tokens if t.type == tokenize.COMMENT]


def docstrings(text: str) -> list[str]:
    """Returns the docstring of every function and class of a Python text."""
    nodes = [n for n in ast.walk(ast.parse(text)) if isinstance(n, DEFS)]
    return [d for d in (ast.get_docstring(n, clean=False) for n in nodes) if d is not None]


class DistPythonTest(unittest.TestCase):
    """DIST-SIZE-AC06: the dist form of one Python file."""

    def form(self, source: str) -> str:
        got: bytes = dist_module().dist_python("a/b.py", source.encode("utf-8"))
        return got.decode("utf-8")

    def test_DIST_SIZE_AC06_comments_and_docstrings_go_and_lines_stay(self) -> None:
        source = (
            "#!/usr/bin/env python3\n"
            '"""Top é\n\nstays."""\n'
            "# a comment\n"
            "import os  # noqa: F401\n"
            "class A:\n"
            '    """One line."""\n'
            "    x: int = 1  # type: ignore[assignment]\n"
            "\n"
            "    def f(self):\n"
            '        r"""é two\n'
            "\n"
            '        lines."""\n'
            "        # why\n"
            '        return "# not a comment", """kept\n'
            '        # text"""\n'
            "\n"
            'def g(): """x"""\n'
            'async def h(): """é"""; return 1  # é\n'
            "y = [  # é\n"
            "    1,\n"
            "]"
        )
        want = (
            "#!/usr/bin/env python3\n"
            '"""Top é\n\nstays."""\n'
            "\n"
            "import os\n"
            "class A:\n"
            '    "."\n'
            "    x: int = 1\n"
            "\n"
            "    def f(self):\n"
            '        "."\n'
            "\n"
            "\n"
            "\n"
            '        return "# not a comment", """kept\n'
            '        # text"""\n'
            "\n"
            'def g(): "."\n'
            'async def h(): "."; return 1\n'
            "y = [\n"
            "    1,\n"
            "]"
        )
        self.assertEqual(self.form(source), want)

    def test_DIST_SIZE_AC06_odd_line_ends_keep_every_line_number(self) -> None:
        for source in (
            "x = 1  # a\r\ny = 2\r\n",
            'x = "\u2028"  # a\ny = 2\n',
            "x = 1\n\x0c\n# a\ny = 2\n",
        ):
            with self.subTest(source=source):
                got = self.form(source)
                self.assertEqual(comments(got), [])
                lines = [[n.lineno for n in ast.parse(t).body] for t in (source, got)]
                self.assertEqual(*lines)

    def test_DIST_SIZE_AC06_every_shipped_file_keeps_its_program(self) -> None:
        # The real files: no comment, only "." docstrings, the top text and lines as before.
        files = sorted((REPO / "plugin" / "cli" / "src").rglob("*.py"))
        self.assertGreater(len(files), 40)
        for path in files:
            with self.subTest(path=path.name):
                source = path.read_text(encoding="utf-8")
                got = self.form(source)
                self.assertEqual([c for c in comments(got) if not c.startswith("#!")], [])
                self.assertEqual(set(docstrings(got)) - {"."}, set())
                self.assertEqual(len(docstrings(got)), len(docstrings(source)))
                self.assertEqual(
                    ast.get_docstring(ast.parse(got)), ast.get_docstring(ast.parse(source))
                )
                self.assertEqual(got.count("\n"), source.count("\n"))

    def test_DIST_SIZE_AC06_a_file_that_would_change_or_cannot_be_read_is_refused(self) -> None:
        dist = dist_module()
        cases = {
            "syntax": b"def f(:\n",
            "indent": b"def f():\n        x\n    y\n",
            "open": b"x = (\n",
            "null": b"x = 1\0\n",
            "not UTF-8": b'x = "\xe9"\n',
            "other encoding": '# -*- coding: latin-1 -*-\nx = "é"\n'.encode(),
            "code after a long docstring": b'def f():\n    """a\n    b"""; return 1\n',
        }
        for name, data in cases.items():
            with self.subTest(name=name), self.assertRaisesRegex(dist.DistError, r"a/b\.py"):
                dist.dist_python("a/b.py", data)


class DistPythonBuildTest(DistTestCase):
    """DIST-SIZE-AC06: `make dist` and `dist.py size` use the dist form."""

    def test_DIST_SIZE_AC06_dist_ships_the_form_and_size_measures_it(self) -> None:
        repo = self.specone_repo(commit=True)
        source = (repo / CLI).read_bytes()
        code, out = run_dist(repo)
        self.assertEqual(code, 0, out)
        shipped = git(repo, "show", f"dist:{CLI}")
        self.assertEqual(comments(shipped), [])
        self.assertEqual(
            (repo / "build" / "dist" / CLI).read_text(encoding="utf-8").strip(), shipped
        )
        self.assertEqual((repo / CLI).read_bytes(), source)
        self.assertEqual(git(repo, "status", "--porcelain"), "")
        for path in ls_tree(repo, "dist"):  # every other file ships as it is
            if not path.endswith((".py", "README.md")):
                blobs = [git(repo, "rev-parse", f"{ref}:{path}") for ref in ("HEAD", "dist")]
                self.assertEqual(blobs[0], blobs[1], path)
        files, kb = tree_measure(repo, "dist")
        code, out = run_size(repo)
        self.assertIn(f"dist: {files} files, {kb} KB (", out)
        done = subprocess.run(
            [sys.executable, str(repo / "build" / "dist" / "specone"), "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_DIST_SIZE_AC06_a_refused_file_makes_no_dist_commit(self) -> None:
        repo = self.specone_repo(commit=True)
        (repo / EXTRA).write_text("def f(:\n", encoding="utf-8")
        commit_all(repo, "broken")
        for run in (run_dist, run_size):
            code, out = run(repo)
            self.assertEqual(code, 1, out)
            self.assertIn(EXTRA, out)
        self.assertEqual(git(repo, "branch", "--list", "dist"), "")
        self.assertFalse((repo / "build" / "dist").exists())


class DistTestTargetTest(DistTestCase):
    """DIST-SIZE-AC06: `make dist-test` tests the shipped Python in a copy."""

    def small_repo(self) -> Path:
        """A repository with one CLI file, its tests and the real test runner."""
        repo = self.tmp() / "small repo"
        files = {
            "plugin/cli/src/specone/__init__.py": "",
            "plugin/cli/src/specone/a.py": 'def f():\n    """Doc."""\n    return 1  # one\n',
            "plugin/cli/tests/__init__.py": "",
            "plugin/cli/tests/test_a.py": (
                "import unittest\nfrom specone import a\n\n\n"
                "class ATest(unittest.TestCase):\n"
                "    def test_shipped(self):\n"
                '        self.assertEqual((a.f(), a.f.__doc__), (1, "."))\n\n'
                "    def test_source(self):\n"
                '        self.assertEqual(a.f.__doc__, "Doc.")\n'
            ),
        }
        for rel, text in files.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8")
        (repo / "scripts").mkdir()
        for name in ("par_tests.py", "strict_tests.py"):
            shutil.copy(REPO / "scripts" / name, repo / "scripts" / name)
        git(repo, "init", "-q")
        commit_all(repo, "main")
        return repo

    def run_it(self, repo: Path, skip: dict[str, str], git_dir: str = "") -> tuple[int, str]:
        extra = {"PYTHONPATH": str(repo / "plugin" / "cli" / "src")}
        if git_dir:
            extra |= {"GIT_DIR": git_dir, "GIT_INDEX_FILE": f"{git_dir}/index"}
        module = dist_test_module()
        out = io.StringIO()
        with (
            git_environment(**extra),
            mock.patch.object(module, "SKIP", skip),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            code = module.main(["--repo", str(repo)])
        return int(code), out.getvalue()

    def test_DIST_SIZE_AC06_dist_test_runs_the_suite_on_the_shipped_form(self) -> None:
        repo = self.small_repo()
        (repo / "plugin/cli/src/specone/a.py").write_text("broken(", encoding="utf-8")  # not HEAD
        before = git(repo, "status", "--porcelain", "--ignored")
        code, out = self.run_it(repo, {"test_a.ATest.test_source": "reads a docstring"})
        self.assertEqual(code, 0, out)
        self.assertIn("2 tests", out)
        code, out = self.run_it(repo, {})
        self.assertEqual(code, 1, out)
        self.assertIn("test_source", out)
        self.assertEqual(git(repo, "status", "--porcelain", "--ignored"), before)
        self.assertEqual(len(git(repo, "worktree", "list").splitlines()), 1)

    def test_DIST_SIZE_AC06_git_variables_of_the_caller_do_not_reach_the_copy(self) -> None:
        # Review finding dist-test-inherits-git-env: a git hook sets GIT_DIR.
        repo, other = self.small_repo(), self.small_repo()
        skip = {"test_a.ATest.test_source": "reads a docstring"}
        code, out = self.run_it(repo, skip, git_dir=str(other / ".git"))
        self.assertEqual(code, 0, out)
        for folder in (repo, other):
            self.assertNotEqual(git(folder, "rev-parse", "--abbrev-ref", "HEAD"), "HEAD")
            self.assertEqual(git(folder, "status", "--porcelain"), "")

    def test_DIST_SIZE_AC06_a_left_out_test_that_is_gone_fails_the_run(self) -> None:
        for name in ("test_a.ATest.test_gone", "test_gone.ATest.test_a"):
            with self.subTest(name=name):
                code, out = self.run_it(self.small_repo(), {name: "why"})
                self.assertEqual(code, 1, out)
                self.assertIn(
                    name.rsplit(".", 1)[1] if name.startswith("test_a.") else "test_gone", out
                )

    def test_DIST_SIZE_AC06_each_left_out_test_has_a_reason(self) -> None:
        for name, reason in dist_test_module().SKIP.items():
            with self.subTest(name=name):
                self.assertGreater(len(reason.split()), 3)

    @unittest.skipUnless(shutil.which("make"), "make not installed")
    def test_DIST_SIZE_AC06_make_dist_test_runs_the_script(self) -> None:
        done = subprocess.run(
            ["make", "-n", "dist-test", "PY=/the/py"],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("/the/py scripts/dist_test.py", done.stdout)


if __name__ == "__main__":
    unittest.main()
