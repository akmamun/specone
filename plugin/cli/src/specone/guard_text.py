"""The words of a Bash call that a program reads as text, never as a file (spec: GUARD-PROSE)."""

from __future__ import annotations


def without_text(call: str, cwd: str, most: int) -> str | None:
    """The call with each text word replaced by a plain one, or None (not built yet)."""
    del call, cwd, most
    return None
