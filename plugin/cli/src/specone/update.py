"""Tells the user when a newer specone release is out (UPDATE-NOTICE)."""

from __future__ import annotations

from pathlib import Path

URL = "https://api.github.com/repos/visieai/specone/releases/latest"


def notice_text(latest: str, current: str, where: Path, root: Path) -> str:
    """Builds the notice line (not written yet)."""
    return ""
