"""`specone owner`: the owner's own steps, with their words on stdin (spec: OWNER-COMMANDS).

The plugin skills `/specone:approve`, `/specone:waive` and `/specone:accept`
pass the owner's words through a quoted heredoc, so no shell reads them. This
module splits them on whitespace, checks them, and runs the matching CLI
command (`specone approve`, `specone findings waive|accept`) through its own
parser and run function, then adds the next step as `specone next` gives it.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from typing import cast

from specone.command import Result, Subparsers, UsageError, add_command
from specone.project import Project

USAGES = {
    "approve": "/specone:approve [<ID>] [--pr <N>]",
    "waive": "/specone:waive <ID> <finding> <reason>",
    "accept": "/specone:accept <ID> <finding>...",
}
# A placeholder left in the words, such as `<reason>` or `<their reason>`.
_PLACEHOLDER_RE = re.compile(r"<[^<>\s][^<>]*>")
_WAIVE_RE = re.compile(r"\s*(\S+)\s+(\S+)(?:\s+(.*))?", re.DOTALL)


def register(subparsers: Subparsers) -> None:
    """Registers `specone owner approve|waive|accept` (words on stdin).

    Args:
        subparsers: The top-level subparsers object.
    """
    parser = add_command(
        subparsers,
        "owner",
        "run an owner step with the words on stdin (the /specone:approve, "
        "/specone:waive and /specone:accept skills; human-only)",
    )
    parser.add_argument("action", metavar="ACTION", help="approve, waive or accept")
    parser.set_defaults(run=run)


def _bad(action: str, problem: str) -> UsageError:
    """A usage error that shows the slash command's usage (AC01)."""
    return UsageError(f"{problem}; usage: {USAGES[action]}")


def _plain(action: str, word: str, what: str) -> str:
    """Checks one ID or finding word: no option, no placeholder."""
    if word.startswith("-"):
        raise _bad(action, f"unknown option {word!r}")
    if _PLACEHOLDER_RE.search(word):
        raise _bad(action, f"replace the placeholder {word!r} with the {what}")
    return word


def approve_argv(words: str) -> list[str]:
    """Builds `specone approve [<ID>] [--pr <N>]` from the owner's words."""
    spec_id: str | None = None
    pr: str | None = None
    tokens = words.split()
    index = 0
    while index < len(tokens):
        word = tokens[index]
        if word == "--pr" and pr is None:
            if index + 1 >= len(tokens):
                raise _bad("approve", "--pr needs a pull request number")
            pr = tokens[index + 1]
            index += 2
            continue
        if spec_id is not None:
            raise _bad("approve", f"one spec ID only, not also {word!r}")
        spec_id = _plain("approve", word, "spec ID")
        index += 1
    argv = ["approve"] + ([spec_id] if spec_id else [])
    return argv + ([f"--pr={pr}"] if pr is not None else [])


def waive_argv(words: str) -> list[str]:
    """Builds `specone findings waive <ID> <finding> --reason <reason>`.

    The reason is the rest of the words exactly as typed; its line breaks
    (with the spaces around them) become one space.
    """
    match = _WAIVE_RE.fullmatch(words)
    if match is None:
        raise _bad("waive", "the spec ID, the finding and a reason are needed")
    spec_id = _plain("waive", match.group(1), "spec ID")
    finding = _plain("waive", match.group(2), "finding ID")
    reason = " ".join(line.strip() for line in (match.group(3) or "").splitlines() if line.strip())
    if not reason:
        raise _bad("waive", "the reason must not be empty")
    if reason.startswith("-"):
        raise _bad("waive", f"unknown option {reason.split()[0]!r}")
    if found := _PLACEHOLDER_RE.search(reason):
        raise _bad("waive", f"replace the placeholder {found.group(0)!r} with your reason")
    return ["findings", "waive", spec_id, finding, f"--reason={reason}"]


def accept_argv(words: str) -> list[str]:
    """Builds `specone findings accept <ID> <finding>...`."""
    tokens = words.split()
    if len(tokens) < 2:
        raise _bad("accept", "the spec ID and at least one finding are needed")
    spec_id = _plain("accept", tokens[0], "spec ID")
    return ["findings", "accept", spec_id] + [_plain("accept", t, "finding ID") for t in tokens[1:]]


BUILDERS: dict[str, Callable[[str], list[str]]] = {
    "approve": approve_argv,
    "waive": waive_argv,
    "accept": accept_argv,
}


def _parse(action: str, argv: list[str]) -> argparse.Namespace:
    """Parses argv with the CLI command's own parser, so its checks and defaults apply."""
    from specone import approve, findings  # the commands' own register functions
    from specone.cli import _Parser

    parser = _Parser(prog="specone")
    subparsers = cast(Subparsers, parser.add_subparsers(dest="command", parser_class=_Parser))
    approve.register(subparsers)
    findings.register(subparsers)
    try:
        return parser.parse_args(argv)
    except UsageError as err:
        raise _bad(action, str(err)) from err


def run(args: argparse.Namespace, project: Project) -> Result:
    """Runs `specone owner <action>` (OWNER-COMMANDS-AC01).

    Args:
        args: The parsed arguments.
        project: The project.

    Returns:
        The CLI command's result; on success its text is followed by the next step.

    Raises:
        UsageError: For an unknown action or words the slash command does not take.
    """
    action = args.action
    if action not in BUILDERS:
        usages = "; ".join(USAGES.values())
        raise UsageError(f"unknown owner action {action!r}; usage: {usages}")
    inner = _parse(action, BUILDERS[action](sys.stdin.read()))
    result: Result = inner.run(inner, project)
    if result.exit_code != 0:
        return result
    from specone.context import run_next

    step = run_next(argparse.Namespace(id=None), project)
    return Result(result.schema, result.data, result.exit_code, f"{result.text}\n{step.text}")
