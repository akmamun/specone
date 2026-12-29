"""`specone upgrade`: updates specone the way it was installed (UPGRADE-CMD).

Human-only: the guard refuses it for agents. It finds the install type, then
makes a plan of fixed argument lists, then runs them. Whatever it is not sure
about ends in a refusal before anything runs. (`upgrade.py` is another module:
it updates old state files.)
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.metadata
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, cast

from specone import __version__, secrets, update
from specone.command import Result, Subparsers, add_command
from specone.project import Project

SCHEMA = "specone.upgrade/1"
PACKAGE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
FETCH_S = 10
COMMAND_TIMEOUT_S: float = 600
MAX_OUTPUT_BYTES = 1_000_000
SHOWN_CHARS = 4000
DOCS = "https://visieai.github.io/specone/install/#upgrade"

Command = tuple[str, ...]
# No text from the network enters a command unless it is exactly this.
TAG_RE = re.compile(r"v[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}")
REPO_RE = re.compile(
    r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)visieai/specone(?:\.git)?/?",
    re.IGNORECASE,
)
PATH_RE = re.compile(r"[\w.@+][\w.@+/ -]*")
PLAIN_RE = re.compile(r"[\w.@+:/=-]+")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
MARKET: Command = ("claude", "plugin", "marketplace", "update", "specone")
PLUGIN_UPDATE: Command = ("claude", "plugin", "update", "specone@specone")
# docs/install.md "Upgrade": a pinned install moves to `#dist` once.
UNPIN = (
    "claude plugin marketplace remove specone",
    "/plugin install specone --marketplace visieai/specone#dist",
)
# The file each tool keeps in its environment (sources: the design's Stack check).
VENV_TOOLS = {"uv": "uv-receipt.toml", "pipx": "pipx_metadata.json"}


@dataclass(frozen=True)
class Plan:
    """What `specone upgrade` will do.

    Attributes:
        install: `plugin`, `uv`, `pipx`, `submodule` or `unknown`.
        commands: The commands to run, in order.
        left: What the person does afterwards.
        cwd: The folder the commands run in.
        newest: Nothing to upgrade.
        refusal: Why nothing is run, in one line, or None.
        by_hand: The commands to show with a refusal; None shows `commands`.
    """

    install: str
    commands: tuple[Command, ...] = ()
    left: tuple[str, ...] = ()
    cwd: Path = PACKAGE
    newest: bool = False
    refusal: str | None = None
    by_hand: tuple[str, ...] | None = None

    def shown(self) -> list[str]:
        """The commands as a person types them."""
        if self.refusal is not None and self.by_hand is not None:
            return list(self.by_hand)
        return [shown(command) for command in self.commands]


def register(subparsers: Subparsers) -> None:
    """Adds `specone upgrade [--dry-run]`."""
    parser = add_command(
        subparsers,
        "upgrade",
        "update specone to the latest release the way it was installed (human-only)",
        needs_config=False,
    )
    parser.add_argument("--dry-run", action="store_true", help="print the commands; change nothing")
    parser.set_defaults(run=run)


def shown(command: Sequence[str]) -> str:
    """One command line that sh, PowerShell and cmd.exe read the same way."""
    return " ".join(w if PLAIN_RE.fullmatch(w) else f'"{w}"' for w in command)


def run(args: argparse.Namespace, project: Project) -> Result:
    """Runs `specone upgrade` (UPGRADE-CMD-AC01 to AC04).

    Args:
        args: The parsed arguments (`dry_run`).
        project: The project, or the current folder outside one.

    Returns:
        The `specone.upgrade/1` result.
    """
    tag, cause = update.fetch_latest(FETCH_S, FETCH_S)
    latest = tag[1:] if tag is not None and TAG_RE.fullmatch(tag) else None
    plan = make_plan(project, latest)
    if latest is None and plan.refusal is None:
        why = (
            f"GitHub gave no answer ({update.CAUSES.get(cause, update.CAUSES['other'])})"
            if tag is None
            else "the latest release on GitHub is not named vX.Y.Z"
        )
        plan = replace(plan, refusal=why)
    note = None
    if WINDOWS and plan.install in VENV_TOOLS and not plan.newest and plan.refusal is None:
        note = "Windows cannot replace a program while it runs, so run the command yourself"
        if not args.dry_run:
            plan = replace(plan, refusal=note)
    head = [f"install: {plan.install}", f"current: {__version__}", f"latest: {latest or 'unknown'}"]
    commands = plan.shown()

    def result(status: str, reason: str | None, left: Sequence[str], text: list[str]) -> Result:
        data = {
            "install": plan.install,
            "current": __version__,
            "latest": latest,
            "commands": commands,
            "status": status,
            "reason": reason,
            "left": list(left),
        }
        return Result(SCHEMA, data, int(status in ("refused", "failed")), "\n".join(text))

    if plan.refusal is not None:
        by_hand = ["run by hand:", *_lines(commands)] if commands else []
        text = [*head, f"nothing was changed: {plan.refusal}", *by_hand, f"see {DOCS}"]
        return result("refused", plan.refusal, (), text)
    if plan.newest:
        return result("newest", None, (), [f"specone {__version__} is the newest release"])
    head += ["commands:", *_lines(commands)]
    left = ["left to do:", *_lines(plan.left)]
    if args.dry_run:
        extra = [note] if note else []
        return result(
            "dry_run", note, plan.left, [*head, *left, *extra, "dry run: nothing was run"]
        )
    if not getattr(args, "json", False):
        print("\n".join(head), flush=True)
    # A command may replace specone's own files: from here on nothing is imported.
    for index, command in enumerate(plan.commands):
        failure = run_command(command, plan.cwd)
        if failure is not None:
            rest = commands[index + 1 :]
            reason = f"`{commands[index]}` failed: {failure}"
            not_run = ["not run:", *_lines(rest)] if rest else []
            return result("failed", reason, rest, [reason, *not_run])
    return result("upgraded", None, plan.left, ["done", *left])


def _lines(items: Sequence[str]) -> list[str]:
    return [f"  {item}" for item in items]


def run_command(command: Sequence[str], cwd: Path) -> str | None:
    """Runs one command with no shell and no input (UPGRADE-CMD-AC02).

    The output goes to a file, so a process that outlives the command cannot
    hold a pipe open.

    Returns:
        None on success, else the exit code or "timed out" and the masked output.
    """
    program = _found(command[0])
    if program is None:
        return "could not start"
    env = os.environ | {"GIT_TERMINAL_PROMPT": "0"}
    with tempfile.TemporaryFile() as out:
        try:
            process = subprocess.Popen(  # noqa: S603 - fixed arguments, no shell
                [program, *command[1:]],
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
                start_new_session=not WINDOWS,
            )
        except (OSError, ValueError):
            return "could not start"
        try:
            code = process.wait(COMMAND_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            code = None
        finally:  # also when the person stops it with Ctrl-C
            _stop(process)
        if code == 0:
            return None
        out.seek(max(0, out.seek(0, os.SEEK_END) - MAX_OUTPUT_BYTES))
        text = CONTROL_RE.sub("", out.read().decode("utf-8", errors="replace"))
    masked = cast(str, secrets.mask_secret_values(text)).strip()[-SHOWN_CHARS:]
    how = "timed out" if code is None else f"exit code {code}"
    return f"{how}\n{masked}" if masked else how


def _stop(process: subprocess.Popen[bytes]) -> None:
    """Ends a command that still runs, on POSIX with the programs it started."""
    if process.poll() is not None:
        return
    if sys.platform == "win32" or WINDOWS:
        process.kill()
    else:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)
    process.wait()


def _found(name: str) -> str | None:
    """A tool's full path; tools already given by full path stay."""
    return name if os.path.isabs(name) else secrets.find_program(name)


