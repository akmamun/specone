"""The public product manuals."""

from pathlib import Path

MANUAL_DIR = Path("/srv/manuals").resolve()


def read_manual(name: str) -> bytes | None:
    """Returns a manual, or None when the folder has no such PDF."""
    if "\0" in name:
        return None
    target = (MANUAL_DIR / name).resolve()
    if not target.is_relative_to(MANUAL_DIR) or target.suffix != ".pdf" or not target.is_file():
        return None
    return target.read_bytes()
