"""A failed `make check` names the failed job at the end (spec: AGENT-LOOP).

AGENT-LOOP-AC01: the Makefile `check` target calls `scripts/check_jobs.py` with
its five jobs (lint, typecheck, coverage, validate-specs, evals; evals added by
TEST-SPEC-EVALS-AC02) as `name=command`
arguments and `--bin "$(BIN)"` (the same option `release_check.py` takes). The
script runs the jobs at once, prints each log under `== <job> ==` (passing jobs
first, failing jobs last, given order within each group), ends with
`FAILED: <job>...` and exits 1; all passing: the five logs in order, exit 0. A
missing `ruff`, `mypy` or `coverage` (`<BIN><tool>` not executable, or not on
PATH when BIN is empty) prints `missing <tool>: run make setup` and exits 2
before any job starts.

The tests call the script directly with fake jobs (small Python commands run
through the shell) and a BIN folder of fake tools.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_test_hygiene import make_recipe

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "check_jobs.py"
JOBS = ["lint", "typecheck", "coverage", "validate-specs", "evals"]
TOOLS = ["ruff", "mypy", "coverage"]
# The part of the output `specone testrun` stores (OUTPUT_TAIL_CHARS in workflow.py).
TAIL = 4000
IS_POSIX = os.name != "nt"

# A fake job: waits until every job has written its start marker (so it passes
# only when the jobs run at the same time), prints a long log that ends with
# `<NAME>-END`, then exits with the given code.
JOB_CODE = """\
import os, sys, time
from pathlib import Path
name, code, folder, count = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
(folder / (name + ".started")).write_text("x")
end = time.monotonic() + 20
while len(list(folder.glob("*.started"))) < count:
    if time.monotonic() > end:
        print(name + "-NOT-PARALLEL")
        sys.exit(3)
    time.sleep(0.02)
