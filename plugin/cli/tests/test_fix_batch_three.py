"""Tests for the fixes of older specs' open findings (spec: FIX-BATCH-THREE).

Every test name carries the AC it covers. The code under test is imported
inside each test, so a missing function fails an assertion, not the load of
this file. Some tests guard behavior that already holds (a regression guard
named in the AC); each AC also has at least one test that fails before the fix.
"""

from __future__ import annotations

import contextlib
import errno
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import read_state, spec_rel, state_file, write_state
from tests.git_support import git, git_env
from tests.support import WINDOWS, run_cli
from tests.test_findings_close import CONFIG as CLOSE_CONFIG
from tests.test_findings_close import CloseCase, finding
from tests.test_full_diff import SECRET_LINE, FullDiffCase
from tests.test_proof_inputs import CONFIG as PROOF_CONFIG
from tests.test_proof_inputs import OldApprovalCase, spec_with
from tests.test_stack_drift import (
    CONFIG as STACK_CONFIG,
)
from tests.test_stack_drift import (
    ROOT_APP,
    StackDriftCase,
    issues_of,
    stack_file,
    stack_md,
)
from tests.test_step_knowledge import APP, COMMON, MODULE, RoleCase, knowledge_paths
from tests.test_workflow import SPEC

REPO = Path(__file__).resolve().parents[3]
SRC = Path(__file__).resolve().parents[1] / "src"
FUTURE = "2099-01-01T00:00:00Z"  # a first report after the repository's commit
PAST = "2000-01-01T00:00:00Z"  # a first report before any commit
UNKNOWN = [{"id": "F1", "reason": "baseline unknown"}]


def secret_fixture_name() -> str:
    """A file name the CLI treats as secret, built from its own denylist.

    The test never holds a real secret: the file is written in a temporary
    project with a fake value (as the HARDENING tests do).
    """
    from specone.secrets import DENYLIST

    suffix = next(p for p in DENYLIST if p.startswith("*."))[1:]
    return f"fixture{suffix}"


# --- FIX-BATCH-THREE-AC01, AC02, AC03: findings that cannot be checked ------


class OlderCase(CloseCase):
    """Helpers for older findings (no baseline) and git calls that fail."""

    def older(self, root: Path, first_seen: str = FUTURE, **changes: Any) -> None:
        """Records F1 and makes it an older finding first seen at `first_seen`."""
        self.add(root, [finding(file=changes.pop("file", "src/a.py"))])
        self.edit_finding(root, baseline=None, first_seen=first_seen, **changes)

    def failing(
        self, matches: Callable[[Sequence[str]], bool], result: tuple[int, bytes] | None
    ) -> Any:
        """Patches `run_quietly` so the git call that `matches` returns `result`.

        Args:
            matches: Tells, from the full argv, whether a call is the one to fail.
            result: `(exit code, stdout)` for a non-zero exit, or None for a
                timeout or a program that cannot start.

        Returns:
            The patcher context.
        """
        from specone import secrets

        real = secrets.run_quietly

        def fake(argv: list[str], cwd: Path) -> tuple[int, bytes] | None:
            if matches(argv):
                return result
            return real(argv, cwd)

        return mock.patch.object(secrets, "run_quietly", side_effect=fake)

    def assert_unknown(self, payload: dict[str, Any]) -> None:
        self.assertEqual(self.status(payload)["status"], "open", payload)
        self.assertEqual(payload["kept_open"], UNKNOWN, payload)


def commit_lookup(argv: Sequence[str]) -> bool:
    """The `git log --before=<first_seen>` commit lookup of an older finding."""
    return any(str(a).startswith("--before=") for a in argv)


def diff_call(argv: Sequence[str]) -> bool:
    """The `git diff --name-only` call of an older finding."""
    return "diff" in argv and "--name-only" in argv


def tracked_check(argv: Sequence[str]) -> bool:
    """The tracked-file check of src/a.py (`git ls-files ... -- src/a.py`)."""
    return "ls-files" in argv and bool(argv) and argv[-1] == "src/a.py"


