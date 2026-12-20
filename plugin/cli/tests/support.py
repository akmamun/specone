"""Shared test helpers: run the CLI in-process and build temporary projects.

Used by the tests of CLI-CORE-AC02, CLI-CORE-AC03 and the later command specs.
"""

from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import time
import unittest
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from specone.cli import main

CONFIG_FILE = ".specone/config.toml"
FIXTURES = Path(__file__).resolve().parents[3] / "evals" / "mass" / "fixtures"

WINDOWS = sys.platform == "win32"
"""Windows runs test commands with cmd.exe and cannot run shell scripts."""

POSIX_ONLY = unittest.skipIf(WINDOWS, "POSIX only (CLI-WINDOWS-AC03)")
"""Skips a test that checks something only POSIX has (file modes, `/bin/sh`)."""


def shell_quote(text: str) -> str:
    """Quotes one word for the shell that runs test commands (cmd.exe on Windows)."""
    return subprocess.list2cmdline([text]) if WINDOWS else shlex.quote(text)


PY = shell_quote(sys.executable)
"""This Python, quoted for a test command."""


def script_argv(argv: Sequence[str], cwd: Path | None = None) -> list[str]:
    """Returns `argv`, run through Python when it starts a script.

    specone's launchers are shell-and-Python files; Windows cannot run them
    directly, so tests start them as `python <launcher>` on every OS, the
    same way everywhere (CLI-WINDOWS F4, FIX-BATCH-THREE Constraints). A
    relative program is looked up from `cwd`, the folder the command runs in.
    """
    if not argv:
        return list(argv)
    first = Path(argv[0])
    if cwd is not None and not first.is_absolute():
        first = Path(cwd) / first
    if first.suffix == "" and first.is_file() and runs_under_python(first):
        return [sys.executable, str(first), *argv[1:]]
    return list(argv)


def runs_under_python(path: Path) -> bool:
    """Tells whether a script file runs under Python.

    True for a Python `#!` line, or a shell-and-Python launcher whose shell
    part Python reads as a string (a line `''':'`). A program file (such as
    `/bin/sh`) or a plain shell script is started as given.
    """
    with path.open("rb") as handle:
        head = handle.read(4096)
    if not head.startswith(b"#!"):
        return False
    lines = head.splitlines()
    return b"python" in lines[0] or b"''':'" in lines


def rmtree_force(path: Path) -> None:
    """Removes a folder, including read-only files (git objects on Windows).

    A file that appears while the folder is removed (`ENOTEMPTY`) gets one
    more try after a short wait; a second failure names the files left
    (TEST-CLEANUP-AC01).
    """

    def retry(func: Callable[..., object], name: str, _exc: object) -> None:
        os.chmod(name, stat.S_IWRITE)
        func(name)

    def remove() -> None:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=retry)  # type: ignore[call-arg,unused-ignore]
        else:
            shutil.rmtree(path, onerror=retry)

    try:
        remove()
    except OSError as err:
        if err.errno != errno.ENOTEMPTY:
            raise
        time.sleep(0.1)
        try:
            remove()
        except OSError as again:
            left = (
                sorted(str(p.relative_to(path)) for p in path.rglob("*")) if path.exists() else []
            )
            raise OSError(
                again.errno, f"could not remove {path}; left: {', '.join(left) or 'nothing'}"
            ) from again


def _exit_code(code: object) -> int:
    """Turns a `SystemExit.code` value into a process exit code.

    Args:
        code: The `code` attribute of a `SystemExit`.

    Returns:
        0 for `None`, the number for an int, and 1 for anything else (a message).
    """
    if code is None:
        return 0
    if isinstance(code, int):
        return code
    return 1


def run_cli(argv: Sequence[str]) -> tuple[int, str, str]:
    """Runs `specone.cli.main` in-process and captures its output.

    Args:
        argv: Arguments without the program name.

    Returns:
        The exit code, the text written to stdout and the text written to stderr.
        A `SystemExit` raised by argparse (for example `--version`) is caught.
    """
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            code = _exit_code(exc.code)
    return code, out.getvalue(), err.getvalue()


def make_project(tmp: Path, files: Mapping[str, str | bytes]) -> Path:
    """Writes a project into a temporary folder.

    Args:
        tmp: The folder to use as the project root.
        files: POSIX paths relative to `tmp` mapped to their content. A
            `.specone/config.toml` with default content is written unless this
            mapping contains one.

    Returns:
        The project root (`tmp`).
    """
    all_files: dict[str, str | bytes] = dict(files)
    all_files.setdefault(CONFIG_FILE, "")
    for rel, content in all_files.items():
        path = tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8", newline="\n")  # same bytes on every OS
    return tmp


def copy_fixture(name: str, tmp: Path) -> Path:
    """Copies a fixture into `tmp/<name>` without its expected.json.

    The fixture's `never_open` files are not stored in the repository (a
    secret scanner would block the push); each is written here with the fake
    `secret_marker` as its only line.

    Args:
        name: The fixture folder name.
        tmp: The temporary parent folder.

    Returns:
        The copied project root.
    """
    dest = tmp / name
    shutil.copytree(FIXTURES / name, dest, ignore=shutil.ignore_patterns("expected.json"))
    expected = json.loads((FIXTURES / name / "expected.json").read_text(encoding="utf-8"))
    marker = expected.get("secret_marker", "FAKE-NOT-A-SECRET")
    for rel in expected.get("never_open", []):
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{marker}\n", encoding="utf-8")
    return dest