print(name + "-START")
print((name + "-log ") * 600)
print(name + "-END")
sys.exit(code)
"""


@unittest.skipUnless(IS_POSIX, "fake tools are sh scripts (macOS and Linux only)")
class CheckJobsCase(unittest.TestCase):
    """Runs scripts/check_jobs.py with fake jobs, a fake BIN and a private work folder."""

    def setUp(self) -> None:
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.marks = self.root / "marks"
        self.marks.mkdir()
        self.job_py = self.root / "job.py"
        self.job_py.write_text(JOB_CODE, encoding="utf-8")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for tool in TOOLS:
            self.fake_tool(self.bin, tool)

    def fake_tool(self, folder: Path, name: str, mode: int = 0o755) -> None:
        tool = folder / name
        tool.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        tool.chmod(mode)

    def job(self, name: str, code: int, count: int = len(JOBS)) -> str:
        command = [sys.executable, str(self.job_py), name, str(code), str(self.marks), str(count)]
        return f"{name}={shlex.join(command)}"

    def run_jobs(
        self, args: list[str], bin_arg: str | None = None, path: str | None = None
    ) -> tuple[int, str]:
        self.assertTrue(SCRIPT.is_file(), "scripts/check_jobs.py is missing")
        env = dict(os.environ)
        if path is not None:
            env["PATH"] = path
        bin_value = f"{self.bin}/" if bin_arg is None else bin_arg
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--bin", bin_value, *args],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        return result.returncode, result.stdout + result.stderr

    def headers(self, out: str) -> list[str]:
        return re.findall(r"^== (.+?) ==\s*$", out, re.M)


class FailedJobsTest(CheckJobsCase):
    def test_AGENT_LOOP_AC01_failing_job_log_is_last_then_failed_line(self) -> None:
        # AGENT-LOOP-AC01: lint fails, the rest pass; passing logs first in the given
        # order, the lint log last, the last line `FAILED: lint`, exit 1.
        codes = {"lint": 1, "typecheck": 0, "coverage": 0, "validate-specs": 0, "evals": 0}
        code, out = self.run_jobs([self.job(n, codes[n]) for n in JOBS])
        self.assertEqual(code, 1, out[-TAIL:])
        self.assertEqual(
            self.headers(out),
            ["typecheck", "coverage", "validate-specs", "evals", "lint"],
            out[-TAIL:],
        )
        self.assertEqual(out.rstrip().splitlines()[-1].strip(), "FAILED: lint")
        self.assertNotIn("NOT-PARALLEL", out, "the jobs did not run at the same time")
        # Each log sits under its own header.
        for name in JOBS:
            with self.subTest(job=name):
                start = out.index(f"== {name} ==")
                self.assertIn(f"{name}-END", out[start:])

    def test_AGENT_LOOP_AC01_stored_tail_holds_the_failing_log_and_failed_line(self) -> None:
        # AGENT-LOOP-AC01: every log is longer than 4000 characters; the last 4000
        # characters (what `specone testrun` stores) hold the lint log and the FAILED line.
        codes = {"lint": 1, "typecheck": 0, "coverage": 0, "validate-specs": 0, "evals": 0}
        code, out = self.run_jobs([self.job(n, codes[n]) for n in JOBS])
        self.assertEqual(code, 1, out[-TAIL:])
        tail = out[-TAIL:]
        self.assertIn("lint-END", tail)
        self.assertIn("lint-log", tail)
        self.assertIn("FAILED: lint", tail)
        for name in ("typecheck", "coverage", "validate-specs", "evals"):
            self.assertNotIn(f"{name}-END", tail, f"the passing {name} log is after the failure")

    def test_AGENT_LOOP_AC01_two_failing_jobs_keep_the_given_order(self) -> None:
        # AGENT-LOOP-AC01: lint and coverage fail; passing typecheck, validate-specs, evals,
        # then failing lint, coverage; `FAILED: lint coverage`, exit 1.
        codes = {"lint": 1, "typecheck": 0, "coverage": 2, "validate-specs": 0, "evals": 0}
        code, out = self.run_jobs([self.job(n, codes[n]) for n in JOBS])
        self.assertEqual(code, 1, out[-TAIL:])
        self.assertEqual(
            self.headers(out),
            ["typecheck", "validate-specs", "evals", "lint", "coverage"],
            out[-TAIL:],
        )
        self.assertEqual(out.rstrip().splitlines()[-1].strip(), "FAILED: lint coverage")


class PassingJobsTest(CheckJobsCase):
    def test_AGENT_LOOP_AC01_all_passing_prints_logs_in_order_and_exits_zero(self) -> None:
        # AGENT-LOOP-AC01: every job passes: five logs in the given order, no FAILED, exit 0.
        code, out = self.run_jobs([self.job(n, 0) for n in JOBS])
        self.assertEqual(code, 0, out[-TAIL:])
        self.assertEqual(self.headers(out), JOBS, out[-TAIL:])
        self.assertNotIn("FAILED", out)
        self.assertNotIn("NOT-PARALLEL", out, "the jobs did not run at the same time")


class MissingToolTest(CheckJobsCase):
    def test_AGENT_LOOP_AC01_tool_not_executable_in_bin_exits_2_before_any_job(self) -> None:
        # AGENT-LOOP-AC01: <BIN>mypy exists but is not executable -> `missing mypy: run
        # make setup`, exit 2, and no job started.
        (self.bin / "mypy").chmod(0o644)
        code, out = self.run_jobs([self.job(n, 0) for n in JOBS])
        self.assertEqual(code, 2, out[-TAIL:])
        self.assertIn("missing mypy: run make setup", out)
        self.assertEqual(list(self.marks.iterdir()), [], "a job started despite a missing tool")
        self.assertEqual(self.headers(out), [])

    def test_AGENT_LOOP_AC01_empty_bin_looks_on_path(self) -> None:
        # AGENT-LOOP-AC01: with BIN empty the tools are looked up on PATH; ruff missing
        # there -> `missing ruff: run make setup`, exit 2, no job; all present -> jobs run.
        on_path = self.root / "pathbin"
        on_path.mkdir()
        for tool in ("mypy", "coverage"):
            self.fake_tool(on_path, tool)
        code, out = self.run_jobs([self.job("lint", 0, count=1)], bin_arg="", path=str(on_path))
        self.assertEqual(code, 2, out[-TAIL:])
        self.assertIn("missing ruff: run make setup", out)
        self.assertEqual(list(self.marks.iterdir()), [], "a job started despite a missing tool")

        self.fake_tool(on_path, "ruff")
        code, out = self.run_jobs([self.job("lint", 0, count=1)], bin_arg="", path=str(on_path))
        self.assertEqual(code, 0, out[-TAIL:])
        self.assertEqual(self.headers(out), ["lint"], out[-TAIL:])


class MakefileTest(unittest.TestCase):
    def test_AGENT_LOOP_AC01_make_check_calls_check_jobs_with_five_jobs_and_bin(self) -> None:
        # AGENT-LOOP-AC01: the `check` recipe calls scripts/check_jobs.py with the five
        # jobs as name=command arguments and BIN.
        recipe = " ".join(line.rstrip("\\") for line in make_recipe("check"))
        self.assertIn("scripts/check_jobs.py", recipe, "make check does not call check_jobs.py")
        self.assertIn("$(BIN)", recipe)
        for name in JOBS:
            with self.subTest(job=name):
                self.assertRegex(
                    recipe, rf"{re.escape(name)}=[^ ]*\$\(MAKE\)[^\n]*?\b{re.escape(name)}\b"
                )


if __name__ == "__main__":
    unittest.main()