class OutsidePathAC01Test(OlderCase):
    """FIX-BATCH-THREE-AC01: a path outside the project keeps an older finding open."""

    def test_FIX_BATCH_THREE_AC01_outside_path_no_commit_before_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC01: no commit at or before the first report.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            (root.parent / "x.py").write_text("z = 1\n", encoding="utf-8")
            self.older(root, PAST)
            self.edit_finding(root, file="../x.py")
            payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC01_outside_path_not_in_git_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC01: a project that is not in git.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.project(config=CLOSE_CONFIG, extra={"src/a.py": "x = 1\n"})
            (root.parent / "x.py").write_text("z = 1\n", encoding="utf-8")
            self.older(root, FUTURE)
            self.edit_finding(root, file="../x.py")
            payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC01_outside_path_with_commit_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC01: regression guard, a commit before the first report.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.older(root, FUTURE)
            self.edit_finding(root, file="../x.py")
            payload = self.add(root, [])
            self.assert_unknown(payload)


class GitFailureAC02Test(OlderCase):
    """FIX-BATCH-THREE-AC02: a git failure keeps an older finding open."""

    def test_FIX_BATCH_THREE_AC02_commit_lookup_fails_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC02: the commit lookup exits non-zero or times out.
        for label, result in (("non-zero", (128, b"")), ("timeout", None)):
            with self.subTest(case=label), mock.patch.dict(os.environ, git_env(), clear=True):
                root = self.repo()
                self.older(root)
                with self.failing(commit_lookup, result):
                    payload = self.add(root, [])
                self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC02_diff_fails_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC02: regression guard, the diff exits non-zero or times out.
        for label, result in (("non-zero", (128, b"")), ("timeout", None)):
            with self.subTest(case=label), mock.patch.dict(os.environ, git_env(), clear=True):
                root = self.repo()
                self.older(root)
                with self.failing(diff_call, result):
                    payload = self.add(root, [])
                self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC02_tracked_check_timeout_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC02: the tracked-file check times out or cannot start
        # (run_quietly returns None for both).
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.older(root)
            with self.failing(tracked_check, None):
                payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC02_untracked_existing_file_closes(self) -> None:
        # FIX-BATCH-THREE-AC02: regression guard, an untracked file that exists
        # counts as changed.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            (root / "src/new.py").write_text("n = 1\n", encoding="utf-8")
            self.older(root, file="src/new.py")
            payload = self.add(root, [])
            self.assertEqual(self.status(payload)["status"], "fixed", payload)

    def test_FIX_BATCH_THREE_AC02_repo_without_commit_closes(self) -> None:
        # FIX-BATCH-THREE-AC02: regression guard, a repository with no commit yet.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.project(config=CLOSE_CONFIG, extra={"src/a.py": "x = 1\n"})
            git(root, "init", "-q", "-b", "main")
            self.older(root)
            payload = self.add(root, [])
            self.assertEqual(self.status(payload)["status"], "fixed", payload)


