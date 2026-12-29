"""Run the CLI tests on the Python files that `dist` ships (DIST-SIZE-AC06).

`make dist-test` clones the repository into a temporary folder at `HEAD`, puts
the dist form of each shipped Python file there (`dist.python_forms`: no comments
and no docstrings) and runs `scripts/par_tests.py plugin/cli` in the copy. The
working tree, the index and the branches are not touched, and the copy is
removed at the end.

`SKIP` lists the tests that read the text of source files, each with its
reason. In the copy each one is skipped; a listed test that no longer exists
fails the run, so the list cannot go stale.

Exit codes: 0 all tests passed, 1 a test failed or the copy was refused, 2
setup error (not a git repository, git missing).
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dist
from dist_smoke import DROP_ENV  # the variables that point git or the CLI elsewhere

CLI = Path("plugin/cli")
# `module.Class.test` in plugin/cli/tests: why it cannot run on the dist form.
SKIP: dict[str, str] = {
    "test_minor_cleanup.KnowledgeAC12Test.test_MINOR_CLEANUP_AC12_patterns_citation_current": (
        "checks that knowledge files cite the right lines, some of them docstrings"
    ),
    "test_remove_unused.DeadGuardFunctionAC01Test."
    "test_REMOVE_UNUSED_AC01_green_missing_note_docstring_stands_alone": (
        "reads the docstring of a function in the source"
    ),
}


def make_copy(repo: Path, commit: str, copy: Path) -> None:
    """Clones the repository at `commit` and writes the dist form of its Python files.

    Args:
        repo: The repository root.
        commit: The commit to copy.
        copy: The folder to create.

    Raises:
        DistError: When a git step fails or a file has no proven dist form.
    """
    entries = dist.source_entries(repo, commit)
    forms = dist.python_forms(repo, entries, commit)
    dist.git(repo, "clone", "--quiet", "--shared", "--no-checkout", str(repo), str(copy))
    dist.git(copy, "checkout", "--quiet", "--detach", commit)
    dist.git(copy, "remote", "remove", "origin")  # it is the maintainer's repository
    for path, data in forms.items():
        (copy / path).write_bytes(data)


def leave_out(copy: Path, skip: Mapping[str, str]) -> None:
    """Skips the listed tests in the copy, with a line at the end of each test file.

    Args:
        copy: The copy of the repository.
        skip: `module.Class.test` mapped to its reason.

    Raises:
        DistError: When a listed test file is not there.
    """
    for name, reason in skip.items():
        module, case, test = name.rsplit(".", 2)
        path = copy / CLI / "tests" / Path(*module.split(".")).with_suffix(".py")
        if not path.is_file():
            raise dist.DistError(f"SKIP names {name}, but {module} does not exist; remove it")
        with path.open("a", encoding="utf-8") as out:
            out.write(f"\n{case}.{test} = __import__('unittest').skip({reason!r})({case}.{test})\n")


def run(repo: Path) -> int:
    """Makes the copy and runs the CLI tests in it; returns the exit code."""
    commit = dist.head_commit(repo)
    if commit is None:
        raise dist.DistError(f"HEAD has no commit yet. Commit first: {dist.FIRST_COMMIT}")
    with tempfile.TemporaryDirectory(prefix="specone-dist-test-") as tmp:
        copy = Path(tmp).resolve() / "specone"
        make_copy(repo, commit, copy)
        leave_out(copy, SKIP)
        command = [sys.executable, "scripts/par_tests.py", CLI.as_posix()]
        done = subprocess.run(  # noqa: S603 (fixed argv, no shell)
            command, cwd=copy, capture_output=True, text=True, check=False
        )
        print(done.stdout + done.stderr, end="")
    print(
        f"dist-test: {'ok' if done.returncode == 0 else 'FAILED'} at {commit[:12]}, "
        f"{len(SKIP)} tests left out (SKIP in scripts/dist_test.py)"
    )
    return 0 if done.returncode == 0 else 1


def _term(signum: int, frame: object) -> None:
    """Turns TERM into an exit that removes the copy (status 143)."""
    raise SystemExit(128 + signum)


def main(argv: Sequence[str] | None = None) -> int:
    """Runs `make dist-test`.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        0 passed, 1 failed or refused, 2 setup error.
    """
    parser = argparse.ArgumentParser(prog="make dist-test", description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", help="a folder inside the specone repository")
    args = parser.parse_args(argv)
    for name in (
        *DROP_ENV,
        "GIT_COMMON_DIR",
    ):  # git and the tests must use the copy, never this checkout
        os.environ.pop(name, None)
    old = signal.signal(signal.SIGTERM, _term)
    try:
        return run(dist.repo_root(Path(args.repo)))
    except dist.DistError as exc:
        print(f"make dist-test: {exc}", file=sys.stderr)
        return exc.exit_code
    finally:
        signal.signal(signal.SIGTERM, old)


if __name__ == "__main__":
    sys.exit(main())
