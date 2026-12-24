#!/usr/bin/env python3
"""Fresh-install check: runs every documented install path once.

Spec: INSTALL-DIST (AC06).

`make install-check` (maintainer, before each release; uses `claude` and the
network) runs each path below with an empty `HOME` in its own temporary
folder, never the real one, and prints one row per path:

1. the install line, `claude plugin install specone --marketplace visieai/specone#dist`;
2. the upgrade line (`claude plugin marketplace update specone`, then
   `claude plugin update specone@specone`); on a fresh HOME it is a no-op, so
   its row only says the commands run;
3. the project install (`--scope project`) plus a teammate install, each with
   its own HOME, in one fresh git repository;
4. the CLI install from the documented git URL
   (`git+https://github.com/visieai/specone.git@v<version>#subdirectory=plugin/cli`)
   with pip in a temporary virtual environment;
5. `specone init` (this checkout's CLI) in a fresh git repository;
6. the source switch: a marketplace added from `visieai/specone#dist-v<version>`,
   then the `#dist` install line is refused with "source doesn't match" (a pass
   for that step), then `claude plugin marketplace remove specone` and the
   `#dist` install succeeds;
7. the Remove commands: `claude plugin uninstall specone@specone`, then
   `claude plugin marketplace remove specone`;
8. the team two-command form in a fresh git repository
   (`claude plugin marketplace add visieai/specone#dist --scope project`, then
   `claude plugin install specone@specone --scope project`); it passes only
   when the repository's `.claude/settings.json` then holds
   `extraKnownMarketplaces` and `enabledPlugins` `specone@specone`.

A row holds `pass`, `FAIL <last output line>` or `skipped (<reason>)` when
`claude` or the network is missing. Not covered: Windows, and the uv and pipx
installs (pip from the same git URL stands in for them).

The child environment is built from an allowlist (PATH, locale, terminal,
temporary folder, certificate and proxy variables) plus HOME, so no inherited
`CLAUDE_*`, `XDG_*`, `PIP_*`, `GIT_*` or `PYTHON*` variable points a command
into the real `~/.claude` or HOME. The check refuses to run when the temporary
folder lies under the real HOME. Each command has a time limit.

Usage:
    python3 scripts/install_check.py

Exit codes: 0 no path failed (skipped paths do not fail), 1 a path failed,
2 the temporary folder lies under the real HOME (nothing ran).
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CLI_SRC = REPO / "plugin" / "cli" / "src"
CLAUDE = "claude"
SOURCE = "visieai/specone"
INSTALL = [CLAUDE, "plugin", "install", "specone", "--marketplace", f"{SOURCE}#dist"]
REFUSAL = "source doesn't match"
TIME_LIMIT = 10 * 60
NETWORK_HOST = "github.com"
NETWORK_TIMEOUT = 5.0
NOT_COVERED = "Not covered: Windows, uv and pipx (pip from the git URL stands in)."
# Inherited variables a child keeps; everything else (CLAUDE_*, XDG_*, PIP_*,
# GIT_*, PYTHON*, ...) is dropped so nothing points into the real HOME.
KEEP_ENV = frozenset(
    {
        "PATH",
        "LANG",
        "TERM",
        "TMPDIR",
        "SYSTEMROOT",
        "COMSPEC",
        "SSL_CERT_FILE",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "no_proxy",
    }
)


class PathError(Exception):
    """A step of a path failed; the message is the row's detail."""


def version() -> str:
    """The CLI's `__version__`, read from its source file."""
    text = (CLI_SRC / "specone" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.M)
    if not found:
        raise SystemExit("cannot read __version__")
    return found.group(1)