class UnreadableAC03Test(OlderCase):
    """FIX-BATCH-THREE-AC03: an unreadable file keeps a finding open."""

    def to_folder(self, root: Path) -> None:
        (root / "src/a.py").unlink()
        (root / "src/a.py").mkdir()
        (root / "src/a.py/inner.txt").write_text("i\n", encoding="utf-8")

    def to_link(self, root: Path, target: str) -> None:
        (root / "src/a.py").unlink()
        try:
            (root / "src/a.py").symlink_to(target)
        except OSError:
            self.skipTest("FIX-BATCH-THREE-AC03: symlinks are not available here")

    def read_error(self) -> Any:
        """Patches `read_bounded` so only src/a.py fails with a read error."""
        from specone import secrets

        real = secrets.read_bounded

        def fake(path: Path, limit: int) -> bytes:
            if Path(path).name == "a.py":
                raise OSError(errno.EIO, "read error")
            return real(path, limit)

        return mock.patch.object(secrets, "read_bounded", side_effect=fake)

    def test_FIX_BATCH_THREE_AC03_folder_with_baseline_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: a folder at the path is not "gone".
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            self.to_folder(root)
            payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC03_folder_older_finding_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: also without a baseline.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.older(root)
            self.to_folder(root)
            payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC03_read_error_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: a file with a read error.

        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            with self.read_error():
                payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC03_symlink_loop_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: a path that cannot be resolved; `findings add`
        # exits 0 (checked by `add`) with no internal error.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            self.to_link(root, "a.py")
            source = self.tmp() / "input.json"
            source.write_text("[]", encoding="utf-8")
            code, out, err = run_cli(
                [
                    *("findings", "add", SPEC, "--lens", "security", "--input", str(source)),
                    *("--root", str(root), "--json"),
                ]
            )
            self.assertNotIn("internal error", out + err)
            self.assertEqual(code, 0, out + err)
            self.assert_unknown(json.loads(out))

    def test_FIX_BATCH_THREE_AC03_dangling_symlink_closes(self) -> None:
        # FIX-BATCH-THREE-AC03: regression guard, nothing at the link's target: gone.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            self.to_link(root, "missing.py")
            payload = self.add(root, [])
            self.assertEqual(self.status(payload)["status"], "fixed", payload)

    def test_FIX_BATCH_THREE_AC03_missing_file_closes(self) -> None:
        # FIX-BATCH-THREE-AC03: regression guard, nothing at the path: gone.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            (root / "src/a.py").unlink()
            payload = self.add(root, [])
            self.assertEqual(self.status(payload)["status"], "fixed", payload)

    def test_FIX_BATCH_THREE_AC03_permission_error_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: `lstat` fails with a permission error, so the
        # path cannot be checked; only "no such file" or "not a folder" mean gone.
        real = os.lstat

        def fake(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
            if os.fspath(path).replace(os.sep, "/").endswith("src/a.py"):
                raise PermissionError(errno.EACCES, "permission denied", os.fspath(path))
            return real(path, *args, **kwargs)

        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            self.add(root, [finding()])
            with mock.patch("os.lstat", side_effect=fake):
                payload = self.add(root, [])
            self.assert_unknown(payload)

    def test_FIX_BATCH_THREE_AC03_nul_in_stored_path_is_unreadable(self) -> None:
        # FIX-BATCH-THREE-AC03: a stored path with a NUL byte cannot be checked;
        # it is unreadable, not a ValueError.
        from specone import findings

        root = self.repo()
        result: str | None = "ValueError"
        with contextlib.suppress(ValueError):  # a ValueError fails the assertion below
            result = findings._file_sha256(root, "src/a\x00.py")
        self.assertEqual(result, findings.UNREADABLE, "a NUL byte in the path must be unreadable")

    def test_FIX_BATCH_THREE_AC03_unreadable_at_report_stays_open(self) -> None:
        # FIX-BATCH-THREE-AC03: no valid baseline is stored for a file that
        # could not be read when reported; open until reported again.

        with mock.patch.dict(os.environ, git_env(), clear=True):
            root = self.repo()
            with self.read_error():
                self.add(root, [finding()])
            payload = self.add(root, [])
            self.assert_unknown(payload)
            self.add(root, [finding()])  # reported again: a readable baseline
            payload = self.add(root, [])
            self.assertEqual(self.status(payload)["status"], "open", payload)
            self.assertEqual(payload["kept_open"], [{"id": "F1", "reason": "file unchanged"}])


# --- FIX-BATCH-THREE-AC04, AC07: the AC section hash -------------------------

FENCE = "`" * 3
TILDE = "~" * 3


def ac_spec(body: str) -> str:
    """A spec with one AC whose section holds `body`, then a later section."""
    return (
        "# Demo\n\n## Purpose\n\nWhy.\n\n## Acceptance criteria\n\n"
        # The sample ID is split so test hygiene does not read it as a real AC ID.
        "### DEMO-"
        "AC01: One\n\n- **Given** a\n- **Then** b\n\n"
        f"{body}\n"
    )


class AcHashCase(unittest.TestCase):
    """Loads `ac_section_text` inside each test."""

    def section_text(self) -> Callable[[str], str]:
        try:
            from specone.findings import ac_section_text
        except ImportError:
            self.fail("specone.findings.ac_section_text is missing")
        return ac_section_text


class FenceAC04Test(AcHashCase):
    """FIX-BATCH-THREE-AC04: the AC hash reads fences like the spec parser."""

    def test_FIX_BATCH_THREE_AC04_tilde_line_does_not_close_backtick_fence(self) -> None:
        # FIX-BATCH-THREE-AC04: a `## ` line inside the block does not end the section.
        text_of = self.section_text()

        def spec(after: str) -> str:
            block = f"{FENCE}\n{TILDE}\n## Notes\n{after}\n{FENCE}"
            return ac_spec(block) + "\n## Constraints\n\nTail.\n"

        one, two = text_of(spec("after one")), text_of(spec("after two"))
        self.assertIn("after one", one)
        self.assertNotEqual(one, two)
        self.assertNotIn("Tail.", one)

    def test_FIX_BATCH_THREE_AC04_unclosed_fence_runs_to_end(self) -> None:
        # FIX-BATCH-THREE-AC04: an unclosed backtick fence holding a tilde line.
        text_of = self.section_text()
        one = text_of(ac_spec(f"{FENCE}\n{TILDE}\n## Notes\nafter one\n"))
        two = text_of(ac_spec(f"{FENCE}\n{TILDE}\n## Notes\nafter two\n"))
        self.assertIn("after one", one)
        self.assertNotEqual(one, two)

    def test_FIX_BATCH_THREE_AC04_plain_unclosed_fence_runs_to_end(self) -> None:
        # FIX-BATCH-THREE-AC04: regression guard, an unclosed fence with no tilde line.
        text_of = self.section_text()
        one = text_of(ac_spec(f"{FENCE}\n## Notes\nafter one\n"))
        self.assertIn("after one", one)

    def test_FIX_BATCH_THREE_AC04_tilde_fence_closes_only_with_tildes(self) -> None:
        # FIX-BATCH-THREE-AC04: the same rule for a tilde fence holding backticks.
        text_of = self.section_text()

        def spec(after: str) -> str:
            block = f"{TILDE}\n{FENCE}\n## Notes\n{after}\n{TILDE}"
            return ac_spec(block) + "\n## Constraints\n\nTail.\n"

        one, two = text_of(spec("after one")), text_of(spec("after two"))
        self.assertNotEqual(one, two)
        self.assertNotIn("Tail.", one)


LONG_HEADING_SCRIPT = """
import sys, time
from specone.findings import ac_section_text
text = "# Demo\\n\\n## a" + " " * 100000 + "b\\n\\n## Acceptance criteria\\n\\n- x\\n"
start = time.perf_counter()
ac_section_text(text)
print(time.perf_counter() - start)
"""


class LongHeadingAC07Test(AcHashCase):
    """FIX-BATCH-THREE-AC07: a long heading line is read in linear time."""

    def test_FIX_BATCH_THREE_AC07_long_heading_under_one_second(self) -> None:
        # FIX-BATCH-THREE-AC07: `## a`, 100,000 spaces, `b`; run in a child so a
        # slow pattern fails at the timeout instead of hanging the suite.
        env = {**os.environ, "PYTHONPATH": str(SRC)}
        try:
            done = subprocess.run(
                [sys.executable, "-c", LONG_HEADING_SCRIPT],
                capture_output=True,
                text=True,
                timeout=5,
                env=env,
                check=False,
            )
        except subprocess.TimeoutExpired:
            self.fail("FIX-BATCH-THREE-AC07: the AC section hash took over 5 seconds")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertLess(float(done.stdout.strip()), 1.0)

    def test_FIX_BATCH_THREE_AC07_heading_forms_still_found(self) -> None:
        # FIX-BATCH-THREE-AC07: regression guard, three heading forms.
        text_of = self.section_text()
        for heading in (
            "## Acceptance criteria",
            "##  Acceptance Criteria ##",
            "## acceptance criteria  ",
        ):
            with self.subTest(heading=heading):
                text = f"# Demo\n\n## Purpose\n\nWhy.\n\n{heading}\n\n- inside\n\n## Other\n\nout\n"
                self.assertEqual(text_of(text), "- inside")


# --- FIX-BATCH-THREE-AC05: rename candidates hashed one by one ---------------


class CopiesAC05Test(FullDiffCase):
    """FIX-BATCH-THREE-AC05: a failed batch hash still finds a secret's copy."""

    def test_FIX_BATCH_THREE_AC05_copy_found_when_batch_hash_fails(self) -> None:
        # FIX-BATCH-THREE-AC05: git cannot hash src/c.py, so the batch fails.
        from specone import context, secrets

        secret = secret_fixture_name()
        # The secret file is ignored, so only its content can tell that
        # notes.txt is a copy (git reports no rename or copy for it).
        root = self.branch()
        (root / ".gitignore").write_text(f"{secret}\n", encoding="utf-8")
        git(root, "add", ".gitignore")
        git(root, "commit", "-q", "-m", "ignore")
        (root / secret).write_text(SECRET_LINE + "\n", encoding="utf-8")
        (root / "notes.txt").write_text(SECRET_LINE + "\n", encoding="utf-8")
        (root / "src/c.py").write_text("unhashable_marker = 1\n", encoding="utf-8")
        real = secrets.git

        def fake(top: Path, *args: str) -> bytes | None:
            if args[:1] == ("hash-object",) and "src/c.py" in args:
                return None  # git cannot hash this file
            return real(top, *args)

        with (
            mock.patch.object(secrets, "git", side_effect=fake),
            mock.patch.object(context, "git", side_effect=fake),
        ):
            code, payload = self.cli(root, "findings", "scope", SPEC)
        self.assertEqual(code, 0, payload)
        self.assertIn("notes.txt", payload["secret_files"], payload)
        self.assertIn(secret, payload["secret_files"], payload)
        self.assertNotIn("src/c.py", payload["secret_files"], payload)
        self.assertTrue(payload["diff_file"], payload)
        text = (root / payload["diff_file"]).read_text("utf-8")
        self.assertNotIn("sk-live-0123456789abcdef", text)
        self.assertIn("unhashable_marker", text)


# --- FIX-BATCH-THREE-AC06: a NUL byte in a git argument ----------------------


class NulAC06Test(OldApprovalCase):
    """FIX-BATCH-THREE-AC06: a NUL byte in the approval time is a git failure."""

    def nul_project(self, in_git: bool) -> Path:
        """DEMO approved (old approval, no test_hash) with a NUL in its time."""
        root = self.project(spec=spec_with(test="make test"), config=PROOF_CONFIG)
        if in_git:
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "spec", "--date", "2026-01-01T00:00:00Z")
        write_state(root, SPEC, state="spec_review", history=_spec_review_history())
        code, payload = self.cli(root, "approve", SPEC, "--by", "owner")
        self.assertEqual(code, 0, payload)
        self.old_approval(root)
        state = read_state(root, SPEC)
        state["approval"]["at"] = "2026-12-01T00:00:00Z\x00x"
        state_file(root, SPEC).write_text(json.dumps(state), encoding="utf-8")
        (root / spec_rel(SPEC)).write_text(spec_with(test='"true"'), encoding="utf-8")
        return root

    def run_both(self, *args: str) -> tuple[tuple[int, str], tuple[int, str]]:
        """Runs a command on the NUL project in git and outside git."""
        results = []
        for in_git in (True, False):
            root = self.nul_project(in_git)
            code, out, err = run_cli([*args, "--root", str(root), "--json"])
            results.append((code, out + err))
        return results[0], results[1]

    def test_FIX_BATCH_THREE_AC06_validate_same_as_outside_git(self) -> None:
        # FIX-BATCH-THREE-AC06: `specone validate <ID> --json`.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            (git_code, git_out), (plain_code, plain_out) = self.run_both("validate", SPEC)
        self.assertNotIn("internal error", git_out)
        self.assertNotIn("internal error", plain_out)
        self.assertEqual(git_code, plain_code, git_out)
        issues = json.loads(git_out).get("issues", [])
        self.assertNotIn("approval_stale", [i.get("code") for i in issues])

    def test_FIX_BATCH_THREE_AC06_state_set_same_as_outside_git(self) -> None:
        # FIX-BATCH-THREE-AC06: `specone state set <ID> <state>`.
        with mock.patch.dict(os.environ, git_env(), clear=True):
            (git_code, git_out), (plain_code, plain_out) = self.run_both(
                "state", "set", SPEC, "planned"
            )
        self.assertNotIn("internal error", git_out)
        self.assertNotIn("internal error", plain_out)
        self.assertEqual(git_code, plain_code, git_out)
        self.assertNotIn("approval_stale", git_out)


