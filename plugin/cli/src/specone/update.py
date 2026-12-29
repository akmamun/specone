"""Tells the user when a newer specone release is out (UPDATE-NOTICE).

Only `specone next` calls `check`. It asks GitHub at most once a day (4 hours
after a failure), waits at most 2 seconds and sends no project or user data. A
failure is silent until checks failed on 3 days (AC05). `specone upgrade` uses
`fetch_latest` too (UPGRADE-CMD).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import ssl
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from specone import __version__

URL = "https://api.github.com/repos/visieai/specone/releases/latest"
TIMEOUT_S = 2
# The whole request, DNS and a slow-drip body included (review F1).
DEADLINE_S: float = TIMEOUT_S
MAX_AGE_S = 24 * 3600
RETRY_S = 4 * 3600  # after a failed check
MAX_RESPONSE_BYTES = 1024 * 1024
_TAG_RE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
# UPDATE-NOTICE-AC05: the causes of a failed check and their fixed words.
CAUSES = {
    "certificate": "certificate problem",
    "network": "network problem",
    "github-limit": "GitHub limit",
    "other": "other problem",
}
FAILED_DAYS = 3
QUIET_DAYS = 7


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
    if ci and ci != "false":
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


@dataclass(frozen=True)
class _Cache:
    """What the cache file holds (UPDATE-NOTICE-AC01, AC05).

    Attributes:
        checked_at: When GitHub was last asked.
        latest: The latest release tag; None after a failed check.
        failed_days: Days with a failed check since the last success.
        failed_on: The last of them.
        cause: Why the last check failed, a key of `CAUSES`.
        shown_on: The day the failure line was last shown first.
    """

    checked_at: float
    latest: str | None
    failed_days: int = 0
    failed_on: datetime.date | None = None
    cause: str | None = None
    shown_on: datetime.date | None = None

    def fresh(self, now: float) -> bool:
        """Whether no new request is due."""
        return now - self.checked_at < (RETRY_S if self.latest is None else MAX_AGE_S)


def _day(now: float) -> datetime.date:
    """The UTC date of a time."""
    return datetime.datetime.fromtimestamp(now, datetime.UTC).date()


def _past_day(value: object, today: datetime.date) -> datetime.date | None:
    """A stored date up to today; None for anything else."""
    try:
        day = datetime.date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return day if day is not None and day <= today else None


def _read_cache(path: Path, now: float) -> _Cache | None:
    """Reads the cache; None when it is missing, broken or dated in the future.

    A bad failure field counts as not set (UPDATE-NOTICE-AC05).
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        checked = float(data["checked_at"])
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return None
    if not checked <= now:
        return None
    latest, days, cause = data.get("latest"), data.get("failed_days"), data.get("cause")
    today = _day(now)
    return _Cache(
        checked,
        latest if isinstance(latest, str) else None,
        days if type(days) is int and days > 0 else 0,
        _past_day(data.get("failed_on"), today),
        cause if isinstance(cause, str) and cause in CAUSES else None,
        _past_day(data.get("shown_on"), today),
    )


def _write_cache(path: Path, cache: _Cache) -> bool:
    """Writes the cache atomically; False on any failure (UPDATE-NOTICE-AC01)."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, tmp = tempfile.mkstemp(dir=path.parent, prefix=".latest-", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(vars(cache), out, default=str)  # a date as YYYY-MM-DD
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def _cause(error: BaseException) -> str:
    """The fixed cause of a failed request, by the error's type only (AC05)."""
    if isinstance(error, urllib.error.HTTPError):
        return "github-limit" if error.code in (403, 429) else "other"
    if isinstance(error, urllib.error.URLError) and isinstance(error.reason, BaseException):
        error = error.reason
    if isinstance(error, ssl.SSLCertVerificationError):
        return "certificate"
    if isinstance(error, OSError) and not isinstance(error, ssl.SSLError):
        return "network"
    return "other"


