#!/usr/bin/env python3
"""Tells CI whether a pull request changes code or only docs (CI-HYGIENE).

Reads EVENT, BASE and HEAD from the environment, runs
`git diff --name-status BASE...HEAD` and appends `code=true` or `code=false`
to `$GITHUB_OUTPUT` (or prints it when that is unset).

`code=false` only for a `pull_request` whose changed paths are all docs
(CI-HYGIENE-AC01). Any other event, or any git error, gives `code=true`
(CI-HYGIENE-AC03), so CI fails toward running everything.

Usage:
    EVENT=pull_request BASE=<sha> HEAD=<sha> python3 scripts/ci_changes.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterable


def is_docs(path: str) -> bool:
    """True when a path is docs: under docs/, or a lower-case .md outside code folders.

    evals/ is code: its Markdown feeds the mass fixtures and the eval seeds (CI-DEDUP-AC02).
    """
    if path.startswith("docs/"):
        return True
    return path.endswith(".md") and not path.startswith(("plugin/", "review/src/", "evals/"))


def code_changed(paths: Iterable[str]) -> bool:
    """True unless the list is non-empty and every path is docs (CI-HYGIENE-AC01)."""
    items = list(paths)
    return not items or not all(is_docs(p) for p in items)


def paths_from_name_status(text: str) -> list[str]:
    """Returns every path of `git diff --name-status` output, both sides of a rename or copy."""
    paths: list[str] = []
    for line in text.splitlines():
        fields = line.split("\t")
        paths.extend(f for f in fields[1:] if f)
    return paths


def report_git_error(reason: str) -> None:
    """Writes one stderr line saying git could not read the changed paths (CI-HYGIENE-AC03)."""
    reason = " ".join(reason.split())
    print(f"ci_changes: git could not read the changed paths: {reason}", file=sys.stderr)


def changed_paths(base: str, head: str) -> list[str] | None:
    """Returns the paths changed from BASE to HEAD, or None when git cannot read them."""
    if not base or not head or base.startswith("-"):
        return None
    try:
        proc = subprocess.run(  # noqa: S603 (argv list, no shell)
            ["git", "diff", "--name-status", f"{base}...{head}", "--"],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        report_git_error(str(exc))
        return None
    if proc.returncode != 0:
        lines = proc.stderr.strip().splitlines()
        report_git_error(lines[0] if lines else f"exit {proc.returncode}")
        return None
    return paths_from_name_status(proc.stdout)


def decide(event: str, base: str, head: str) -> bool:
    """Returns the `code` output: True outside a readable pull request (CI-HYGIENE-AC03)."""
    if event != "pull_request":
        return True
    paths = changed_paths(base, head)
    if paths is None:
        return True
    return code_changed(paths)


def main() -> int:
    """Writes the `code` output for CI; always exits 0."""
    code = decide(
        os.environ.get("EVENT", ""), os.environ.get("BASE", ""), os.environ.get("HEAD", "")
    )
    line = f"code={'true' if code else 'false'}\n"
    output = os.environ.get("GITHUB_OUTPUT", "")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(line)
    else:
        print(line, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