def _spec_review_history() -> list[dict[str, Any]]:
    from tests.test_workflow import path_to

    return path_to("spec_review")


# --- FIX-BATCH-THREE-AC08: stack drift ignores dependency names --------------


class DriftAC08Test(StackDriftCase):
    """FIX-BATCH-THREE-AC08: stack drift compares runtimes and the package manager only."""

    def app(self, runtimes: tuple[Any, ...], deps: tuple[str, ...]) -> Any:
        from specone.stack.model import AppStack, Commands, Dependency

        dependencies = tuple(
            Dependency(name, "python", "main", "", "9.9.9", "pyproject.toml", 3, None)
            for name in deps
        )
        return AppStack(
            name="core",
            path=".",
            languages=("python",),
            kind="other",
            frameworks=(),
            runtimes=runtimes,
            candidates=runtimes,
            package_manager=None,
            dependencies=dependencies,
            commands=Commands(),
            warnings=(),
        )

    def python(self) -> Any:
        from specone.stack.model import RuntimeValue

        return RuntimeValue("python", ">=3.11", "pyproject.toml", 2, False)

    def test_FIX_BATCH_THREE_AC08_dependency_named_package_manager_ignored(self) -> None:
        # FIX-BATCH-THREE-AC08: no package-manager row, none detected.
        from specone.stack.stackmd import stack_drift

        text = stack_md("core", [("python", ">=3.11")], None)
        changes = stack_drift(text, self.app((self.python(),), ("package-manager",)))
        self.assertEqual(changes, [])

    def test_FIX_BATCH_THREE_AC08_dependency_named_python_ignored(self) -> None:
        # FIX-BATCH-THREE-AC08: a `python` row, no python runtime, a `python` dependency.
        from specone.stack.stackmd import stack_drift

        text = stack_md("core", [("python", ">=3.11")], None)
        changes = stack_drift(text, self.app((), ("python",)))
        self.assertEqual([(c.name, c.old, c.new) for c in changes], [("python", ">=3.11", None)])

    def test_FIX_BATCH_THREE_AC08_validate_python_dependency_not_a_runtime(self) -> None:
        # FIX-BATCH-THREE-AC08: a `python` dependency, no python runtime detected:
        # validate still reports the stack.md python row as changed.
        pyproject = '[project]\nname = "core"\ndependencies = ["python>=1"]\n'
        root = self.project(
            {
                STACK_CONFIG: ROOT_APP,
                "pyproject.toml": pyproject,
                stack_file("core"): stack_md("core", [("python", ">=3.11")], None),
            }
        )
        _code, payload = self.validate(root)
        issues = issues_of(payload, "stack_changed")
        self.assertEqual(len(issues), 1, issues)
        self.assertIn("python >=3.11 in stack.md, - detected", issues[0]["message"])

    def test_FIX_BATCH_THREE_AC08_validate_reports_no_stack_changed(self) -> None:
        # FIX-BATCH-THREE-AC08: `specone validate` with no spec IDs.
        pyproject = (
            '[project]\nname = "core"\nrequires-python = ">=3.11"\n'
            'dependencies = ["package-manager>=1"]\n'
        )
        root = self.project(
            {
                STACK_CONFIG: ROOT_APP,
                "pyproject.toml": pyproject,
                stack_file("core"): stack_md("core", [("python", ">=3.11")], None),
            }
        )
        _code, payload = self.validate(root)
        self.assertEqual(issues_of(payload, "stack_changed"), [])