def _missing(name: str, project: Project) -> str | None:
    """Why a tool cannot be used; one inside the project counts as missing (AC03)."""
    path = secrets.find_program(name)
    if path is not None and project.has_config:
        root = project.root.resolve()
        places = (Path(path), Path(path).resolve())
        if any(place.is_relative_to(base) for place in places for base in (root, project.root)):
            path = None
    return None if path is not None else f"`{name}` was not found on PATH outside this project"


def make_plan(project: Project, latest: str | None) -> Plan:
    """Finds the install type and plans the upgrade (UPGRADE-CMD-AC01, AC03).

    Args:
        project: The project, or the current folder outside one.
        latest: The latest version, or None when it is not known.
    """
    newest = _reached(__version__, latest)
    if update.in_plugin(PACKAGE.parent.parent / "bin" / "specone", os.environ):
        return _plugin(project, latest)
    if newest:
        kind = "submodule" if _submodule_folder(project.root) else _venv_tool() or "unknown"
        return Plan(kind, newest=True)
    folder = _submodule_folder(project.root)
    if folder is not None:
        return _submodule(project, folder)
    tool = _venv_tool()
    if tool is not None:
        return _venv(project, tool, latest or "X.Y.Z")
    return Plan("unknown", refusal="how specone was installed is not known", by_hand=())


