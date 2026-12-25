"""Copies the pre-commit hook into the git hooks folder (AGENT-LOOP-AC04).

`make setup` runs it from the repository root. It copies
`scripts/hooks/pre-commit` to `pre-commit` in the folder
`git rev-parse --git-path hooks` prints and makes it executable. The copy is
a snapshot: a later change to the tracked hook runs only after the developer
runs `make setup` again, so a checkout never changes what runs on commit.

- `core.hooksPath` is `scripts/hooks` (an older setup): it is unset first.
- `core.hooksPath` is another value: nothing is copied; prints
  `core.hooksPath is <value>; not changed`.
- The folder already has a `pre-commit` without `AGENT-LOOP-AC04` in its
  first two lines (not a copy of this hook): it is kept; prints
  `<path> exists; not changed`.

Standard library only.
"""

from __future__ import annotations

import shutil
import stat
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "hooks" / "pre-commit"
OLD_HOOKS_PATH = "scripts/hooks"
MARKER = "AGENT-LOOP-AC04"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Runs one git command in the current folder."""
    return subprocess.run(  # noqa: S603 (fixed git arguments, no shell)
        ["git", *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
    )


def is_our_copy(path: Path) -> bool:
    """Tells whether an existing hook is a copy of this hook (marker in its first two lines)."""
    try:
        head = path.read_text(encoding="utf-8", errors="replace").splitlines()[:2]
    except OSError:
        return False
    return any(MARKER in line for line in head)


def main() -> int:
    """Installs the hook; returns 0, or 1 when git or the copy fails."""
    hooks_path = git("config", "--get", "core.hooksPath").stdout.strip()
    if hooks_path == OLD_HOOKS_PATH:
        git("config", "--unset", "core.hooksPath")
    elif hooks_path:
        print(f"core.hooksPath is {hooks_path}; not changed")
        return 0
    found = git("rev-parse", "--git-path", "hooks")
    if found.returncode != 0:
        print(f"install_hook: not a git repository: {found.stderr.strip()}", file=sys.stderr)
        return 1
    target = Path(found.stdout.strip()) / "pre-commit"
    if target.exists() and not is_our_copy(target):
        print(f"{target} exists; not changed")
        return 0
    if target.is_symlink():
        target.unlink()  # a link to the tracked hook would follow every checkout
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, target)
    target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"pre-commit hook installed at {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
