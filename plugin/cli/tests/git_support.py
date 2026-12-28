"""Git helpers for tests that need real repositories (INSTALL-ANY-TOOL-AC01).

Every git command runs in a temporary folder with a throwaway identity, no
global or system config, and `protocol.file.allow=always` so local
submodules work. Nothing here touches the specone repository itself.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from tests.support import script_argv

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]


def git_env(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """Builds an environment for git and specone subprocesses.

    Args:
        extra: Variables to add or replace.

    Returns:
        A copy of `os.environ` with a throwaway git identity, no global or
        system git config, and no specone or plugin variables.
    """
    drop = {"SPECONE_CLI", "CLAUDE_PLUGIN_ROOT", "CLAUDE_CONFIG_DIR", "PYTHONPATH"}
    env = {k: v for k, v in os.environ.items() if k not in drop and not k.startswith("GIT_")}
    env.update(
        {
            "GIT_AUTHOR_NAME": "specone test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "specone test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            # TEST-CLEANUP-AC01: no background gc, maintenance or file-system
            # monitor writing into a temp `.git` while a test removes it.
            "GIT_CONFIG_COUNT": "5",
            "GIT_CONFIG_KEY_0": "protocol.file.allow",
            "GIT_CONFIG_VALUE_0": "always",
            "GIT_CONFIG_KEY_1": "init.defaultBranch",
            "GIT_CONFIG_VALUE_1": "main",
            "GIT_CONFIG_KEY_2": "gc.auto",
            "GIT_CONFIG_VALUE_2": "0",
            "GIT_CONFIG_KEY_3": "maintenance.auto",
            "GIT_CONFIG_VALUE_3": "false",
            "GIT_CONFIG_KEY_4": "core.fsmonitor",
            "GIT_CONFIG_VALUE_4": "false",
        }
    )
    env.update(extra or {})
    return env


def git(cwd: Path, *args: str, env: Mapping[str, str] | None = None) -> str:
    """Runs one git command and fails loudly.

    Args:
        cwd: The working folder.
        *args: Arguments after `git`.
        env: The environment; `git_env()` by default.

    Returns:
        Stdout, stripped.

    Raises:
        AssertionError: When git exits non-zero.
    """
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=dict(env) if env is not None else git_env(),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stdout}{proc.stderr}")
    return proc.stdout.strip()


def python_dir(tmp: Path) -> Path:
    """Makes a folder that holds a `python3` link to this Python.

    Args:
        tmp: A temporary folder.

    Returns:
        The folder, to put first on `PATH`.
    """
    folder = tmp / "pybin"
    if not folder.exists():
        folder.mkdir()
        (folder / "python3").symlink_to(sys.executable)
    return folder


def path_env(tmp: Path) -> dict[str, str]:
    """Returns `git_env()` with this Python first on `PATH` as `python3`.

    Args:
        tmp: A temporary folder for the `python3` link.

    Returns:
        The environment.
    """
    env = git_env()
    env["PATH"] = os.pathsep.join([str(python_dir(tmp)), env.get("PATH", "")])
    return env


def tracked_plugin_files(source: Path) -> list[str]:
    """Lists the files git tracks under `plugin/` (CLI-HARDENING-AC10).

    Args:
        source: The specone checkout.

    Returns:
        The POSIX paths relative to `source`, as `git ls-files -z plugin/`
        lists them.
    """
    proc = subprocess.run(
        ["git", "ls-files", "-z", "plugin/"],
        cwd=source,
        env=git_env(),
        capture_output=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"git ls-files failed: {proc.stderr.decode(errors='replace')}")
    return [name for name in proc.stdout.decode("utf-8").split("\0") if name]


def copy_specone(dest: Path, *, with_tests: bool = False, source: Path = REPO) -> Path:
    """Copies the files of a specone checkout that a user of specone needs.

    Only the files git tracks under `plugin/` are copied, with their
    working-tree content; a tracked file missing from the working tree (or
    removed while copying) is skipped, so a concurrent write or an untracked
    file never fails or leaks into the copy (CLI-HARDENING-AC10).

    Args:
        dest: The new folder.
        with_tests: Also copy `plugin/cli/tests` (as a source checkout has).
        source: The specone checkout to copy; this repository by default.

    Returns:
        `dest`, holding `specone`, `LICENSE`, `README.md`,
        `.claude-plugin/marketplace.json` and `plugin/`.
    """
    dest.mkdir(parents=True)
    for name in ("specone", "LICENSE", "README.md"):
        shutil.copy2(source / name, dest / name)
    (dest / ".claude-plugin").mkdir()
    shutil.copy2(source / ".claude-plugin" / "marketplace.json", dest / ".claude-plugin")
    block = source / "scripts" / "blocks" / "secret-files.md"
    if block.is_file():  # SECRET-RULE-ONE-AC03: `make skills` and `make dist` read it
        (dest / "scripts" / "blocks").mkdir(parents=True)
        shutil.copy2(block, dest / "scripts" / "blocks")
    for rel in tracked_plugin_files(source):
        if not with_tests and rel.startswith("plugin/cli/tests/"):
            continue
        src = source / rel
        if not (src.is_symlink() or src.is_file()):
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(src, target, follow_symlinks=False)
        except FileNotFoundError:
            continue
    return dest


def commit_all(repo: Path, message: str) -> str:
    """Stages everything and commits.

    Args:
        repo: The repository.
        message: The commit message.

    Returns:
        The new commit sha.
    """
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def run(
    argv: list[str], cwd: Path, env: Mapping[str, str], *, as_given: bool = False
) -> tuple[int, str]:
    """Runs a command and returns its exit code and combined output.

    Args:
        argv: The command.
        cwd: The working folder.
        env: The environment.
        as_given: Start `argv` exactly as given, not through Python: the
            POSIX tests of a launcher's shell part need the shell to run it.

    Returns:
        The exit code and stdout + stderr.
    """
    proc = subprocess.run(
        list(argv) if as_given else script_argv(argv, cwd),
        cwd=cwd,
        env=dict(env),
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    return proc.returncode, proc.stdout + proc.stderr