def _reached(version: object, latest: str | None) -> bool:
    """Whether a version is the latest or higher."""
    have, new = update.parse(version), update.parse(latest)
    return have is not None and new is not None and have >= new


# Claude Code plugin


def _claude_rows(root: Path, *words: str) -> list[dict[str, Any]] | None:
    """The rows of a `claude plugin ... --json` list, or None when unreadable."""
    program = secrets.find_program("claude")
    done = secrets.run_quietly([program, "plugin", *words, "--json"], root) if program else None
    if done is None or done[0] != 0:
        return None
    try:
        rows = json.loads(done[1])
    except (ValueError, RecursionError):
        return None
    good = isinstance(rows, list) and all(isinstance(row, dict) for row in rows)
    return cast("list[dict[str, Any]]", rows) if good else None


def _same_folder(path: object, root: Path) -> bool:
    if not isinstance(path, str) or not os.path.isabs(path):
        return False
    return os.path.normcase(os.path.realpath(path)) == os.path.normcase(os.path.realpath(root))


def _plugin(project: Project, latest: str | None) -> Plan:
    plan = Plan(
        "plugin",
        (MARKET, PLUGIN_UPDATE),
        ("restart Claude Code", "run `/specone:init` once in each project"),
        project.root,
    )
    if why := _missing("claude", project):
        return replace(plan, refusal=why)
    rows = _claude_rows(project.root, "list")
    if rows is None:
        return replace(plan, refusal="the answer of `claude plugin list --json` cannot be read")
    versions: dict[str, object] = {}
    for row in rows:
        scope = row.get("scope")
        here = scope in ("project", "local") and _same_folder(row.get("projectPath"), project.root)
        if row.get("id") == "specone@specone" and (scope == "user" or here):
            versions[str(scope)] = row.get("version")
    if _reached(__version__, latest) and all(_reached(v, latest) for v in versions.values()):
        return replace(plan, newest=True)
    if not versions:
        why = "Claude Code lists no specone install for you or for this project"
        return replace(plan, refusal=why)
    scopes = [scope for scope in ("user", "project", "local") if scope in versions]
    plan = replace(plan, commands=(MARKET, *((*PLUGIN_UPDATE, "--scope", s) for s in scopes)))
    markets = _claude_rows(project.root, "marketplace", "list")
    if markets is None:
        why = "the answer of `claude plugin marketplace list --json` cannot be read"
        return replace(plan, refusal=why)
    found = [row for row in markets if row.get("name") == "specone"]
    source = found[0] if len(found) == 1 else {}
    ours = source.get("source") == "github" and source.get("repo") == "visieai/specone"
    ref = source.get("ref")
    if ours and ref == "dist":
        return plan
    if ours and isinstance(ref, str) and TAG_RE.fullmatch(ref.removeprefix("dist-")):
        why = f"the plugin is pinned to `#{ref}`"
    else:
        why = "the plugin's marketplace is not `visieai/specone#dist`"
    return replace(plan, refusal=why, by_hand=UNPIN)


# uv and pipx


def _venv_tool() -> str | None:
    """The tool whose environment holds the running package, or None."""
    prefix = Path(sys.prefix).resolve()
    if not PACKAGE.is_relative_to(prefix):
        return None
    found = [tool for tool, name in VENV_TOOLS.items() if (prefix / name).is_file()]
    return found[0] if len(found) == 1 else None


def _revision() -> str | None:
    """The git revision the package was installed from; None unless it is ours (PEP 610)."""
    try:
        for dist in importlib.metadata.distributions(name="specone", path=[str(PACKAGE.parent)]):
            data = json.loads(dist.read_text("direct_url.json") or "null")
            if data["subdirectory"] == "plugin/cli" and REPO_RE.fullmatch(data["url"]):
                return str(data["vcs_info"]["requested_revision"])
            return None
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return None
    return None


