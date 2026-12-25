"""Runs the `make check` jobs at once and prints the failing logs last (AGENT-LOOP-AC01).

`check_jobs.py --bin BIN name=command ...` (run by `make check`) first checks
that `ruff`, `mypy` and `coverage` are there (`<BIN><tool>` executable, or on
PATH when BIN is empty); a missing one prints `missing <tool>: run make setup`
and exits 2 before any job starts. Then it starts every job through the shell
at the same time, each with its output in its own temp file, and waits for all
of them. It prints each log under `== <job> ==`: the passing jobs first, the
failing jobs last, in the given order within each group, so the tail that
`specone testrun` stores holds the failure. When a job failed, the last line
is `FAILED: <job>[ <job>...]` and it exits 1; otherwise it exits 0.
Standard library only.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence

TOOLS = ("ruff", "mypy", "coverage")


def missing_tool(bin_dir: str) -> str | None:
    """Returns the first dev tool that is not there, or None.

    Args:
        bin_dir: The tools folder with a trailing separator, or "" to look on PATH.
    """
    for tool in TOOLS:
        if bin_dir:
            path = bin_dir + tool
            found = os.path.isfile(path) and os.access(path, os.X_OK)
        else:
            found = shutil.which(tool) is not None
        if not found:
            return tool
    return None


def run_jobs(jobs: list[tuple[str, str]]) -> list[tuple[str, int, str]]:
    """Runs every job through the shell at once and returns (name, code, log) in order.

    Args:
        jobs: (name, shell command) pairs in the given order.
    """
    with tempfile.TemporaryDirectory(prefix="specone-check-") as folder:
        started = []
        for index, (name, command) in enumerate(jobs):
            log = open(os.path.join(folder, f"{index}.log"), "w+b")  # noqa: SIM115
            # The commands come from the Makefile (`make check`), never from input.
            proc = subprocess.Popen(  # noqa: S602
                command, shell=True, stdout=log, stderr=subprocess.STDOUT
            )
            started.append((name, proc, log))
        results = []
        for name, proc, log in started:
            code = proc.wait()
            log.seek(0)
            text = log.read().decode("utf-8", errors="replace")
            log.close()
            results.append((name, code, text))
    return results


def main(argv: Sequence[str] | None = None) -> int:
    """Checks the tools, runs the jobs and prints their logs; returns the exit code.

    Args:
        argv: The arguments after the script name (None reads sys.argv).
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bin", default="", help="dev tools folder; empty looks on PATH")
    parser.add_argument("jobs", nargs="+", metavar="name=command")
    args = parser.parse_args(argv)
    jobs = []
    for item in args.jobs:
        name, sep, command = item.partition("=")
        if not sep or not name:
            parser.error(f"not name=command: {item}")
        jobs.append((name, command))
    tool = missing_tool(args.bin)
    if tool:
        print(f"missing {tool}: run make setup", file=sys.stderr)
        return 2
    results = run_jobs(jobs)
    failed = [name for name, code, _ in results if code != 0]
    ordered = [r for r in results if r[1] == 0] + [r for r in results if r[1] != 0]
    for name, _, text in ordered:
        print(f"== {name} ==")
        sys.stdout.write(text if not text or text.endswith("\n") else text + "\n")
    if failed:
        print(f"FAILED: {' '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