def _fetch(timeout: float) -> tuple[str | None, str]:
    """Asks GitHub for the latest release: (tag, "") or (None, cause)."""
    request = urllib.request.Request(URL, headers={"User-Agent": f"specone/{__version__}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (fixed https URL)
            body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            return None, "other"
        data = json.loads(body.decode("utf-8"))
    except Exception as error:  # UPDATE-NOTICE-AC01: never an error, only its cause
        return None, _cause(error)
    tag = data.get("tag_name") if isinstance(data, dict) else None
    return (tag, "") if isinstance(tag, str) else (None, "other")


def fetch_latest(seconds: float, timeout: float = TIMEOUT_S) -> tuple[str | None, str]:
    """`_fetch` stopped after `seconds` in all (UPDATE-NOTICE-AC01, review F1).

    The socket timeout bounds each read, not the name lookup or a body that
    trickles in, so the request runs in a daemon thread and is left behind,
    as a network failure, when the time is up.

    Returns:
        The release tag and "", or None and a key of `CAUSES`.
    """
    found: list[tuple[str | None, str]] = []
    worker = threading.Thread(target=lambda: found.append(_fetch(timeout)), daemon=True)
    worker.start()
    worker.join(seconds)
    return found[0] if found else (None, "network")


def _checked(now: float) -> tuple[Path, _Cache] | None:
    """The cache, after a new request when one is due.

    None when there is no cache folder (no home folder) or the cache cannot be
    written (UPDATE-NOTICE-AC01: any failure shows no notice).
    """
    try:
        path = cache_file()
    except (RuntimeError, OSError, KeyError):
        return None
    old = _read_cache(path, now)
    if old is not None and old.fresh(now):
        return path, old
    latest, cause = fetch_latest(DEADLINE_S)
    old = old or _Cache(now, None)
    new = _Cache(now, latest, shown_on=old.shown_on)
    if latest is None:
        today = _day(now)
        days = old.failed_days + (old.failed_on != today)
        new = replace(new, failed_days=days, failed_on=today, cause=cause)
    return (path, new) if _write_cache(path, new) else None


def in_plugin(cli: Path, env: Mapping[str, str]) -> bool:
    """Tells whether a CLI runs from an installed Claude Code plugin.

    Shared by `init` (launcher choice) and the update notice.

    Plugins are copied to `<plugins root>/cache/<marketplace>/<plugin>/<version>/`;
    the root is `~/.claude/plugins` unless `CLAUDE_CODE_PLUGIN_CACHE_DIR` moves
    it (code.claude.com plugins loading reference, read 2026-12-01).
    `CLAUDE_PLUGIN_ROOT` is not set in the Bash tool, so the cache layout
    itself is checked too: the version folder holds a specone manifest.

    Args:
        cli: The resolved `cli/bin/specone` path.
        env: The environment.

    Returns:
        True for a plugin install, False for a checkout or a copy.
    """
    if "/.claude/plugins/" in cli.as_posix():
        return True
    for name in ("CLAUDE_PLUGIN_ROOT", "CLAUDE_CODE_PLUGIN_CACHE_DIR"):
        value = env.get(name)
        if value and cli.is_relative_to(Path(value).resolve()):
            return True
    parents = cli.parents
    if len(parents) < 6 or parents[5].name != "cache" or parents[3].name != "specone":
        return False
    try:
        manifest = json.loads((parents[2] / ".claude-plugin" / "plugin.json").read_bytes())
    except (OSError, ValueError):
        return False
    return isinstance(manifest, dict) and manifest.get("name") == "specone"


def in_checkout(where: Path, root: Path) -> bool:
    """Tells whether specone runs from a copy in the project (UPDATE-NOTICE-AC04).

    The copy keeps the repo layout `<folder>/plugin/cli/src/specone`, which
    `.specone/bin/specone` runs; a venv install has `site-packages/specone`.
    """
    parts = where.parts
    return where.is_relative_to(root) and parts[-4:] == ("plugin", "cli", "src", "specone")


def _launcher_mode(root: Path) -> str | None:
    """The mode of the project's `.specone/bin/specone`, or None (UPDATE-NOTICE-AC04)."""
    from specone.init import LAUNCHER_PATH, MODE_RE  # init imports this module

    try:
        match = MODE_RE.search((root / LAUNCHER_PATH).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return match.group(1).strip('"') if match else None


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
    plugin = in_plugin(where.parent.parent / "bin" / "specone", os.environ)
    mode = _launcher_mode(root)
    if mode == "plugin" if plugin else mode is not None and in_checkout(where, root):
        how = "`.specone/bin/specone upgrade`"
    elif plugin:
        how = (
            "`claude plugin marketplace update specone`, then "
            "`claude plugin update specone@specone` (`--scope project` for a project install), "
            "restart, then `/specone:init` (docs/install.md)"
        )
    else:
        how = "`specone upgrade`"
    return f"specone {latest} is out (you have {current}). Update: {how}"


def check(config: dict[str, Any], root: Path, now: float | None = None) -> dict[str, str] | None:
    """The `update` field of `specone next` (UPDATE-NOTICE-AC03, AC05).

    Args:
        config: The project config.
        root: The project root.
        now: The time of the check (None: the clock).

    Returns:
        `{current, latest, text}` when a higher release is out, the same with
        `check_failed` when checks fail for days, else None.
    """
    if not enabled(config):
        return None
    now = time.time() if now is None else now
    checked = _checked(now)
    if checked is None:
        return None
    path, cache = checked
    if cache.latest is None:
        return _failure(path, cache, _day(now))
    new, running = parse(cache.latest), parse(__version__)
    if new is None or running is None or new <= running:
        return None
    latest = ".".join(map(str, new))
    text = notice_text(latest, __version__, Path(__file__).resolve().parent, root)
    return {"current": __version__, "latest": latest, "text": text}


def _failure(path: Path, cache: _Cache, today: datetime.date) -> dict[str, str] | None:
    """The line for repeated failures, on one day a week (UPDATE-NOTICE-AC05)."""
    if cache.cause is None or cache.failed_days < FAILED_DAYS:
        return None
    if cache.shown_on != today:
        if cache.shown_on is not None and (today - cache.shown_on).days < QUIET_DAYS:
            return None
        if not _write_cache(path, replace(cache, shown_on=today)):
            return None
    text = (
        f"specone could not check for updates ({CAUSES[cache.cause]}). Fix it: "
        "https://visieai.github.io/specone/install/#update-check-fails "
        "or turn it off: SPECONE_NO_UPDATE_CHECK=1"
    )
    # `latest` stays a required string: no newer release is known.
    return {
        "current": __version__,
        "latest": __version__,
        "text": text,
        "check_failed": cache.cause,
    }