# --- FIX-BATCH-THREE-AC09: trimmed roles keep only the app's module files -----

COMMON_MODULE = f"{COMMON}/modules/common-mod.md"
NESTED_MODULE = f"{APP}/notes/modules/nested-mod.md"
EXTRA_TEXT = "Extra module notes. " * 40


class ModulesAC09Test(RoleCase):
    """FIX-BATCH-THREE-AC09: trimmed roles drop module files outside the app's `modules/`."""

    def with_extras(self) -> Path:
        root = self.project()
        for rel in (COMMON_MODULE, NESTED_MODULE):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(EXTRA_TEXT, encoding="utf-8")
        return root

    def test_FIX_BATCH_THREE_AC09_extras_listed_without_role(self) -> None:
        # FIX-BATCH-THREE-AC09: regression guard, the output without --role lists both.
        payload = self.context(self.with_extras())
        paths = knowledge_paths(payload["knowledge"])
        self.assertIn(COMMON_MODULE, paths)
        self.assertIn(NESTED_MODULE, paths)

    def test_FIX_BATCH_THREE_AC09_trimmed_roles_drop_extras(self) -> None:
        # FIX-BATCH-THREE-AC09: plan, test and implement.
        root = self.with_extras()
        plain = self.project()
        for role in ("plan", "test", "implement"):
            with self.subTest(role=role):
                payload = self.context(root, "--role", role)
                for key in ("knowledge", "files"):
                    paths = knowledge_paths(payload[key])
                    self.assertNotIn(COMMON_MODULE, paths, key)
                    self.assertNotIn(NESTED_MODULE, paths, key)
                    self.assertTrue(paths >= MODULE, key)
                base = self.context(plain, "--role", role)
                self.assertEqual(payload["estimated_tokens"], base["estimated_tokens"])

    def test_FIX_BATCH_THREE_AC09_app_named_modules_keeps_own_files(self) -> None:
        # FIX-BATCH-THREE-AC09: an app named `modules` (folder `apps/modules/`)
        # keeps its stack.md and conventions.md for plan, test and implement.
        root = self.project()
        config = root / ".specone/config.toml"
        config.write_text(
            config.read_text("utf-8").replace('name = "api"', 'name = "modules"', 1), "utf-8"
        )
        spec = root / spec_rel(SPEC)
        spec.write_text(spec.read_text("utf-8").replace("app: api", "app: modules", 1), "utf-8")
        app = ".specone/knowledge/apps/modules"
        (root / APP).rename(root / app)
        own = {f"{app}/stack.md", f"{app}/conventions.md"}
        for role in ("plan", "test", "implement"):
            with self.subTest(role=role):
                payload = self.context(root, "--role", role)
                self.assertEqual(payload["app"]["name"], "modules", payload["app"])
                for key in ("knowledge", "files"):
                    paths = knowledge_paths(payload[key])
                    self.assertTrue(own <= paths, f"{key}: {sorted(paths)}")

    def test_FIX_BATCH_THREE_AC09_review_role_unchanged_for_app_named_modules(self) -> None:
        # FIX-BATCH-THREE-AC09: `--role review` is the same as before, also for
        # an app named `modules`: every file under its folder is kept, as the
        # old rule did for any path with a `modules` part.
        root = self.project()
        config = root / ".specone/config.toml"
        config.write_text(
            config.read_text("utf-8").replace('name = "api"', 'name = "modules"', 1), "utf-8"
        )
        spec = root / spec_rel(SPEC)
        spec.write_text(spec.read_text("utf-8").replace("app: api", "app: modules", 1), "utf-8")
        app = ".specone/knowledge/apps/modules"
        (root / APP).rename(root / app)
        (root / app / "architecture.md").write_text("# Architecture\n", "utf-8")
        payload = self.context(root, "--role", "review")
        paths = knowledge_paths(payload["files"])
        self.assertIn(f"{app}/architecture.md", paths)

    def test_FIX_BATCH_THREE_AC09_review_role_unchanged(self) -> None:
        # FIX-BATCH-THREE-AC09: regression guard, --role review keeps today's rule.
        payload = self.context(self.with_extras(), "--role", "review")
        paths = knowledge_paths(payload["files"])
        self.assertIn(COMMON_MODULE, paths)
        self.assertIn(NESTED_MODULE, paths)
        self.assertTrue(paths >= MODULE)


