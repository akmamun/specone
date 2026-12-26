"""Tests for verify runs in a clean checkout of HEAD (spec: CLEAN-RUN).

With `clean_run = true` for an app, `specone testrun --phase verify` (and
`--phase green --skip-proven` when nothing is reused) runs the command in a
temporary `git worktree` of HEAD, links the work tree's git-ignored
`node_modules`, `.venv` and `venv` folders into it, records
`checkout: "clean"` and removes the checkout after the run. When the
checkout cannot be made, the run falls back to the work tree and says why.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import checkout
from specone.secrets import mask_local_paths
from tests.flow_support import json_out, read_state, spec_md, write_state
from tests.git_support import git, git_env
from tests.schema_check import check, load_schema
from tests.support import PY, rmtree_force, run_cli
from tests.test_done_lean import sha
from tests.test_verify_once import SharedProofCase
from tests.test_workflow import SPEC, path_to

DOCS = Path(__file__).resolve().parents[3] / "docs"
CLEAN_CONFIG = '[[apps]]\nname = "app"\npath = "app"\nclean_run = true\n'
PLAIN_CONFIG = '[[apps]]\nname = "app"\npath = "app"\n'
COMMITTED = "committed\n"
# Writes what the command saw to the report file and prints its folder.
PROBE = """import json, pathlib, sys
here = pathlib.Path.cwd()
data = {
    "cwd": str(here),
    "tracked": (here / "tracked.txt").read_text(),
    "new": (here / "new.txt").exists(),
    "dep": (here / "node_modules" / "dep.txt").exists(),
    "venv": (here.parent / ".venv" / "v.txt").exists(),
    "build": (here / "build").exists(),
    "conftest": (here / "conftest.py").exists(),
}
pathlib.Path(sys.argv[1]).write_text(json.dumps(data))
print("ran in", here)
sys.exit(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
"""
IGNORE = "node_modules/\n.venv/\nbuild/\nconftest.py\n"
SCHEMAS = ("testrun-1", "context-1", "handoff-1", "state-1", "state-list-1", "move-1")


class CleanRunCase(SharedProofCase):
    """A git project with app `app`, an uncommitted change and ignored folders."""

    def setUp(self) -> None:
        super().setUp()
        self.report = self.tmp() / "report.json"
        self.cmd = f'{PY} probe.py "{self.report}"'

    def repo(self, config: str = CLEAN_CONFIG, *, extra: dict[str, str] | None = None) -> Path:
        """Commits the project, then makes the work tree dirty and adds ignored folders."""
        files = {
            ".gitignore": IGNORE,
            "app/probe.py": PROBE,
            "app/tracked.txt": COMMITTED,
            **(extra or {}),
        }
        root = self.project(config=config, extra=files, spec=spec_md(SPEC, app="app"))
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "base")
        (root / "app" / "tracked.txt").write_text("changed\n", encoding="utf-8")
        (root / "app" / "new.txt").write_text("new\n", encoding="utf-8")
        for rel in ("app/node_modules/dep.txt", ".venv/v.txt", "app/build/out.txt"):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("x\n", encoding="utf-8")
        (root / "app" / "conftest.py").write_text("# ignored loader\n", encoding="utf-8")
        write_state(root, SPEC, state="verifying", history=path_to("verifying"), runs=[])
        return root

    def run_phase(
        self, root: Path, phase: str = "verify", *extra: str, cmd: str | None = None
    ) -> tuple[int, dict[str, Any]]:
        """Runs `testrun DEMO --phase <phase> --cmd <cmd> [extra] --json`."""
        argv = ["testrun", SPEC, "--phase", phase, "--cmd", cmd or self.cmd, *extra]
        return json_out([*argv, "--root", str(root)])

    def text(self, root: Path, phase: str = "verify", cmd: str | None = None) -> tuple[int, str]:
        """Runs the same command with text output."""
        argv = ["testrun", SPEC, "--phase", phase, "--cmd", cmd or self.cmd, "--root", str(root)]
        code, out, _err = run_cli(argv)
        return code, out

    def seen(self) -> dict[str, Any]:
        """Returns what the command saw."""
        seen: dict[str, Any] = json.loads(self.report.read_text(encoding="utf-8"))
        return seen

    def worktrees(self, root: Path) -> list[str]:
        """Lists the worktree paths git knows for the project."""
        out = git(root, "worktree", "list", "--porcelain")
        return [
            line[len("worktree ") :] for line in out.splitlines() if line.startswith("worktree ")
        ]

    def assert_clean(self, root: Path, seen: dict[str, Any]) -> None:
        """Asserts the command ran in a checkout of HEAD, not in the work tree."""
        self.assertNotEqual(Path(seen["cwd"]).resolve(), (root / "app").resolve(), seen)
        self.assertEqual(Path(seen["cwd"]).name, "app", seen)
        self.assertEqual(seen["tracked"], COMMITTED, seen)
        self.assertFalse(seen["new"], seen)

    def assert_work_tree(self, root: Path, seen: dict[str, Any]) -> None:
        """Asserts the command ran in the work tree."""
        self.assertEqual(Path(seen["cwd"]).resolve(), (root / "app").resolve(), seen)
        self.assertTrue(seen["new"], seen)


class CleanCheckoutAC01Test(CleanRunCase):
    """CLEAN-RUN-AC01: a verify run uses a clean checkout of HEAD."""

    def test_CLEAN_RUN_AC01_verify_runs_in_checkout_of_head(self) -> None:
        # CLEAN-RUN-AC01: the app folder inside a new checkout of HEAD in the
        # temp folder; neither the uncommitted change nor the untracked file.
        root = self.repo()
        code, payload = self.run_phase(root)
        self.assertEqual(code, 0, payload)
        seen = self.seen()
        self.assert_clean(root, seen)
        temp = Path(tempfile.gettempdir()).resolve()
        self.assertTrue(Path(seen["cwd"]).resolve().is_relative_to(temp), seen)

    def test_CLEAN_RUN_AC01_green_skip_proven_runs_in_checkout(self) -> None:
        # CLEAN-RUN-AC01: green with --skip-proven, nothing reused, is a clean run too.
        root = self.repo()
        write_state(root, SPEC, state="implementing", history=path_to("implementing"), runs=[])
        code, payload = self.run_phase(root, "green", "--skip-proven")
        self.assertEqual(code, 0, payload)
        self.assert_clean(root, self.seen())
        self.assertEqual(payload["run"].get("checkout"), "clean", payload)

    @unittest.skipIf(sys.platform == "win32", "links need a privilege on Windows")
    def test_CLEAN_RUN_AC01_dependency_folders_are_linked(self) -> None:
        # CLEAN-RUN-AC01: ignored node_modules and .venv are linked; other
        # ignored folders and files are not in the checkout.
        root = self.repo()
        code, payload = self.run_phase(root)
        self.assertEqual(code, 0, payload)
        seen = self.seen()
        self.assertTrue(seen["dep"], seen)
        self.assertTrue(seen["venv"], seen)
        self.assertFalse(seen["build"], seen)
        self.assertFalse(seen["conftest"], seen)
        # The work tree's folders survive the removal of the checkout.
        self.assertTrue((root / "app" / "node_modules" / "dep.txt").is_file())
        self.assertTrue((root / ".venv" / "v.txt").is_file())

    def test_CLEAN_RUN_AC01_record_matches_work_tree_run(self) -> None:
        # CLEAN-RUN-AC01: checkout clean, dirty false (no dependency folder
        # linked), commit HEAD; command, hash and cwd as a work-tree run records them.
        root = self.repo()
        shutil.rmtree(root / "app" / "node_modules")
        shutil.rmtree(root / ".venv")
        head = self.head(root)
        code, payload = self.run_phase(root)
        self.assertEqual(code, 0, payload)
        run = payload["run"]
        self.assertEqual(run.get("checkout"), "clean", run)
        self.assertIs(run["dirty"], False)
        self.assertEqual(run["commit"], head)
        self.assertEqual(run["cwd"], "app")
        self.assertEqual(run["command_sha256"], sha(self.cmd))
        # A work-tree run records the command with local paths masked
        # (CLI-HARDENING-AC08): the interpreter may sit under the home folder.
        self.assertEqual(run["command"], mask_local_paths(self.cmd, root))
        self.assertEqual(check(payload, load_schema("testrun-1")), [], payload)
        self.assertEqual(read_state(root, SPEC)["runs"][-1], run)

    @unittest.skipIf(sys.platform == "win32", "links need a privilege on Windows")
    def test_CLEAN_RUN_AC01_linked_folder_keeps_work_tree_dirty(self) -> None:
        # CLEAN-RUN-AC01 (v0.32 final audit): a linked `.venv` or `node_modules`
        # can load uncommitted work-tree code (an editable install), so the run
        # records the work tree's `dirty` and is never clean proof at HEAD.
        root = self.repo()
        code, payload = self.run_phase(root)
        self.assertEqual(code, 0, payload)
        run = payload["run"]
        self.assertEqual(run.get("checkout"), "clean", run)
        self.assertIs(run["dirty"], True)
        self.assertEqual(read_state(root, SPEC)["runs"][-1]["dirty"], True)

    def test_CLEAN_RUN_AC01_checkout_path_masked_and_no_loaders(self) -> None:
        # CLEAN-RUN-AC01: the checkout path is `<project>` in output_tail; no
        # ignored_loaders and no loader warning.
        root = self.repo()
        code, out = self.text(root)
        self.assertEqual(code, 0, out)
        cwd = self.seen()["cwd"]
        run = read_state(root, SPEC)["runs"][-1]
        self.assertIn("ran in <project>", run["output_tail"])
        self.assertNotIn(cwd, run["output_tail"])
        self.assertNotIn(str(Path(cwd).parent), run["output_tail"])
        self.assertNotIn("ignored_loaders", run)
        self.assertNotIn("git-ignored", out)

    def test_CLEAN_RUN_AC01_checkout_top_masked_when_project_is_below_git_top(self) -> None:
        # CLEAN-RUN-AC01: with the project root below the git top level, the
        # checkout's own top folder shows in output_tail as the work tree's top
        # folder would (masked as any local path), never as the checkout path.
        files = {"app/top.py": "import pathlib\nprint('top is', pathlib.Path.cwd().parents[1])\n"}
        src = self.project(config=CLEAN_CONFIG, extra=files, spec=spec_md(SPEC, app="app"))
        top = self.tmp()
        root = top / "proj"
        shutil.copytree(src, root)
        (top / "README.md").write_text("top\n", encoding="utf-8")
        git(top, "init", "-q", "-b", "main")
        git(top, "add", "-A")
        git(top, "commit", "-q", "-m", "base")
        write_state(root, SPEC, state="verifying", history=path_to("verifying"), runs=[])
        code, payload = self.run_phase(root, cmd=f"{PY} top.py")
        self.assertEqual(code, 0, payload)
        run = payload["run"]
        self.assertEqual(run.get("checkout"), "clean", run)
        tail = run["output_tail"].replace("\r\n", "\n")  # Windows writes `\r\n`
        self.assertIn(f"top is {mask_local_paths(str(top), root)}\n", tail)
        self.assertNotIn("specone-run-", run["output_tail"])

    def test_CLEAN_RUN_AC01_text_notes_head_and_uncommitted_count(self) -> None:
        # CLEAN-RUN-AC01: the notes name the short HEAD and the uncommitted files.
        root = self.repo()
        code, out = self.text(root)
        self.assertEqual(code, 0, out)
        self.assertIn(f"ran in a clean checkout of HEAD {self.head(root)[:7]}", out)
        self.assertRegex(out, r"\b2 uncommitted files were not part of the run")

    def test_CLEAN_RUN_AC01_checkout_removed_after_pass_and_timeout(self) -> None:
        # CLEAN-RUN-AC01: removed after the run, also after a timeout.
        root = self.repo()
        self.run_phase(root)
        self.assertEqual(len(self.worktrees(root)), 1, self.worktrees(root))
        slow = f'{PY} -c "import time; time.sleep(30)"'
        code, payload = self.run_phase(root, "verify", "--timeout", "1", cmd=slow)
        self.assertEqual(code, 1, payload)
        self.assertIs(payload["run"]["timed_out"], True)
        self.assertEqual(len(self.worktrees(root)), 1, self.worktrees(root))

    def test_CLEAN_RUN_AC01_checkout_removed_when_command_cannot_start(self) -> None:
        # CLEAN-RUN-AC01: removed after a failure to start.
        from specone import workflow
        from specone.command import SpeconeError

        root = self.repo()
        fail = SpeconeError("cannot run the test command: boom")
        with mock.patch.object(workflow, "_execute", side_effect=fail):
            code, payload = self.run_phase(root)
        self.assertEqual(code, 1, payload)
        self.assertEqual(len(self.worktrees(root)), 1, self.worktrees(root))


class FallbackAC02Test(CleanRunCase):
    """CLEAN-RUN-AC02: the work tree is the fallback."""

    def assert_fallback(self, root: Path, reason: str) -> None:
        code, out = self.text(root)
        self.assertEqual(code, 0, out)
        self.assert_work_tree(root, self.seen())
        self.assertIn("clean checkout not used: ", out)
        self.assertIn(reason, out)
        run = read_state(root, SPEC)["runs"][-1]
        self.assertNotIn("checkout", run)
        self.assertIs(run["dirty"], True)
        if (root / ".git").exists():
            self.assertEqual(len(self.worktrees(root)), 1, self.worktrees(root))

    def test_CLEAN_RUN_AC02_submodules_and_missing_app_fall_back(self) -> None:
        # CLEAN-RUN-AC02: `.gitmodules` at HEAD, or an app folder not in HEAD.
        with self.subTest("gitmodules"):
            root = self.repo(extra={".gitmodules": ""})
            self.assert_fallback(root, "submodules")
        with self.subTest("app not in HEAD"):
            root = self.repo()
            git(root, "rm", "-q", "-r", "--cached", "app")
            git(root, "commit", "-q", "-m", "drop app")
            self.assert_fallback(root, "app")

    def test_CLEAN_RUN_AC02_no_git_and_failed_link_fall_back(self) -> None:
        # CLEAN-RUN-AC02: outside git, and a link that cannot be made; the
        # half-made checkout is removed.
        with self.subTest("no git"):
            root = self.repo()
            rmtree_force(root / ".git")  # git objects are read-only on Windows
            code, out = self.text(root)
            self.assertEqual(code, 0, out)
            self.assert_work_tree(root, self.seen())
            self.assertIn("clean checkout not used: ", out)
            self.assertNotIn("checkout", read_state(root, SPEC)["runs"][-1])
        with self.subTest("link fails"):
            root = self.repo()
            with mock.patch("os.symlink", side_effect=OSError(1, "not permitted")):
                self.assert_fallback(root, "link")

    def test_CLEAN_RUN_AC02_exit_code_follows_phase(self) -> None:
        # CLEAN-RUN-AC02: a failing verify run exits 1, clean or fallback.
        for extra in ({}, {".gitmodules": ""}):
            with self.subTest(extra=extra):
                root = self.repo(extra=extra)
                code, payload = self.run_phase(root, cmd=f"{self.cmd} 3")
                self.assertEqual(code, 1, payload)
                self.assertIs(payload["run"]["matched"], False)

    @staticmethod
    def release_kept(kept: list[contextlib.ExitStack]) -> None:
        """Releases the checkout locks this test's run kept (WINDOWS-TESTS-AC01)."""
        for stack in kept:
            stack.close()
            if stack in checkout._KEPT_LOCKS:
                checkout._KEPT_LOCKS.remove(stack)

    def test_CLEAN_RUN_AC02_removal_failure_keeps_result(self) -> None:
        # CLEAN-RUN-AC02: a locked checkout cannot be removed; the run still
        # passes and the text says so.
        root = self.repo(PLAIN_CONFIG.replace('path = "app"', 'path = "."') + "clean_run = true\n")
        lock = f"{PY} -c \"import subprocess; subprocess.run(['git', 'worktree', 'lock', '.'])\""
        kept_before = len(checkout._KEPT_LOCKS)
        code, out = self.text(root, cmd=lock)
        # WINDOWS-TESTS-AC01: the in-process run keeps the failed checkout's lock
        # open (CLEAN-RUN-AC04); it is released in cleanup, before the temporary
        # folder is removed, since Windows cannot delete an open file. The
        # lock-held check shares the first assertion, so the count is unchanged.
        kept = checkout._KEPT_LOCKS[kept_before:]
        self.addCleanup(self.release_kept, kept)
        self.assertEqual((len(kept), code), (1, 0), out)
        self.assertIn("could not remove the clean checkout ", out)
        left = [p for p in self.worktrees(root) if Path(p).resolve() != root.resolve()]
        self.assertEqual(len(left), 1, left)
        git(root, "worktree", "unlock", left[0])
        git(root, "worktree", "remove", "--force", left[0])
        self.assertEqual(read_state(root, SPEC)["runs"][-1].get("checkout"), "clean")


class SettingAC03Test(CleanRunCase):
    """CLEAN-RUN-AC03: the setting is checked and off by default."""

    def test_CLEAN_RUN_AC03_off_by_default_and_when_false(self) -> None:
        # CLEAN-RUN-AC03: no clean_run, or false: the work tree, no checkout.
        for config in (PLAIN_CONFIG, PLAIN_CONFIG + "clean_run = false\n"):
            with self.subTest(config=config):
                root = self.repo(config)
                code, payload = self.run_phase(root)
                self.assertEqual(code, 0, payload)
                self.assert_work_tree(root, self.seen())
                self.assertNotIn("checkout", payload["run"])

    def test_CLEAN_RUN_AC03_red_and_plain_green_use_work_tree(self) -> None:
        # CLEAN-RUN-AC03: red and green without --skip-proven ignore clean_run.
        root = self.repo()
        write_state(root, SPEC, state="implementing", history=path_to("implementing"), runs=[])
        for phase, cmd in (("red", f"{self.cmd} 1"), ("green", self.cmd)):
            with self.subTest(phase=phase):
                _code, payload = self.run_phase(root, phase, cmd=cmd)
                self.assertIs(payload["run"]["matched"], True, payload)
                self.assert_work_tree(root, self.seen())
                self.assertNotIn("checkout", payload["run"])

    def test_CLEAN_RUN_AC03_bad_value_is_config_error(self) -> None:
        # CLEAN-RUN-AC03: a clean_run that is not a boolean names clean_run.
        root = self.repo(PLAIN_CONFIG + 'clean_run = "yes"\n')
        code, payload = self.run_phase(root)
        self.assertEqual(code, 1, payload)
        self.assertIn("clean_run", json.dumps(payload))
        self.assertFalse(self.report.exists())

    def test_CLEAN_RUN_AC03_checkout_in_run_schemas_and_docs(self) -> None:
        # CLEAN-RUN-AC03: every run-record schema has an optional `checkout`
        # string; docs/cli-json.md lists it.
        for name in SCHEMAS:
            with self.subTest(schema=name):
                runs = list(run_records(load_schema(name)))
                self.assertTrue(runs, name)
                for record in runs:
                    self.assertEqual(record["properties"]["checkout"].get("type"), "string")
                    self.assertNotIn("checkout", record.get("required", []))
        text = (DOCS / "cli-json.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"`checkout`")
        self.assertRegex(text, r"`clean_run`")


@unittest.skipIf(sys.platform == "win32", "links need a privilege on Windows")
class LinkedDependencyFolderTest(unittest.TestCase):
    """CLEAN-RUN-AC01: a dependency folder that is a link to a folder is linked too."""

    def test_CLEAN_RUN_AC01_link_to_a_folder_is_linked(self) -> None:
        # CLEAN-RUN-AC01: a `.venv` that links to a folder elsewhere (as in a
        # git worktree) is listed; a `node_modules` link to a file is not.
        from specone import checkout

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        root = tmp / "repo"
        root.mkdir()
        git(root, "init", "-q")
        (root / ".gitignore").write_text(".venv\nnode_modules\nvenv/\n", encoding="utf-8")
        real = tmp / "real-venv"
        real.mkdir()
        (root / ".venv").symlink_to(real, target_is_directory=True)
        (tmp / "afile").write_text("x", encoding="utf-8")
        (root / "node_modules").symlink_to(tmp / "afile")
        (root / "venv").mkdir()
        (root / "venv" / "v.txt").write_text("v", encoding="utf-8")
        self.assertEqual(checkout.linked_folders(root), [".venv", "venv"])


DAY = 24 * 60 * 60


@unittest.skipIf(sys.platform == "win32", "the held-lock helper uses fcntl")
class KilledRunCleanupAC04Test(unittest.TestCase):
    """CLEAN-RUN-AC04: the next clean run removes a killed run's checkout."""

    def setUp(self) -> None:
        self.enterContext(mock.patch.dict(os.environ, git_env(), clear=True))
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        self.temp = tmp / "temp"
        self.temp.mkdir()
        # The system temp folder for this test: clean checkouts go here.
        self.enterContext(mock.patch.object(tempfile, "tempdir", str(self.temp)))
        self.elsewhere = tmp / "elsewhere"
        self.elsewhere.mkdir()
        self.root = tmp / "repo"
        (self.root / "app").mkdir(parents=True)
        (self.root / "app" / "x.txt").write_text("x\n", encoding="utf-8")
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        self.addCleanup(self.prune)

    def prune(self) -> None:
        """Removes every extra worktree the test left registered."""
        for path in self.worktrees():
            if path.resolve() != self.root.resolve():
                subprocess_git(self.root, "worktree", "unlock", str(path))
                subprocess_git(self.root, "worktree", "remove", "--force", "--force", str(path))
        subprocess_git(self.root, "worktree", "prune")

    def worktrees(self) -> list[Path]:
        """Lists the worktree paths git knows for the repository."""
        out = git(self.root, "worktree", "list", "--porcelain")
        return [
            Path(line[len("worktree ") :])
            for line in out.splitlines()
            if line.startswith("worktree ")
        ]

    def listed(self, path: Path) -> bool:
        """Says whether `git worktree list` shows `path`."""
        return path.resolve() in {p.resolve() for p in self.worktrees()} or str(path) in {
            str(p) for p in self.worktrees()
        }

    def lock_dir(self) -> Path:
        """The folder of the lock files in the git common folder (Glossary)."""
        common = Path(git(self.root, "rev-parse", "--git-common-dir"))
        if not common.is_absolute():
            common = self.root / common
        return common / "specone" / "clean-runs"

    def lock_file(self, name: str) -> Path:
        """The lock file of the checkout folder `name`."""
        return self.lock_dir() / f"{name}.lock"

    def leftover(self, name: str, *, parent: Path | None = None, lock: bool = True) -> Path:
        """Registers a checkout as a killed run leaves it; with a free lock file."""
        path = (parent or self.temp) / name
        git(self.root, "worktree", "add", "--detach", "--quiet", str(path), "HEAD")
        if lock:
            self.lock_file(name).parent.mkdir(parents=True, exist_ok=True)
            self.lock_file(name).write_text("", encoding="utf-8")
        return path

    def age(self, path: Path, seconds: float) -> None:
        """Sets the folder's last change `seconds` in the past."""
        when = time.time() - seconds
        os.utime(path, (when, when))

    def hold(self, lock: Path) -> None:
        """Holds the OS lock on `lock` as a live run would, until the test ends."""
        import fcntl

        handle = open(lock, "a+b")  # noqa: SIM115 - held until cleanup
        self.addCleanup(handle.close)
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def can_lock(self, lock: Path) -> bool:
        """Says whether a new open of `lock` can take its OS lock now."""
        import fcntl

        with open(lock, "a+b") as handle:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            return True

    def clean_run(self) -> Any:
        """Runs one clean checkout of the app; returns the checkout seen inside."""
        try:
            from specone import checkout
        except ImportError:
            self.fail("specone.checkout missing")
        with checkout.clean_checkout(self.root, "app") as seen:
            self.inside = list(self.worktrees())
            self.own_locks = (
                sorted(self.lock_dir().glob("*.lock")) if self.lock_dir().is_dir() else []
            )
            self.own_held = [lock for lock in self.own_locks if not self.can_lock(lock)]
        return seen

    def test_CLEAN_RUN_AC04_gone_run_checkout_removed(self) -> None:
        # CLEAN-RUN-AC04: a checkout whose lock is free is removed before the
        # run's own checkout, and its lock file deleted; also when its folder
        # was already deleted.
        for missing in (False, True):
            with self.subTest(folder_missing=missing):
                name = f"specone-run-gone{int(missing)}"
                path = self.leftover(name)
                if missing:
                    shutil.rmtree(path)
                seen = self.clean_run()
                self.assertIsNotNone(seen.root, seen.reason)
                self.assertNotIn(path.resolve(), {p.resolve() for p in self.inside}, self.inside)
                self.assertFalse(self.listed(path), self.worktrees())
                self.assertFalse(self.lock_file(name).exists())

    def test_CLEAN_RUN_AC04_held_lock_is_kept(self) -> None:
        # CLEAN-RUN-AC04: a checkout whose lock is held (a live run) is never
        # touched, even when old. A lock held through another open file blocks
        # a second open in this process, as a lock of another process does.
        path = self.leftover("specone-run-live")
        self.age(path, 2 * DAY)
        lock = self.lock_file("specone-run-live")
        self.hold(lock)
        self.assertFalse(self.can_lock(lock), "flock must block a second open file")
        seen = self.clean_run()
        self.assertIsNotNone(seen.root, seen.reason)
        self.assertTrue(path.is_dir())
        self.assertTrue(self.listed(path), self.worktrees())
        self.assertTrue(lock.exists())

    def test_CLEAN_RUN_AC04_no_lock_file_goes_by_age(self) -> None:
        # CLEAN-RUN-AC04: an older specone's checkout with no lock file: kept
        # when younger than 24 hours, removed when older or when its folder
        # is missing.
        young = self.leftover("specone-run-young", lock=False)
        self.age(young, DAY - 3600)
        old = self.leftover("specone-run-old", lock=False)
        self.age(old, DAY + 3600)
        missing = self.leftover("specone-run-missing", lock=False)
        shutil.rmtree(missing)
        seen = self.clean_run()
        self.assertIsNotNone(seen.root, seen.reason)
        self.assertTrue(self.listed(young), self.worktrees())
        self.assertTrue(young.is_dir())
        self.assertFalse(self.listed(old), self.worktrees())
        self.assertFalse(self.listed(missing), self.worktrees())

    def test_CLEAN_RUN_AC04_free_lock_file_without_worktree_deleted(self) -> None:
        # CLEAN-RUN-AC04: a lock file whose lock is free and whose checkout is
        # not in `git worktree list` is deleted too.
        orphan = self.lock_file("specone-run-orphan")
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_text("", encoding="utf-8")
        self.clean_run()
        self.assertFalse(orphan.exists())

    def test_CLEAN_RUN_AC04_other_worktrees_untouched(self) -> None:
        # CLEAN-RUN-AC04: a worktree with another name, or a specone-run-
        # folder outside the system temp folder, is never touched.
        other = self.leftover("other-run-x", lock=False)
        away = self.leftover("specone-run-away", parent=self.elsewhere, lock=False)
        for path in (other, away):
            self.age(path, 3 * DAY)
        self.clean_run()
        self.assertTrue(self.listed(other), self.worktrees())
        self.assertTrue(self.listed(away), self.worktrees())
        self.assertTrue(other.is_dir() and away.is_dir())

    def test_CLEAN_RUN_AC04_failed_removal_skipped(self) -> None:
        # CLEAN-RUN-AC04: a stale checkout that cannot be removed is skipped;
        # the run still makes its own checkout.
        path = self.leftover("specone-run-stuck", lock=False)
        self.age(path, 2 * DAY)
        git(self.root, "worktree", "lock", str(path))
        gone = self.leftover("specone-run-gone", lock=False)
        self.age(gone, 2 * DAY)
        seen = self.clean_run()
        self.assertIsNotNone(seen.root, seen.reason)
        self.assertTrue(self.listed(path), self.worktrees())
        self.assertFalse(self.listed(gone), self.worktrees())

    def test_CLEAN_RUN_AC04_cleanup_runs_before_gitmodules_check(self) -> None:
        # CLEAN-RUN-AC04: the cleanup runs before the `.gitmodules` check, so a
        # run that falls back still removes a killed run's checkout.
        path = self.leftover("specone-run-before")
        (self.root / ".gitmodules").write_text("", encoding="utf-8")
        git(self.root, "add", ".gitmodules")
        git(self.root, "commit", "-q", "-m", "modules")
        seen = self.clean_run()
        self.assertIsNone(seen.root)
        self.assertFalse(self.listed(path), self.worktrees())

    def test_CLEAN_RUN_AC04_run_holds_own_lock_then_deletes_it(self) -> None:
        # CLEAN-RUN-AC04: the run holds an OS lock on its own lock file while
        # its checkout exists, then deletes the file and releases the lock.
        seen = self.clean_run()
        self.assertIsNotNone(seen.root, seen.reason)
        assert seen.path is not None
        own = self.lock_file(seen.path.name)
        self.assertIn(own, self.own_locks)
        self.assertIn(own, self.own_held)
        self.assertFalse(own.exists())
        self.assertFalse(self.listed(seen.path), self.worktrees())

    def test_CLEAN_RUN_AC04_own_lock_kept_while_checkout_remains(self) -> None:
        # CLEAN-RUN-AC04: the run keeps its lock until its checkout is removed;
        # when the removal fails it neither releases the lock nor deletes the file.
        from specone import checkout

        with checkout.clean_checkout(self.root, "app") as seen:
            self.assertIsNotNone(seen.root, seen.reason)
            assert seen.path is not None
            git(self.root, "worktree", "lock", str(seen.path))
        self.assertEqual(seen.cleanup_error, "git worktree remove failed")
        own = self.lock_file(seen.path.name)
        self.assertTrue(own.exists())
        self.assertFalse(self.can_lock(own))
        self.assertTrue(self.listed(seen.path), self.worktrees())

    def test_CLEAN_RUN_AC04_own_lock_failure_falls_back(self) -> None:
        # CLEAN-RUN-AC04: when the run cannot create its lock file, it makes no
        # checkout and falls back with "cannot lock the clean checkout: ...".
        self.lock_dir().parent.mkdir(parents=True, exist_ok=True)
        self.lock_dir().write_text("not a folder", encoding="utf-8")
        seen = self.clean_run()
        self.assertIsNone(seen.root)
        self.assertTrue(seen.reason.startswith("cannot lock the clean checkout:"), seen.reason)
        self.assertEqual(len(self.inside), 1, self.inside)
        self.assertEqual(list(self.temp.iterdir()), [])

    def sweep_once(self, act: Any) -> None:
        """Makes the run's first lock attempt meet a sweep: `act(real, path)`."""
        from specone import checkout

        real = checkout._take_lock
        calls: list[Path] = []

        def take(path: Path) -> Any:
            calls.append(path)
            return act(real, path) if len(calls) == 1 else real(path)

        self.enterContext(mock.patch.object(checkout, "_take_lock", take))

    def test_CLEAN_RUN_AC04_own_lock_held_by_a_sweep_falls_back(self) -> None:
        # CLEAN-RUN-AC04: when another run's sweep holds the new lock file, the
        # run cannot lock it, makes no checkout and falls back without a retry.
        def busy(_real: Any, _path: Path) -> Any:
            raise OSError("the lock file is busy")

        self.sweep_once(busy)
        seen = self.clean_run()
        self.assertIsNone(seen.root)
        self.assertEqual(seen.reason, "cannot lock the clean checkout: the lock file is busy")
        self.assertEqual(list(self.temp.iterdir()), [])

    def test_CLEAN_RUN_AC04_own_lock_file_deleted_by_a_sweep_falls_back(self) -> None:
        # CLEAN-RUN-AC04: a lock on a file a sweep deleted protects nothing; the
        # run makes no checkout and falls back.
        def deleted(real: Any, path: Path) -> Any:
            lock = real(path)
            path.unlink()
            return lock

        self.sweep_once(deleted)
        seen = self.clean_run()
        self.assertIsNone(seen.root)
        self.assertEqual(seen.reason, "cannot lock the clean checkout: the lock file was deleted")
        self.assertEqual(list(self.temp.iterdir()), [])

    def test_CLEAN_RUN_AC04_sweep_deletes_free_lock_while_holding_it(self) -> None:
        # CLEAN-RUN-AC04: a sweep deletes a free lock file before it releases
        # the lock, so a new run never takes a lock on a file about to be deleted.
        from specone import checkout

        path = self.lock_dir() / "specone-run-free.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        held = checkout._take_lock(path)
        seen: list[bool] = []
        held.callback(lambda: seen.append(path.exists()))
        checkout._drop_lock(held, path)
        self.assertEqual(seen, [False])
        self.assertFalse(path.exists())


class LockOrderWindowsAC04Test(unittest.TestCase):
    """CLEAN-RUN-AC04: on Windows the lock is released before the file is deleted."""

    def test_CLEAN_RUN_AC04_windows_releases_lock_then_deletes_file(self) -> None:
        # CLEAN-RUN-AC04: Windows cannot delete an open file, so the run
        # releases the lock first and then deletes the file.
        from specone import checkout

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        path = tmp / "specone-run-win.lock"
        path.write_text("", encoding="utf-8")
        held = contextlib.ExitStack()
        seen: list[bool] = []
        held.callback(lambda: seen.append(path.exists()))
        with mock.patch.object(sys, "platform", "win32"):
            checkout._drop_lock(held, path)
        self.assertEqual(seen, [True])
        self.assertFalse(path.exists())


class KilledRunQuietAC04Test(CleanRunCase):
    """CLEAN-RUN-AC04: the cleanup adds nothing to the text or the run record."""

    def test_CLEAN_RUN_AC04_cleanup_is_silent(self) -> None:
        # CLEAN-RUN-AC04: removing killed runs' checkouts adds nothing to the
        # text or the run record.
        root = self.repo()
        temp = self.tmp() / "temp"
        temp.mkdir()
        self.enterContext(mock.patch.object(tempfile, "tempdir", str(temp)))
        base_code, base_out = self.text(root)  # the same run with nothing to clean
        _code, base = self.run_phase(root)
        self.assertEqual(base_code, 0, base_out)
        stale = []
        for name in ("specone-run-quiet1", "specone-run-quiet2"):
            path = temp / name
            git(root, "worktree", "add", "--detach", "--quiet", str(path), "HEAD")
            when = time.time() - 2 * DAY
            os.utime(path, (when, when))
            stale.append(path)
        code, out = self.text(root)
        self.assertEqual(code, 0, out)
        code, payload = self.run_phase(root)
        self.assertEqual(code, 0, payload)
        listed = {Path(p).resolve() for p in self.worktrees(root)}
        for path in stale:
            self.assertNotIn(path.resolve(), listed)
        text = out + json.dumps(payload) + json.dumps(read_state(root, SPEC))
        self.assertNotIn("quiet", text)
        self.assertEqual(payload["run"].get("checkout"), "clean")
        self.assertEqual(len(out.splitlines()), len(base_out.splitlines()), (base_out, out))
        self.assertEqual(sorted(payload), sorted(base))
        self.assertEqual(sorted(payload["run"]), sorted(base["run"]))


def subprocess_git(cwd: Path, *args: str) -> None:
    """Runs a git command and ignores its result (test cleanup)."""
    import subprocess

    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=False)


def run_records(node: Any) -> Any:
    """Yields every schema object that describes a test run record."""
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict) and {"command_sha256", "move_index", "phase"} <= set(props):
            yield node
        for value in node.values():
            yield from run_records(value)
    elif isinstance(node, list):
        for value in node:
            yield from run_records(value)


if __name__ == "__main__":
    unittest.main()
