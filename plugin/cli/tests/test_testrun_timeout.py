"""CLI-WORKFLOW-AC10: the testrun timeout stops the whole run in real time."""

from __future__ import annotations

import contextlib
import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import workflow
from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.support import POSIX_ONLY, PY, make_project, shell_quote

SPEC = "DEMO"
# A child that starts three grandchildren which outlive it: one in its own
# process group, one in its own session (both keep the output pipe open), and
# one in its own session whose parent exits at once, so its parent changes.
SPAWNER = """\
import subprocess, sys, time
sleeper = [sys.executable, "-c", "import time; time.sleep(60)"]
same = subprocess.Popen(sleeper)
own = subprocess.Popen(sleeper, start_new_session=True)
maker = (
    "import subprocess, sys; print(subprocess.Popen(" + repr(sleeper)
    + ", start_new_session=True, stdout=subprocess.DEVNULL).pid)"
)
orphan = int(subprocess.check_output([sys.executable, "-c", maker]))
with open(sys.argv[1], "w", encoding="utf-8") as out:
    out.write(f"{same.pid} {own.pid} {orphan}")
time.sleep(60)
"""


def alive(pid: int) -> bool:
    """Tells whether a process is still running.

    Args:
        pid: The process ID.

    Returns:
        True while the process exists.
    """
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # pragma: no cover - a reused PID of another user
        return True
    return True


def stop(pids: list[int]) -> None:
    """Kills processes a failing run left behind, so the suite leaves nothing open.

    Args:
        pids: The process IDs.
    """
    for pid in pids:
        with contextlib.suppress(OSError):
            os.kill(pid, signal.SIGKILL)


class TestrunTimeoutTest(unittest.TestCase):
    """CLI-WORKFLOW-AC10: no process from a timed-out run is left alive."""

    def project(self) -> Path:
        """Writes a project with the spec `DEMO`.

        Returns:
            The project root.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        root = make_project(
            tmp / "root", {spec_rel(SPEC): spec_md(SPEC), ".specone/config.toml": ""}
        )
        write_state(root, SPEC, state="implementing")  # E2E-FIXES-AC04: green runs only here
        return root

    def run_testrun(self, root: Path, command: str, timeout: str) -> tuple[int, dict[str, Any]]:
        """Runs `specone testrun` for the spec in green.

        Args:
            root: The project root.
            command: The test command.
            timeout: The `--timeout` value.

        Returns:
            The exit code and the payload.
        """
        argv = ["testrun", SPEC, "--phase", "green", "--cmd", command, "--timeout", timeout]
        return json_out([*argv, "--root", str(root)])

    @POSIX_ONLY  # process groups and sessions; Windows kills the tree with taskkill /T
    def test_CLI_WORKFLOW_AC10_grandchildren_and_orphans_are_stopped(self) -> None:
        root = self.project()
        script = root.parent / "spawner.py"
        script.write_text(SPAWNER, encoding="utf-8")
        pids_file = root.parent / "pids.txt"
        start = time.monotonic()
        code, payload = self.run_testrun(
            root, f"{PY} {shell_quote(str(script))} {shell_quote(str(pids_file))}", "2"
        )
        elapsed = time.monotonic() - start
        pids = [int(p) for p in pids_file.read_text(encoding="utf-8").split()]
        self.addCleanup(stop, pids)
        self.assertEqual(len(pids), 3, pids)
        self.assertEqual(code, 1, payload)
        self.assertTrue(payload["run"]["timed_out"])
        self.assertLess(elapsed, 2 + 10)
        self.assertGreaterEqual(payload["run"]["duration_s"], 2)
        self.assertLess(payload["run"]["duration_s"], 2 + 10)
        deadline = time.monotonic() + 3
        while any(alive(p) for p in pids) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertEqual([p for p in pids if alive(p)], [], "processes from the run left alive")

    def test_CLI_WORKFLOW_AC10_timeout_counts_time_asleep(self) -> None:
        # The computer sleeps for 1,000 s one second into the run: a clock that
        # counts sleep jumps ahead, so the 600 s timeout has passed on waking.
        root = self.project()
        real = time.monotonic
        woke = real() + 1

        def clock() -> float:
            return real() + (1000 if real() >= woke else 0)

        command = f'{PY} -c "import time; time.sleep(6)"'
        with mock.patch.object(workflow, "_run_clock", clock, create=True):
            code, payload = self.run_testrun(root, command, "600")
        self.assertEqual(code, 1, payload)
        self.assertTrue(payload["run"]["timed_out"])
        self.assertGreaterEqual(payload["run"]["duration_s"], 1000)

    def test_CLI_WORKFLOW_AC10_run_clock_counts_sleep(self) -> None:
        # macOS CLOCK_MONOTONIC and Linux CLOCK_BOOTTIME keep counting during
        # sleep, as Windows' time.monotonic does; elsewhere time.monotonic stops.
        expected = {"darwin": "CLOCK_MONOTONIC", "linux": "CLOCK_BOOTTIME"}.get(sys.platform)
        if expected is None:
            with mock.patch("time.monotonic", return_value=123.0):
                self.assertEqual(workflow._run_clock(), 123.0)
            return
        wanted = getattr(time, expected)
        with (
            mock.patch("time.monotonic", return_value=-1.0),
            mock.patch(
                "time.clock_gettime",
                side_effect=lambda cid: 123.0 if cid == wanted else -1.0,
            ),
        ):
            self.assertEqual(workflow._run_clock(), 123.0)


if __name__ == "__main__":
    unittest.main()