# --- FIX-BATCH-THREE-AC10: the Windows launcher never starts a batch file -----


class StartedError(Exception):
    """Raised by the fake `run` with the argv the launcher would start."""

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self.argv = argv


class LauncherCase(unittest.TestCase):
    """Runs the launcher's `installed_cli` with a chosen PATH (FIX-BATCH-THREE-AC10)."""

    def launcher(self) -> dict[str, Any]:
        """The launcher's functions in `module` mode, without running `main()`."""
        text = (REPO / "plugin/cli/src/specone/templates/launcher.tmpl").read_text("utf-8")
        text = text.replace("{{MODE}}", '"module"').replace("{{TARGET}}", "None")
        body, _sep, _rest = text.rpartition("\nmain()")
        namespace: dict[str, Any] = {"__name__": "launcher_under_test"}
        # it takes the script's folder off `sys.path`: not off the one of the tests
        with mock.patch.object(sys, "path", ["", *sys.path]):
            exec(compile(body + "\n", "launcher.tmpl", "exec"), namespace)  # noqa: S102

        def fake_run(argv: list[str]) -> None:
            raise StartedError(list(argv))

        namespace["run"] = fake_run
        return namespace

    def folder(self, *names: str) -> str:
        top = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for name in names:
            (top / name).write_bytes(b"")
        return str(top)

    def started(
        self, folders: list[str], module: bool, pathext: str = ".COM;.EXE;.BAT;.CMD"
    ) -> list[str] | None:
        """Runs `installed_cli` with PATH `folders`; returns the argv it starts."""
        launcher = self.launcher()
        here = self.folder()
        env = {
            **{k: v for k, v in os.environ.items() if k != "SPECONE_LAUNCHER"},
            "PATH": os.pathsep.join(folders),
            "PATHEXT": pathext,
        }
        spec = object() if module else None
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch("importlib.util.find_spec", return_value=spec),
        ):
            try:
                launcher["installed_cli"](here, ["status"])
            except StartedError as started:
                return started.argv
        return None


