"""Unit tests for the specone CLI. Every test name or comment cites an AC ID."""

import pathlib
import sys

if sys.platform == "win32":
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

import os as _os

# UPDATE-NOTICE-AC02: no test reaches the network; the update tests turn the check on.
_os.environ.setdefault("SPECONE_NO_UPDATE_CHECK", "1")

# The guard's own time limit depends on the machine, and a CI machine is slow
# (GUARD-CLOSE-AC04). Only the tests of the limit use the real one, `OWN_LIMIT`.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from specone import guard

OWN_LIMIT = guard.MAX_CHECK_SECONDS
guard.MAX_CHECK_SECONDS = 600.0
