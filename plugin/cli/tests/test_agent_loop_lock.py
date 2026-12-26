"""Tests for the run lock of `specone testrun` (spec: AGENT-LOOP, AC02).

Two `specone testrun <ID> --phase verify --skip-proven` calls of the same
command, folder and commit in one worktree never run the command twice at
once: the second waits on an OS lock under `<git dir>/specone/runs/`, then
checks again and reuses the first one's passing run (`proven_by`). A red
run, a run on a dirty tree and a verify run without `--skip-proven` take
no lock.
"""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from tests.flow_support import json_out, read_state, write_state
from tests.git_support import CLI_DIR, git, git_env
from tests.support import PY, shell_quote
from tests.test_verify_once import OTHER, SharedProofCase
from tests.test_workflow import SPEC, path_to

WAITING = "waiting for the same run in another process"
SRC = CLI_DIR / "src"


class RunLockCase(SharedProofCase):
    """Helpers: specone started as real processes on a shared command."""

    def setUp(self) -> None:
        """Adds a lines file and a go file outside the project."""
        super().setUp()
        self.lines = self.tmp() / "lines.txt"
        self.go = self.tmp() / "go"

    def command(self, *, wait_for_go: bool = False, sleep: float = 1.0) -> str:
        """A command that appends one line to `self.lines`, then waits.

        Args:
            wait_for_go: Wait (up to 60 s) until `self.go` exists.
            sleep: Seconds to sleep otherwise.

        Returns:
            The shell command text.
        """
        wait = (
            f"t=time.time()\nwhile not os.path.exists(r'{self.go}') and time.time()-t<60:"
            " time.sleep(0.05)"
            if wait_for_go
            else f"time.sleep({sleep})"
        )
        code = (
            f"import os, time\nf=open(r'{self.lines}','a'); f.write('ran\\n'); f.close()\n{wait}\n"
        )
        # WINDOWS-TESTS-AC01: cmd.exe cannot carry a multi-line `python -c`, so the
        # program runs from a file.
        program = self.tmp() / "command.py"
        program.write_text(code, encoding="utf-8")
        return f"{PY} {shell_quote(str(program))}"

    def start(self, root: Path, spec_id: str, command: str) -> subprocess.Popen[str]:
        """Starts `specone testrun <spec> --phase verify --skip-proven --json` as a process."""
        env = git_env({"PYTHONPATH": str(SRC), "SPECONE_NO_UPDATE_CHECK": "1"})
        argv = [sys.executable, "-m", "specone", "testrun", spec_id, "--phase", "verify"]
        argv += ["--cmd", command, "--skip-proven", "--root", str(root), "--json"]
        return subprocess.Popen(
            argv,
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def line_count(self) -> int:
        """Returns how many lines the command appended."""
        if not self.lines.exists():
            return 0
        return len(self.lines.read_text(encoding="utf-8").splitlines())

    def passing_verify(self, root: Path, spec_id: str, head: str) -> list[dict[str, Any]]:
        """Returns the spec's passing verify runs at a commit."""
        return [
            r
            for r in read_state(root, spec_id).get("runs", [])
            if r.get("phase") == "verify" and r.get("matched") is True and r.get("commit") == head
        ]

    def two_verifying(self) -> Path:
        """A committed project with DEMO and OTHER both in verifying and no runs."""
        root = self.committed()
        self.other(root, [])
        self.verifying(root)
        return root

    def runs_dir(self, root: Path) -> Path:
        """Returns `<git dir>/specone/runs`."""
        git_dir = Path(git(root, "rev-parse", "--git-dir"))
        return (git_dir if git_dir.is_absolute() else root / git_dir) / "specone" / "runs"


class ConcurrentRunTest(RunLockCase):
    """AGENT-LOOP-AC02: two calls started at once run the command once."""

    def test_AGENT_LOOP_AC02_two_concurrent_calls_run_once(self) -> None:
        # AGENT-LOOP-AC02: two specs, same command, started at once on a clean
        # tree: the command runs once and both specs get a passing verify run.
        root = self.two_verifying()
        head = self.head(root)
        command = self.command(sleep=1.0)
        procs = [self.start(root, OTHER, command), self.start(root, SPEC, command)]
        outs = [p.communicate(timeout=120) for p in procs]
        codes = [p.returncode for p in procs]
        self.assertEqual(codes, [0, 0], outs)
        self.assertEqual(self.line_count(), 1, f"the command ran more than once: {outs}")
        for spec_id in (OTHER, SPEC):
            self.assertTrue(self.passing_verify(root, spec_id, head), f"{spec_id}: {outs}")
        latest = [self.passing_verify(root, s, head)[-1] for s in (OTHER, SPEC)]
        reused = [run for run in latest if run.get("proven_by")]
        self.assertEqual(len(reused), 1, outs)

    def test_AGENT_LOOP_AC02_lock_file_in_worktree_git_dir(self) -> None:
        # AGENT-LOOP-AC02: the lock lives under `<git dir>/specone/runs/` as a
        # `<sha256>.lock` file.
        root = self.two_verifying()
        proc = self.start(root, SPEC, self.command(sleep=0))
        out = proc.communicate(timeout=120)
        self.assertEqual(proc.returncode, 0, out)
        runs = self.runs_dir(root)
        locks = sorted(p.name for p in runs.glob("*.lock")) if runs.is_dir() else []
        self.assertEqual(len(locks), 1, f"no lock file in {runs}: {out}")
        stem = locks[0].removesuffix(".lock")
        self.assertRegex(stem, r"^[0-9a-f]{64}$")


class LateReuseTest(RunLockCase):
    """AGENT-LOOP-AC02: a caller that waited reuses the run it waited for."""

    def test_AGENT_LOOP_AC02_waiting_caller_reuses_after_release(self) -> None:
        # AGENT-LOOP-AC02: B makes its first reuse check while A runs (before
        # A's record exists), waits on the lock, and after A released it B
        # reuses A's run: proven_by A, one line in the file.
        root = self.two_verifying()
        head = self.head(root)
        command = self.command(wait_for_go=True)
        first = self.start(root, OTHER, command)
        try:
            deadline = time.monotonic() + 60
            while self.line_count() < 1 and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertEqual(self.line_count(), 1, "A did not start its command")
            second = self.start(root, SPEC, command)
            seen = threading.Event()
            err_lines: list[str] = []

            def read_err() -> None:
                assert second.stderr is not None
                for line in second.stderr:
                    err_lines.append(line)
                    if WAITING in line:
                        seen.set()

            reader = threading.Thread(target=read_err, daemon=True)
            reader.start()
            deadline = time.monotonic() + 30
            while not seen.is_set() and time.monotonic() < deadline:
                if self.line_count() > 1:  # B ran the command itself
                    break
                time.sleep(0.05)
        finally:
            self.go.touch()
        first_out = first.communicate(timeout=120)
        out = second.stdout.read() if second.stdout else ""
        second.wait(timeout=120)
        reader.join(timeout=10)
        for stream in (second.stdout, second.stderr):
            if stream is not None:
                stream.close()
        self.assertEqual(first.returncode, 0, first_out)
        self.assertEqual(self.line_count(), 1, f"B ran the command: {out}{err_lines}")
        self.assertTrue(seen.is_set(), f"B did not wait: {err_lines}")
        self.assertEqual(second.returncode, 0, out)
        runs = self.passing_verify(root, SPEC, head)
        self.assertEqual(len(runs), 1, runs)
        self.assertEqual(runs[0].get("proven_by"), OTHER, runs)
        self.assertIn('"proven_by"', out)


class NoLockTest(RunLockCase):
    """AGENT-LOOP-AC02: red runs, dirty trees and plain verify runs take no lock."""

    def test_AGENT_LOOP_AC02_red_dirty_plain_verify_take_no_lock(self) -> None:
        # AGENT-LOOP-AC02: no `<git dir>/specone/runs/` folder is made by a red
        # run, a verify run on a dirty tree, or a verify run without --skip-proven.
        command = self.command(sleep=0)
        cases = {
            "red": ["--phase", "red"],
            "dirty": ["--phase", "verify", "--skip-proven"],
            "plain verify": ["--phase", "verify"],
        }
        for name, extra in cases.items():
            with self.subTest(case=name):
                root = self.committed()
                write_state(
                    root,
                    SPEC,
                    state="verifying" if name != "red" else "implementing",
                    history=path_to("verifying" if name != "red" else "implementing"),
                    runs=[],
                )
                if name == "dirty":
                    (root / "src.py").write_text("x = 2\n", encoding="utf-8")
                argv = ["testrun", SPEC, "--cmd", command, *extra, "--root", str(root)]
                code, payload = json_out(argv)
                self.assertIn(code, (0, 1), payload)
                self.assertFalse(self.runs_dir(root).exists(), f"{name}: a lock was taken")
