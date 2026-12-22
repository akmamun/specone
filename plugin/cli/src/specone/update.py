"""Tells the user when a newer specone release is out (UPDATE-NOTICE).

Only `specone next` calls `check`. It asks GitHub at most once a day, waits at
most 2 seconds, sends no project or user data and stays silent on any failure.
"""

from __future__ import annotations

import itertools
import json
import os
import re
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from specone import __version__

URL = "https://api.github.com/repos/visieai/specone/releases/latest"
TIMEOUT_S = 2
MAX_AGE_S = 24 * 3600
_TAG_RE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
_REPO = "https://github.com/visieai/specone.git"


def enabled(config: dict[str, Any]) -> bool:
    """Whether the check may run (UPDATE-NOTICE-AC02).

    Args:
        config: The project config.

    Returns:
        False when `SPECONE_NO_UPDATE_CHECK` is set (not `0`), `CI` is set (not
        `false`) or `[updates] check = false`; else True.
    """
    off = os.environ.get("SPECONE_NO_UPDATE_CHECK", "")
    ci = os.environ.get("CI", "")
    updates = config.get("updates")
    if off and off != "0":
        return False
    if ci and ci.lower() != "false":
        return False
    return not (isinstance(updates, dict) and updates.get("check") is False)


def parse(version: object) -> tuple[int, int, int] | None:
    """Reads `X.Y.Z` (with an optional `v`) as three numbers, else None."""
    if not isinstance(version, str):
        return None
    match = _TAG_RE.fullmatch(version.strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def cache_file() -> Path:
    """The cache file in the user cache folder (UPDATE-NOTICE constraints)."""
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"])
    elif os.environ.get("XDG_CACHE_HOME"):
        base = Path(os.environ["XDG_CACHE_HOME"])
    else:
        base = Path.home() / ".cache"
    return base / "specone" / "latest-release.json"


def _read_cache(path: Path, now: float) -> tuple[bool, str | None]:
    """Returns (fresh, latest); a broken, old or future cache is not fresh."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        checked = float(data["checked_at"])
    except (OSError, ValueError, TypeError, KeyError):
        return False, None
    if not 0 <= now - checked < MAX_AGE_S:
        return False, None
    latest = data.get("latest")
    return True, latest if isinstance(latest, str) else None


def _write_cache(path: Path, now: float, latest: str | None) -> None:
    """Writes the cache atomically; any failure is ignored (UPDATE-NOTICE-AC01)."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, tmp = tempfile.mkstemp(dir=path.parent, prefix=".latest-", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump({"checked_at": now, "latest": latest}, out)
        os.replace(tmp, path)
    except OSError:
        return


def _fetch() -> str | None:
    """Asks GitHub for the latest release; None on any failure."""
    request = urllib.request.Request(URL, headers={"User-Agent": f"specone/{__version__}"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:  # noqa: S310 (fixed https URL)
            data = json.loads(response.read().decode("utf-8"))
    except Exception:  # UPDATE-NOTICE-AC01: any failure is silent
        return None
    tag = data.get("tag_name") if isinstance(data, dict) else None
    return tag if isinstance(tag, str) else None


def latest_release(now: float | None = None) -> str | None:
    """The latest release tag, from a cache younger than a day or one request."""
    now = time.time() if now is None else now
    path = cache_file()
    fresh, latest = _read_cache(path, now)
    if fresh:
        return latest
    latest = _fetch()
    _write_cache(path, now, latest)
    return latest


def notice_text(latest: str, current: str, where: Path, root: Path) -> str:
    """The notice line for the install type (UPDATE-NOTICE-AC04).

    Args:
        latest: The newer version, `X.Y.Z`.
        current: The running version.
        where: The folder of the running specone package.
        root: The project root.

    Returns:
        `specone <latest> is out (you have <current>). Update: <how>`.
    """
    parts = where.parts
    if any(pair == (".claude", "plugins") for pair in itertools.pairwise(parts)):
        how = (
            "`claude plugin marketplace remove specone`, then "
            f"`/plugin install specone --marketplace visieai/specone#dist-v{latest}`, "
            "restart, then `/specone:init`"
        )
    elif where.is_relative_to(root):
        how = "`git submodule update --remote tools/specone`, then `specone init` (docs/install.md)"
    else:
        how = (
            f'`uv tool install --force "git+{_REPO}@v{latest}#subdirectory=plugin/cli"`, '
            "then `specone init` (pipx and `@dist`: docs/install.md)"
        )
    return f"specone {latest} is out (you have {current}). Update: {how}"


def check(config: dict[str, Any], root: Path) -> dict[str, str] | None:
    """The `update` field of `specone next` (UPDATE-NOTICE-AC03).

    Args:
        config: The project config.
        root: The project root.

    Returns:
        `{current, latest, text}` when a higher release is out, else None.
    """
    if not enabled(config):
        return None
    tag = latest_release()
    new, now = parse(tag), parse(__version__)
    if new is None or now is None or new <= now:
        return None
    latest = ".".join(map(str, new))
    text = notice_text(latest, __version__, Path(__file__).resolve().parent, root)
    return {"current": __version__, "latest": latest, "text": text}
