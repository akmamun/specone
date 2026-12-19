"""Tests for TEST-CLEANUP: git background work off and a robust temp folder removal."""

from __future__ import annotations

import errno
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.git_support import git_env
from tests.support import rmtree_force


def _config(env: dict[str, str]) -> dict[str, str]:
    """Reads the `GIT_CONFIG_KEY_n`/`GIT_CONFIG_VALUE_n` pairs of an environment."""
    count = int(env["GIT_CONFIG_COUNT"])
    return {env[f"GIT_CONFIG_KEY_{n}"]: env[f"GIT_CONFIG_VALUE_{n}"] for n in range(count)}


class GitEnvAC01Test(unittest.TestCase):
    """TEST-CLEANUP-AC01: git runs with background work turned off."""

    def test_TEST_CLEANUP_AC01_git_env_turns_off_background_work(self) -> None:
        # TEST-CLEANUP-AC01: gc.auto=0, maintenance.auto=false, core.fsmonitor=false
        # through GIT_CONFIG_COUNT; the earlier keys stay.
        config = _config(git_env())
        self.assertEqual(config.get("gc.auto"), "0")
        self.assertEqual(config.get("maintenance.auto"), "false")
        self.assertEqual(config.get("core.fsmonitor"), "false")
        self.assertEqual(config.get("init.defaultBranch"), "main")
        self.assertEqual(config.get("protocol.file.allow"), "always")


class RmtreeForceAC01Test(unittest.TestCase):
    """TEST-CLEANUP-AC01: removal retries once on "directory not empty"."""

    def folder(self) -> Path:
        """Makes a temporary folder with one file, removed at the end if left."""
        path = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, path, True)
        (path / "a.txt").write_text("x", encoding="utf-8")
        return path

    def test_TEST_CLEANUP_AC01_retries_once_on_not_empty(self) -> None:
        # TEST-CLEANUP-AC01: a removal that fails once with ENOTEMPTY is retried.
        path = self.folder()
        real = shutil.rmtree
        calls: list[int] = []

        def flaky(target: Any, *args: Any, **kwargs: Any) -> None:
            calls.append(1)
            if len(calls) == 1:
                raise OSError(errno.ENOTEMPTY, "Directory not empty", str(target))
            real(target, *args, **kwargs)

        with mock.patch("tests.support.shutil.rmtree", side_effect=flaky):
            rmtree_force(path)
        self.assertEqual(len(calls), 2)
        self.assertFalse(path.exists())

    def test_TEST_CLEANUP_AC01_second_failure_names_folder_and_files(self) -> None:
        # TEST-CLEANUP-AC01: when the retry also fails, the error names the
        # folder and the files left in it.
        path = self.folder()

        def always(target: Any, *args: Any, **kwargs: Any) -> None:
            raise OSError(errno.ENOTEMPTY, "Directory not empty", str(target))

        with (
            mock.patch("tests.support.shutil.rmtree", side_effect=always),
            self.assertRaises(OSError) as caught,
        ):
            rmtree_force(path)
        message = str(caught.exception)
        self.assertIn(str(path), message)
        self.assertIn("a.txt", message)

    def test_TEST_CLEANUP_AC01_other_errors_are_not_retried(self) -> None:
        # TEST-CLEANUP-AC01: only ENOTEMPTY is retried; other errors pass up.
        path = self.folder()
        calls: list[int] = []

        def denied(target: Any, *args: Any, **kwargs: Any) -> None:
            calls.append(1)
            raise OSError(errno.EACCES, "Permission denied", str(target))

        with (
            mock.patch("tests.support.shutil.rmtree", side_effect=denied),
            self.assertRaises(OSError),
        ):
            rmtree_force(path)
        self.assertEqual(len(calls), 1)


class HelpersUsedAC01Test(unittest.TestCase):
    """TEST-CLEANUP-AC01: the named test files use the shared helpers."""

    TESTS = Path(__file__).resolve().parent

    def test_TEST_CLEANUP_AC01_direct_git_calls_pass_git_env(self) -> None:
        # TEST-CLEANUP-AC01: every direct git subprocess call in these files
        # passes env=git_env(...).
        for name in ("test_approve_no_id.py", "test_hardening.py", "test_windows.py"):
            text = (self.TESTS / name).read_text(encoding="utf-8")
            calls = [
                line
                for line in text.splitlines()
                if "subprocess.run(" in line and '"git"' in line
            ]
            with self.subTest(file=name):
                self.assertTrue(calls, "no direct git call found")
                for line in calls:
                    self.assertIn("git_env(", line)

    def test_TEST_CLEANUP_AC01_test_dist_git_repos_use_rmtree_force(self) -> None:
        # TEST-CLEANUP-AC01: test_dist.py makes no TemporaryDirectory; its temp
        # folders are removed through rmtree_force.
        text = (self.TESTS / "test_dist.py").read_text(encoding="utf-8")
        self.assertNotIn("TemporaryDirectory(", text)
        self.assertIn("addCleanup(rmtree_force", text)


if __name__ == "__main__":
    unittest.main()
