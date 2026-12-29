"""Unit tests for the specone CLI. Every test name or comment cites an AC ID."""

import pathlib
import subprocess
import sys
from typing import Any

# GitHub's Windows machine is up to 16 times slower than a laptop, so a fixed
# time limit is longer there; the growth checks are the same (TEST-HYGIENE-AC02).
SLOW_MACHINE = 6 if sys.platform == "win32" else 1

if sys.platform == "win32":
    # A wait of a minute or more only stops a hung child: it gets longer too.
    _communicate, _wait = subprocess.Popen.communicate, subprocess.Popen.wait

    def _longer(timeout: float | None) -> float | None:
        return timeout * SLOW_MACHINE if timeout is not None and timeout >= 60 else timeout

    def _slow_communicate(self: Any, input: Any = None, timeout: float | None = None) -> Any:
        return _communicate(self, input, _longer(timeout))

    def _slow_wait(self: Any, timeout: float | None = None) -> int:
        return _wait(self, _longer(timeout))

    subprocess.Popen.communicate = _slow_communicate  # type: ignore[method-assign]
    subprocess.Popen.wait = _slow_wait  # type: ignore[method-assign]

    # Test fixtures are written with LF on every OS, as the repository stores
    # them (CLI-WINDOWS-AC02, AC03): Windows would turn "\n" into "\r\n".
    _write_text = pathlib.Path.write_text

    def _write_text_lf(
        self: pathlib.Path,
        data: str,
        encoding: str | None = None,
        errors: str | None = None,
        newline: str | None = "\n",
    ) -> int:
        return _write_text(self, data, encoding, errors, newline)

    pathlib.Path.write_text = _write_text_lf  # type: ignore[method-assign]

import os as _os  # noqa: E402

# UPDATE-NOTICE-AC02: no test reaches the network; the update tests turn the check on.
_os.environ.setdefault("SPECONE_NO_UPDATE_CHECK", "1")

# The guard's own time limit depends on the machine, and a CI machine is slow
# (GUARD-CLOSE-AC04). Only the tests of the limit use the real one, `OWN_LIMIT`.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from specone import guard  # noqa: E402

OWN_LIMIT = guard.MAX_CHECK_SECONDS
guard.MAX_CHECK_SECONDS = 600.0