@unittest.skipUnless(WINDOWS, "FIX-BATCH-THREE-AC10 runs on Windows only")
class LauncherAC10Test(LauncherCase):
    """FIX-BATCH-THREE-AC10: `installed_cli` skips `.bat` and `.cmd` files."""

    def test_FIX_BATCH_THREE_AC10_batch_files_skipped(self) -> None:
        # FIX-BATCH-THREE-AC10: any letter case; then `python -m specone`.
        for name in ("specone.bat", "specone.cmd", "SPECONE.BAT", "Specone.Cmd"):
            with self.subTest(name=name):
                argv = self.started([self.folder(name)], module=True)
                self.assertEqual(argv, [sys.executable, "-P", "-m", "specone", "status"])

    def test_FIX_BATCH_THREE_AC10_exe_same_or_later_folder_used(self) -> None:
        # FIX-BATCH-THREE-AC10: a specone.exe in the same or a later PATH folder.
        same = self.folder("specone.bat", "specone.exe")
        argv = self.started([same], module=True)
        self.assertIsNotNone(argv)
        assert argv is not None
        self.assertEqual(
            os.path.normcase(argv[0]), os.path.normcase(str(Path(same) / "specone.exe"))
        )
        first, later = self.folder("specone.cmd"), self.folder("specone.exe")
        argv = self.started([first, later], module=True)
        self.assertIsNotNone(argv)
        assert argv is not None
        self.assertEqual(
            os.path.normcase(argv[0]), os.path.normcase(str(Path(later) / "specone.exe"))
        )

    def test_FIX_BATCH_THREE_AC10_exe_used_when_batch_first_in_pathext(self) -> None:
        # FIX-BATCH-THREE-AC10: PATHEXT lists batch files first; the .exe in the
        # same folder is still used.
        same = self.folder("specone.bat", "specone.exe")
        argv = self.started([same], module=True, pathext=".BAT;.CMD;.COM;.EXE")
        self.assertIsNotNone(argv)
        assert argv is not None
        self.assertEqual(
            os.path.normcase(argv[0]), os.path.normcase(str(Path(same) / "specone.exe"))
        )

    def test_FIX_BATCH_THREE_AC10_missing_without_exe_or_module(self) -> None:
        # FIX-BATCH-THREE-AC10: with neither, nothing starts (the CLI is missing).
        self.assertIsNone(self.started([self.folder("specone.bat")], module=False))