def _venv(project: Project, tool: str, latest: str) -> Plan:
    source = f"git+https://github.com/visieai/specone.git@v{latest}#subdirectory=plugin/cli"
    words = ("uv", "tool") if tool == "uv" else ("pipx",)
    plan = Plan(
        tool,
        ((*words, "install", "--force", source),),
        ("run `specone init` once in each project",),
        # Not the project: its own uv or Python settings must not apply.
        Path.home(),
    )
    revision = _revision()
    if revision == "dist":
        plan = replace(plan, commands=((*words, "upgrade", "specone"),))
    elif revision is None or not TAG_RE.fullmatch(revision):
        why = f"this {tool} install is not from a release tag or `dist` of visieai/specone"
        return replace(plan, refusal=why)
    return replace(plan, refusal=_missing(tool, project))


# git submodule


def _submodule_folder(root: Path) -> Path | None:
    """The specone submodule that holds the running package, found as init finds it."""
    from specone.init import submodule_cli

    if not update.in_checkout(PACKAGE, root.resolve()):
        return None
    cli = submodule_cli(root)
    return PACKAGE.parents[3] if cli == PACKAGE.parents[1] / "bin" / "specone" else None


def _git(folder: Path, *args: str) -> str | None:
    """One git read as text, or None when git fails."""
    raw = secrets.git(folder, *args)
    return None if raw is None else raw.decode("utf-8", errors="replace")


def _config(folder: Path, *args: str) -> dict[str, str]:
    """Git config keys and their last value; empty when git fails."""
    text = _git(folder, "config", *args, "--null", "--list") or ""
    return {key: value for key, _, value in (e.partition("\n") for e in text.split("\0")) if key}


def _submodule(project: Project, folder: Path) -> Plan:
    root = project.root.resolve()
    rel = folder.relative_to(root).as_posix()
    if not PATH_RE.fullmatch(rel):
        why = "the submodule's path has characters this command does not handle"
        return Plan("submodule", refusal=why, by_hand=())
    commit = shown(("git", "add", rel)) + ' && git commit -m "chore: update specone"'
    plan = Plan(
        "submodule",
        (("git", "submodule", "update", "--remote", "--", rel),),
        (
            f"check and commit it: `{commit}`",
            "run `.specone/bin/specone init` once in each project",
        ),
        root,
    )
    return replace(plan, refusal=_missing("git", project) or _submodule_problem(root, folder, rel))


def _submodule_problem(root: Path, folder: Path, rel: str) -> str | None:
    """Why the submodule is not updated, or None (UPGRADE-CMD-AC03)."""
    listed = _config(root, "-f", ".gitmodules")
    names = [
        key.removeprefix("submodule.").removesuffix(".path")
        for key, value in listed.items()
        if key.startswith("submodule.") and key.endswith(".path") and value.rstrip("/") == rel
    ]
    top = _git(folder, "rev-parse", "--show-toplevel")
    if len(names) != 1 or top is None or not _same_folder(top.rstrip("\r\n"), folder):
        return f"git does not know {rel} as one submodule"
    # Git reads the clone's own config after .gitmodules, so its values win.
    used = listed | _config(root)
    key = f"submodule.{names[0]}."
    urls = (used.get(f"{key}url", ""), _config(folder).get("remote.origin.url", ""))
    if not all(REPO_RE.fullmatch(url) for url in urls) or used.get(f"{key}branch") != "dist":
        return "the submodule does not follow the `dist` branch of visieai/specone"
    if used.get(f"{key}update", "checkout") != "checkout":
        return f"git's setting `{key}update` changes how the submodule is updated"
    status = _git(folder, "status", "--porcelain", "--untracked-files=normal")
    if status is None or status.strip():
        return "the submodule has changed or untracked files"
    head = _git(folder, "rev-parse", "HEAD")
    row = _git(root, "ls-files", "-s", "-z", "--", rel)
    if not head or row is None or row.split("\t")[0] != f"160000 {head.strip()} 0":
        return "the submodule is at another commit than the one the project records"
    return None