def run(argv: list[str], env: dict[str, str], cwd: str | Path) -> tuple[int, str]:
    """Runs one command with a time limit; returns its exit code and combined output."""
    try:
        done = subprocess.run(  # noqa: S603 (argv built here, no shell)
            argv,
            env=env,
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=TIME_LIMIT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {TIME_LIMIT}s"
    except OSError as error:
        return 127, str(error)
    return done.returncode, done.stdout or ""


def have_claude() -> bool:
    """True when `claude` is on PATH."""
    return shutil.which(CLAUDE) is not None


def have_network() -> bool:
    """True when github.com answers on port 443 within a short timeout."""
    try:
        with socket.create_connection((NETWORK_HOST, 443), timeout=NETWORK_TIMEOUT):
            return True
    except OSError:
        return False


def under_home(path: str | Path) -> bool:
    """True when `path` is the real HOME or lies under it."""
    home = Path.home().resolve()
    target = Path(path).resolve()
    return target == home or home in target.parents


def last_line(output: str) -> str:
    """The last non-empty output line, or a placeholder."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[-1] if lines else "(no output)"


class Box:
    """One path's temporary folder: fresh empty HOMEs and fresh git repositories."""

    def __init__(self, root: Path) -> None:
        """Uses `root` (an empty temporary folder) for this path."""
        self.root = root
        self.count = 0

    def folder(self, name: str) -> Path:
        """A new empty folder under the root."""
        self.count += 1
        path = self.root / f"{name}-{self.count}"
        path.mkdir()
        return path

    def env(self, home: Path) -> dict[str, str]:
        """The allowlisted part of this process's environment with HOME set to `home`."""
        env = {
            key: value
            for key, value in os.environ.items()
            if key in KEEP_ENV or key.startswith("LC_")
        }
        env["HOME"] = str(home)
        env["SPECONE_NO_UPDATE_CHECK"] = "1"
        return env

    def step(
        self, argv: list[str], home: Path, cwd: Path, extra: dict[str, str] | None = None
    ) -> str:
        """Runs one command; raises PathError with its last output line when it exits non-zero."""
        code, output = run(argv, {**self.env(home), **(extra or {})}, cwd)
        if code != 0:
            raise PathError(last_line(output))
        return output

    def repo(self, home: Path) -> Path:
        """A fresh git repository."""
        path = self.folder("repo")
        self.step(["git", "init", "-q", str(path)], home, path)
        return path


def path_install(box: Box) -> None:
    """The documented install line."""
    home = box.folder("home")
    box.step(INSTALL, home, home)


def path_upgrade(box: Box) -> None:
    """The upgrade line after an install (a no-op on a fresh HOME)."""
    home = box.folder("home")
    box.step(INSTALL, home, home)
    box.step([CLAUDE, "plugin", "marketplace", "update", "specone"], home, home)
    box.step([CLAUDE, "plugin", "update", "specone@specone"], home, home)


def path_project(box: Box) -> None:
    """The project install, then a teammate's install in the same repository."""
    home = box.folder("home")
    repo = box.repo(home)
    box.step([*INSTALL, "--scope", "project"], home, repo)
    teammate = box.folder("home-teammate")
    box.step([*INSTALL, "--scope", "project"], teammate, repo)


def path_cli(box: Box) -> None:
    """The CLI from the documented git URL, with pip in a temporary venv."""
    home = box.folder("home")
    venv = box.root / "venv"
    box.step([sys.executable, "-m", "venv", str(venv)], home, box.root)
    url = f"git+https://github.com/{SOURCE}.git@v{version()}#subdirectory=plugin/cli"
    box.step([str(venv / "bin" / "python"), "-m", "pip", "install", "-q", url], home, box.root)


def path_init(box: Box) -> None:
    """`specone init` (this checkout's CLI) in a fresh git repository."""
    home = box.folder("home")
    repo = box.repo(home)
    argv = [sys.executable, "-m", "specone", "init", "--no-audit-schedule", "--no-pr-check"]
    box.step(argv, home, repo, {"PYTHONPATH": str(CLI_SRC)})


def path_switch(box: Box) -> None:
    """A `#dist-v` marketplace, the refused `#dist` line, remove, then `#dist` installs."""
    home = box.folder("home")
    box.step([CLAUDE, "plugin", "marketplace", "add", f"{SOURCE}#dist-v{version()}"], home, home)
    code, output = run(INSTALL, box.env(home), home)
    if code == 0 or REFUSAL not in output:
        raise PathError(f"want {REFUSAL!r}, got: {last_line(output)}")
    box.step([CLAUDE, "plugin", "marketplace", "remove", "specone"], home, home)
    box.step(INSTALL, home, home)


def path_remove(box: Box) -> None:
    """The Remove commands after an install."""
    home = box.folder("home")
    box.step(INSTALL, home, home)
    box.step([CLAUDE, "plugin", "uninstall", "specone@specone"], home, home)
    box.step([CLAUDE, "plugin", "marketplace", "remove", "specone"], home, home)


def path_team(box: Box) -> None:
    """The team two-command form; the repository's settings must then hold both keys."""
    home = box.folder("home")
    repo = box.repo(home)
    add = [CLAUDE, "plugin", "marketplace", "add", f"{SOURCE}#dist", "--scope", "project"]
    box.step(add, home, repo)
    box.step([CLAUDE, "plugin", "install", "specone@specone", "--scope", "project"], home, repo)
    settings = repo / ".claude" / "settings.json"
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise PathError(".claude/settings.json missing or not JSON") from None
    source = data.get("extraKnownMarketplaces", {}).get("specone", {}).get("source", {})
    if source != {"source": "github", "repo": SOURCE, "ref": "dist"}:
        raise PathError(f"extraKnownMarketplaces.specone source is {source!r}")
    if not data.get("enabledPlugins", {}).get("specone@specone"):
        raise PathError("enabledPlugins has no specone@specone")


# (label, function, needs claude, needs the network)
PATHS: list[tuple[str, Callable[[Box], None], bool, bool]] = [
    ("install line (#dist)", path_install, True, True),
    ("upgrade line (commands run)", path_upgrade, True, True),
    ("project install + teammate", path_project, True, True),
    ("CLI from the git URL (pip, venv)", path_cli, False, True),
    ("specone init in a git repo", path_init, False, False),
    ("source switch from #dist-v", path_switch, True, True),
    ("remove commands", path_remove, True, True),
    ("team two-command form", path_team, True, True),
]


def check(func: Callable[[Box], None]) -> str:
    """Runs one path in its own temporary folder; returns its result cell."""
    with tempfile.TemporaryDirectory(prefix="specone-install-check-") as root:
        if under_home(root):
            return f"FAIL temporary folder {root} lies under the real HOME"
        try:
            func(Box(Path(root)))
        except PathError as failure:
            return f"FAIL {failure}"
    return "pass"


def main(argv: Sequence[str] | None = None) -> int:
    """Runs every path and prints one row each; 1 when a path failed."""
    del argv  # no options
    temp = tempfile.gettempdir()
    if under_home(temp):
        print(
            f"refusing to run: the temporary folder {temp} lies under the real home "
            f"{Path.home()}; set TMPDIR to a folder outside HOME",
            file=sys.stderr,
        )
        return 2
    claude = have_claude()
    network = have_network()
    failed = False
    print(NOT_COVERED)
    for label, func, needs_claude, needs_network in PATHS:
        if needs_network and not network:
            cell = f"skipped (no network: {NETWORK_HOST} unreachable)"
        elif needs_claude and not claude:
            cell = "skipped (claude not found on PATH)"
        else:
            cell = check(func)
        failed = failed or cell.startswith("FAIL")
        print(f"{label:<34} {cell}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
