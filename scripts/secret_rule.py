"""One source for the secret-file list in agents and skills (SECRET-RULE-ONE).

`scripts/blocks/secret-files.md` holds the list text, from `` `.env`, `.env.*`, ``
through the setting phrase "the `[secrets] files` entries in
`.specone/config.toml`". `make skills` (`dist.py skills`) writes it into every
target file: each `plugin/agents/*.md` and each `plugin/skills/*/SKILL.md`
that is not owner-only. `dist.py skills --check` and `make dist` refuse a
target whose list differs. The list is found by its first and last words; the
words around it stay as each file wrote them, and every list line after the
first takes the indent of that file's second list line.

Everything here works on a `{repo path: bytes}` map, so the same code checks
the working tree and a commit's blobs. Standard library only.
"""

from __future__ import annotations

import posixpath
from collections.abc import Mapping
from dataclasses import dataclass, field

from specone.tools import owner_only_text

SOURCE = "scripts/blocks/secret-files.md"
START = "`.env`, `.env.*`,"
END = "the `[secrets] files` entries in `.specone/config.toml`"
AGENTS_DIR = "plugin/agents"
SKILLS_DIR = "plugin/skills"


class RuleError(ValueError):
    """A file whose list cannot be read as expected; the message is the reason."""


@dataclass
class Sync:
    """What writing the source list into every target would do.

    Attributes:
        new: Target path to its new bytes, only for targets that change.
        drifted: Sorted target paths whose list differs from the source.
        errors: `path: reason` lines; any error means nothing may be written.
    """

    new: dict[str, bytes] = field(default_factory=dict)
    drifted: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _text(data: bytes) -> str:
    """Decodes UTF-8 or raises `RuleError`."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuleError("is not valid UTF-8") from exc


def source_lines(data: bytes | None) -> list[str]:
    """Reads the list lines of the source file.

    Args:
        data: The source file's bytes, or None when it is missing.

    Returns:
        The list lines, without indent changes and without the final newline.

    Raises:
        RuleError: When the file is missing, empty, not UTF-8, holds `START`
            more than once, or does not start with `START` and end with `END`
            (one final newline allowed).
    """
    if data is None:
        raise RuleError("is missing")
    text = _text(data).removesuffix("\n")
    if not text.strip():
        raise RuleError("is empty")
    if text.count(START) > 1:
        raise RuleError(f"has the list start {START} more than once")
    if not text.startswith(START) or not text.endswith(END) or text.count(END) != 1:
        raise RuleError(f"must start with {START} and end with {END}")
    return text.split("\n")


def target_paths(files: Mapping[str, bytes]) -> list[str]:
    """Lists the target files: every agent and every skill that is not owner-only.

    Args:
        files: Repo-relative paths mapped to bytes.

    Returns:
        Sorted paths. An owner-only skill (`disable-model-invocation: true`,
        OWNER-COMMANDS-AC02) holds no list and is left out; a skill that is not
        valid UTF-8 stays in, so the sync reports it.
    """
    found: list[str] = []
    for path, data in files.items():
        folder, name = posixpath.split(path)
        if folder == AGENTS_DIR and name.endswith(".md"):
            found.append(path)
        elif name == "SKILL.md" and posixpath.dirname(folder) == SKILLS_DIR:
            try:
                owner = owner_only_text(data.decode("utf-8"))
            except UnicodeDecodeError:
                owner = False
            if not owner:
                found.append(path)
    return sorted(found)


def rewrite(text: str, lines: list[str]) -> str:
    """Puts the source list in place of a file's list.

    Args:
        text: The target file's text.
        lines: The source list lines.

    Returns:
        The text with the list from `START` to the first `END` after it
        replaced; every line after the first gets the indent of the old
        list's second line.

    Raises:
        RuleError: With no list, with `START` more than once, with no `END`
            after `START`, or with the list on one line.
    """
    count = text.count(START)
    if count == 0:
        raise RuleError("has no secret-file list")
    if count > 1:
        raise RuleError(f"has the list start {START} more than once")
    start = text.index(START)
    stop = text.find(END, start)
    if stop < 0:
        raise RuleError(f"has the list start but no end ({END}) after it")
    stop += len(END)
    old = text[start:stop].split("\n")
    if len(old) < 2:
        raise RuleError("has the list on one line (no second line to take the indent from)")
    indent = old[1][: len(old[1]) - len(old[1].lstrip(" \t"))]
    new = "\n".join([lines[0], *(indent + line for line in lines[1:])])
    return text[:start] + new + text[stop:]


def sync(files: Mapping[str, bytes]) -> Sync:
    """Works out the new bytes of every target from the source file.

    Args:
        files: Repo-relative paths mapped to bytes: the source file (when it
            exists) and the files under `plugin/agents/` and `plugin/skills/`.

    Returns:
        The changes, the drifted targets and the errors. With a source error,
        no target is read.
    """
    result = Sync()
    try:
        lines = source_lines(files.get(SOURCE))
    except RuleError as exc:
        result.errors.append(f"{SOURCE}: {exc}")
        return result
    for path in target_paths(files):
        data = files[path]
        try:
            new = rewrite(_text(data), lines).encode("utf-8")
        except RuleError as exc:
            result.errors.append(f"{path}: {exc}")
            continue
        if new != data:
            result.new[path] = new
            result.drifted.append(path)
    return result