def windows_which(cmd: str, mode: int = os.F_OK | os.X_OK, path: str | None = None) -> str | None:
    """Finds `cmd` in `path` the way Windows `shutil.which` does: PATHEXT order."""
    exts = [e for e in os.environ.get("PATHEXT", "").split(";") if e]
    given = os.path.splitext(cmd)[1].upper() in exts  # a name with its extension
    for folder in (path or "").split(os.pathsep):
        names = [cmd] if given else [n for e in exts for n in (cmd + e.lower(), cmd + e)]
        for candidate in names:
            full = os.path.join(folder, candidate)
            if os.path.isfile(full):
                return full
    return None


class LauncherAnyOsAC10Test(LauncherCase):
    """FIX-BATCH-THREE-AC10: the PATHEXT order, with a Windows-like `which` on any OS."""

    def test_FIX_BATCH_THREE_AC10_exe_used_when_which_finds_batch_first(self) -> None:
        # FIX-BATCH-THREE-AC10: `which` returns specone.bat (PATHEXT batch first);
        # the specone.exe in the same folder is still used.
        same = self.folder("specone.bat", "specone.exe")
        with mock.patch("shutil.which", side_effect=windows_which):
            argv = self.started([same], module=True, pathext=".BAT;.CMD;.COM;.EXE")
        self.assertIsNotNone(argv)
        assert argv is not None
        self.assertEqual(
            os.path.normcase(argv[0]), os.path.normcase(str(Path(same) / "specone.exe"))
        )


if __name__ == "__main__":
    unittest.main()
