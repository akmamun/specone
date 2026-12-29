"""Build the slim `dist` branch of specone (D0029, INSTALL-ANY-TOOL-AC01).

Run with `make dist`. The `dist` branch holds only what a project that pulls
specone in as a git submodule needs: the root `specone` launcher, `LICENSE`,
`README.md`, the marketplace file and `plugin/` without the CLI's tests,
design notes and the plugin's developer `plugin/README.md`. Projects add it with
`git submodule add -b dist <url> tools/specone`.

With a commit, the files come from `HEAD` (never the working tree), so the
branch names the exact commit it was built from (`Source-Commit:` trailer).
The branch is written with git plumbing and a temporary index: the working
tree, the user's index and `HEAD` are never touched, and nothing is pushed
(publishing is the owner's action). Without a commit, only the preview tree
in `build/dist/` is written and the run is refused with the command to run.

`make skills` (`dist.py skills [--check]`) writes the portable skills
`plugin/cli/src/specone/templates/skills/specone-<skill>/` from `plugin/skills/`
(INSTALL-ANY-TOOL-AC02); `make dist` refuses a commit whose portable skills
are stale. The render comes from `specone.tools`, so run it with the CLI's
`src` folder on `PYTHONPATH` (the Makefile does). Before the render, it writes
the secret-file list of `scripts/blocks/secret-files.md` into every agent and
skill (`secret_rule`, SECRET-RULE-ONE); `--check` and `make dist` refuse a
copy that differs, and an unclear list refuses with no file written.

`make skill-releases` (`dist.py releases [--check]`) writes
`plugin/cli/src/specone/templates/skill-releases.json`: for each portable skill,
the SHA-256 of each file at every earlier release tag (SKILL-UPGRADE-AC01), so
`specone init` can update a copy nobody edited. `make dist` refuses a stale list.

`dist.py notes --version X.Y.Z` prints the `## [X.Y.Z]` section of
`CHANGELOG.md` without its heading: the release workflow uses it as the
GitHub Release notes. A missing or empty section exits 1.

`dist.py check-main --tag vX.Y.Z` exits 0 only when `origin/main` contains
the tag's commit (RELEASE-GUARD-AC01): the release workflow runs it first,
so a tag on a commit that never reached `main` publishes nothing.

The Python files ship without comments and docstrings (`dist_python`,
DIST-SIZE-AC06): about 500 KB that an install never uses. Every statement keeps
its line number, and a file that is not proven to be the same program stops the
build. `make dist-test` (`scripts/dist_test.py`) runs the CLI tests on that form.

`dist.py size` measures the tree `make dist` would build from `HEAD`
(DIST-SIZE-AC01) without moving the branch or writing `build/dist/`, prints
its files and KB against the budget (`DIST_MAX_FILES`, `DIST_MAX_KB`) and the
change since the local `dist-v<prev>` tag, and exits 1 over the budget. It
never fetches.

Exit codes: 0 done, 1 refused or a git step failed, 2 setup error (not a
git repository, git missing).
"""

from __future__ import annotations

import argparse
import ast
import base64
import functools
import hashlib
import io
import json
import math
import os
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tokenize
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from specone.command import SpeconeError
from specone.tools import PREFIX, owner_only, render_portable

sys.path.insert(0, str(Path(__file__).resolve().parent))

import release_check  # reuse: _tag_rule, the one loader of fetch_release_tag.py
import secret_rule  # SECRET-RULE-ONE: the one source of the secret-file list

DIST_BRANCH = "dist"
DIST_REF = f"refs/heads/{DIST_BRANCH}"
OUT_DIR = Path("build/dist")
TRAILER = "Source-Commit:"
ROOT_FILES = frozenset(
    {
        "specone",
        "LICENSE",
        "README.md",
        ".gitattributes",
        ".claude-plugin/marketplace.json",
    }
)
TREE_PREFIX = "plugin/"
DROP_PREFIXES = ("plugin/cli/tests/",)
DROP_FILES = frozenset({"plugin/cli/ARCHITECTURE.md", "plugin/README.md"})
DROP_SEGMENTS = frozenset({"__pycache__", ".ruff_cache", ".mypy_cache"})
DROP_SUFFIXES = (".pyc",)
FIRST_COMMIT = 'git add -A && git commit -m "chore: first commit"'
SKILLS_DIR = "plugin/skills"
PORTABLE_DIR = "plugin/cli/src/specone/templates/skills"
RELEASES_FILE = "plugin/cli/src/specone/templates/skill-releases.json"
# The portable skills ship the agent and template files they name (`references/`).
RENDER_DIRS = (SKILLS_DIR, "plugin/agents", "plugin/templates")
# README files on dist: links to repo files that do not ship become GitHub links
# (DIST-COMPLETE-AC02), and `<!-- dist:skip -->` ... `<!-- /dist:skip -->` blocks
# (maintainer text) are left out.
DIST_MARKDOWN = frozenset({"README.md", "plugin/cli/README.md"})
GITHUB_BLOB = "https://github.com/visieai/specone/blob/main/"
SKIP_START = "<!-- dist:skip -->"
SKIP_END = "<!-- /dist:skip -->"
LINK_RE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
SYMLINK_MODE = "120000"
# The size budget of the dist tree (DIST-SIZE-AC01): files and ceil(bytes / 1024).
DIST_MAX_FILES = 185
DIST_MAX_KB = 2400
OVER_BUDGET = "dist is over its size budget"


class DistError(Exception):
    """A refusal or failed git step, shown as one line.

    Attributes:
        exit_code: 1 for a refusal or failed step, 2 for a setup error.
    """

    def __init__(self, message: str, exit_code: int = 1) -> None:
        """Creates the error.

        Args:
            message: What went wrong, one line.
            exit_code: The process exit code to use.
        """
        super().__init__(message)
        self.exit_code = exit_code


@dataclass(frozen=True)
class Entry:
    """One file of the dist tree.

    Attributes:
        mode: Git file mode: `100644`, `100755` or `120000`.
        path: Repo-relative POSIX path.
        sha: Blob sha from `HEAD`, or None for a working-tree file.
    """

    mode: str
    path: str
    sha: str | None


@dataclass(frozen=True)
class DistResult:
    """What happened to the `dist` branch.

    Attributes:
        action: `created`, `updated` or `unchanged`.
        tip: The branch tip after the run.
    """

    action: Literal["created", "updated", "unchanged"]
    tip: str


def in_dist(path: str) -> bool:
    """Tells whether a repo-relative path belongs in the dist branch.

    Args:
        path: A repo-relative POSIX path.

    Returns:
        True for the allowlisted root files and `plugin/**`, except the
        CLI's tests, its ARCHITECTURE.md and cache files.
    """
    if path in ROOT_FILES:
        return True
    if not path.startswith(TREE_PREFIX) or path in DROP_FILES:
        return False
    if path.startswith(DROP_PREFIXES) or path.endswith(DROP_SUFFIXES):
        return False
    return not DROP_SEGMENTS.intersection(path.split("/"))


def git(
    repo: Path,
    *args: str,
    stdin: bytes | None = None,
    env: Mapping[str, str] | None = None,
) -> bytes:
    """Runs one git command (list arguments, no shell).

    Args:
        repo: The repository.
        *args: Arguments after `git`.
        stdin: Bytes for standard input.
        env: Extra environment variables.

    Returns:
        Raw standard output.

    Raises:
        DistError: When git fails (exit 1) or is not installed (exit 2).
    """
    full_env = {**os.environ, **(env or {})}
    try:
        proc = subprocess.run(  # noqa: S603
            ["git", "-C", str(repo), *args],  # noqa: S607
            input=stdin,
            capture_output=True,
            env=full_env,
            check=True,
        )
    except FileNotFoundError as exc:
        raise DistError("git is not installed or not on PATH", exit_code=2) from exc
    except subprocess.CalledProcessError as exc:
        lines = [ln for ln in exc.stderr.decode("utf-8", "replace").splitlines() if ln.strip()]
        reason = lines[-1].strip() if lines else f"exit {exc.returncode}"
        raise DistError(f"git {args[0]} failed: {reason}") from exc
    return proc.stdout


def text(repo: Path, *args: str) -> str:
    """Runs git and returns its output as stripped text.

    Args:
        repo: The repository.
        *args: Arguments after `git`.

    Returns:
        Standard output, decoded and stripped.
    """
    return git(repo, *args).decode("utf-8").strip()


def repo_root(path: Path) -> Path:
    """Finds the top folder of the git repository that holds a path.

    Args:
        path: Any folder.

    Returns:
        The repository's top folder.

    Raises:
        DistError: With exit code 2 when the path is not in a git repository.
    """
    try:
        return Path(text(path, "rev-parse", "--show-toplevel")).resolve()
    except DistError as exc:
        if exc.exit_code == 2:
            raise
        raise DistError(f"{path} is not a git repository", exit_code=2) from exc


def head_commit(repo: Path) -> str | None:
    """Returns the sha of `HEAD`, or None when there is no commit yet.

    Args:
        repo: The repository.

    Returns:
        The full commit sha, or None.
    """
    try:
        return text(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    except DistError:
        return None


def _worktree_mode(path: Path) -> str | None:
    """Returns the git mode of a working-tree file, or None when it is gone."""
    try:
        info = path.lstat()
    except OSError:
        return None
    if stat.S_ISLNK(info.st_mode):
        return "120000"
    if not stat.S_ISREG(info.st_mode):
        return None
    return "100755" if info.st_mode & stat.S_IXUSR else "100644"


def _ls_tree(repo: Path, *args: str) -> Iterator[tuple[str, str, str, str]]:
    """Lists the records of `git ls-tree -r -z --full-tree`.

    Args:
        repo: The repository.
        *args: The tree-ish and any path filter.

    Yields:
        (mode, kind, sha, path) for each record.
    """
    out = git(repo, "ls-tree", "-r", "-z", "--full-tree", *args)
    for record in out.decode("utf-8").split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        mode, kind, sha = meta.split()
        yield mode, kind, sha, path


def source_entries(repo: Path, commit: str | None) -> list[Entry]:
    """Lists the dist files from `HEAD`, or from the working tree without a commit.

    Args:
        repo: The repository.
        commit: The source commit, or None for a preview from the working tree.

    Returns:
        The entries that pass `in_dist`, sorted by path.

    Raises:
        DistError: When a selected path is a symlink (design: "A symlink in
            the selection is refused").
    """
    entries: list[Entry] = []
    if commit is not None:
        for mode, kind, sha, path in _ls_tree(repo, commit):
            if kind == "blob" and in_dist(path):
                entries.append(Entry(mode, path, sha))
    else:
        out = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        for path in sorted(set(out.decode("utf-8").split("\0"))):
            if not path or not in_dist(path):
                continue
            file_mode = _worktree_mode(repo / path)
            if file_mode is not None:
                entries.append(Entry(file_mode, path, None))
    links = [e.path for e in entries if e.mode == SYMLINK_MODE]
    if links:
        raise DistError(
            f"refusing symlink(s) in the dist selection: {', '.join(links)}; "
            "replace them with files"
        )
    return sorted(entries, key=lambda e: e.path)


def make_tree(repo: Path, entries: Sequence[Entry]) -> str:
    """Writes a git tree object with a temporary index (the user's index is untouched).

    Args:
        repo: The repository.
        entries: Entries with blob shas.

    Returns:
        The tree sha.
    """
    with tempfile.TemporaryDirectory(prefix="specone-dist-") as tmp:
        env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git(repo, "read-tree", "--empty", env=env)
        info = "".join(f"{e.mode} {e.sha}\t{e.path}\0" for e in entries)
        git(repo, "update-index", "-z", "--index-info", stdin=info.encode("utf-8"), env=env)
        return git(repo, "write-tree", env=env).decode("utf-8").strip()


def _clean_out(repo: Path, out: Path) -> Path:
    """Empties the output folder after checking it is inside the repo's `build/`."""
    build = (repo / "build").resolve()
    target = out.resolve()
    if target == build or not target.is_relative_to(build):
        raise DistError(f"refusing to write {out}: the output folder must be inside {build}")
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    return target


def write_tree(
    repo: Path,
    entries: Sequence[Entry],
    out: Path,
    commit: str | None,
    overrides: Mapping[str, bytes] | None = None,
) -> None:
    """Writes the dist files into a folder below `build/`, emptied first.

    Args:
        repo: The repository.
        entries: The dist entries.
        out: The output folder; must be inside `<repo>/build/`.
        commit: The source commit (files come from git), or None (working tree).
        overrides: Working-tree mode only: path to the bytes written instead
            of the file (the dist form of a README or Python file).

    Raises:
        DistError: When `out` is outside `<repo>/build/` or a git step fails.
    """
    target = _clean_out(repo, out)
    if commit is None:
        for entry in entries:
            dest = target / entry.path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / entry.path, dest, follow_symlinks=False)
            if overrides and entry.path in overrides:
                dest.write_bytes(overrides[entry.path])
        return
    if not entries:
        return
    tree = make_tree(repo, entries)
    data = git(repo, "archive", "--format=tar", tree)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        if hasattr(tarfile, "data_filter"):
            archive.extractall(target, filter="data")
        else:  # pragma: no cover - Python 3.11.0 to 3.11.3 only
            names = {e.path for e in entries}
            if any(m.name not in names or m.issym() for m in archive.getmembers() if m.isfile()):
                raise DistError("git archive returned an unexpected file")
            archive.extractall(target)  # noqa: S202 - members checked above


def is_generated(repo: Path, tip: str) -> bool:
    """Tells whether a dist tip was made by this script (has the trailer).

    Args:
        repo: The repository.
        tip: The commit sha.

    Returns:
        True when the message has a `Source-Commit:` line.
    """
    message = text(repo, "log", "-1", "--format=%B", tip)
    return any(line.startswith(TRAILER) for line in message.splitlines())


def source_of(repo: Path, tip: str) -> str | None:
    """Reads the `Source-Commit:` trailer of a dist commit.

    Args:
        repo: The repository.
        tip: The dist commit.

    Returns:
        The source commit sha, or None when the trailer is missing.
    """
    message = text(repo, "log", "-1", "--format=%B", tip)
    for line in message.splitlines():
        if line.startswith(TRAILER):
            return line[len(TRAILER) :].strip() or None
    return None


def branch_name(repo: Path, commit: str) -> str:
    """Names the branch `HEAD` is on, or the short sha when it is detached.

    Args:
        repo: The repository.
        commit: The `HEAD` commit.

    Returns:
        The branch name or the 12-character sha.
    """
    name = text(repo, "rev-parse", "--abbrev-ref", "HEAD")
    return commit[:12] if name in ("", "HEAD") else name


def commit_dist(repo: Path, commit: str, entries: Sequence[Entry]) -> DistResult:
    """Creates or moves the `dist` branch to a commit of the filtered tree.

    Args:
        repo: The repository.
        commit: The source commit (`HEAD`).
        entries: The dist entries from that commit.

    Returns:
        What happened and the new tip.

    Raises:
        DistError: When `dist` exists but was not made by this script, or a git
            step fails.
    """
    tree = make_tree(repo, entries)
    try:
        tip: str | None = text(repo, "rev-parse", "--verify", "--quiet", f"{DIST_REF}^{{commit}}")
    except DistError:
        tip = None
    parents: list[str] = []
    if tip is not None:
        if not is_generated(repo, tip):
            raise DistError(
                f"the {DIST_BRANCH} branch was not made by make dist (no {TRAILER} trailer); "
                "it is generated and never edited by hand (D0029), so it was left as is. "
                f"Rename or delete it, then run make dist again: git branch -m {DIST_BRANCH} "
                f"{DIST_BRANCH}-old"
            )
        if text(repo, "rev-parse", f"{tip}^{{tree}}") == tree:
            return DistResult("unchanged", tip)
        parents = ["-p", tip]
    message = f"dist: build from {branch_name(repo, commit)} {commit[:12]}\n\n{TRAILER} {commit}\n"
    new = text(repo, "commit-tree", tree, *parents, "-m", message)
    git(repo, "update-ref", DIST_REF, new, tip or "")
    return DistResult("updated" if tip else "created", new)


def portable_render(files: Mapping[str, bytes]) -> dict[str, bytes]:
    """Renders the portable skills tree from the plugin's skill files.

    Args:
        files: Repo-relative paths under `RENDER_DIRS` mapped to bytes.

    Returns:
        Repo-relative paths under the portable folder mapped to bytes.

    Raises:
        DistError: When a skill names a missing plugin file.
    """
    wanted: dict[str, bytes] = {}
    with tempfile.TemporaryDirectory(prefix="specone-skills-") as tmp:
        base = Path(tmp)
        for path, data in files.items():
            dest = base / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        skills = base / SKILLS_DIR
        for skill in sorted(p for p in skills.iterdir() if (p / "SKILL.md").is_file()):
            if owner_only(skill / "SKILL.md"):
                continue  # OWNER-COMMANDS-AC02: Claude Code only, no portable copy
            try:
                rendered = render_portable(skill)
            except SpeconeError as exc:
                raise DistError(str(exc)) from exc
            for rel, data in rendered.items():
                wanted[f"{PORTABLE_DIR}/{PREFIX}{skill.name}/{rel}"] = data
    return wanted


def stale_skills(files: Mapping[str, bytes]) -> list[str]:
    """Names the portable skill folders that differ from their render.

    Args:
        files: Repo-relative paths mapped to bytes; only paths under
            `RENDER_DIRS` and the portable folder are read.

    Returns:
        Sorted `specone-<skill>` names that are missing, extra or different.
    """
    source = {p: d for p, d in files.items() if p.startswith(tuple(f"{d}/" for d in RENDER_DIRS))}
    have = {p: d for p, d in files.items() if p.startswith(f"{PORTABLE_DIR}/")}
    want = portable_render(source)
    bad = {p for p in want.keys() | have.keys() if want.get(p) != have.get(p)}
    return sorted({p[len(PORTABLE_DIR) + 1 :].split("/", 1)[0] for p in bad})


def worktree_files(repo: Path, prefixes: Sequence[str]) -> dict[str, bytes]:
    """Reads the working-tree files below some folders, without cache files.

    Args:
        repo: The repository.
        prefixes: Repo-relative folders.

    Returns:
        Repo-relative POSIX path to bytes.

    Raises:
        DistError: When a file below the folders is a symlink; it is never
            followed (its target could be a secret outside the repo).
    """
    files: dict[str, bytes] = {}
    links: list[str] = []
    for prefix in prefixes:
        folder = repo / prefix
        for path in sorted(folder.rglob("*")) if folder.is_dir() else ():
            rel = path.relative_to(repo).as_posix()
            if not in_dist(rel):
                continue
            if path.is_symlink():
                links.append(rel)
            elif path.is_file():
                files[rel] = path.read_bytes()
    if links:
        raise DistError(f"refusing symlink(s): {', '.join(links)}; replace them with files")
    return files


def blob_files(repo: Path, entries: Sequence[Entry], prefixes: Sequence[str]) -> dict[str, bytes]:
    """Reads the committed bytes of the entries below some folders (one git call).

    Args:
        repo: The repository.
        entries: Entries with blob shas.
        prefixes: Repo-relative folders.

    Returns:
        Repo-relative POSIX path to bytes.
    """
    starts = tuple(f"{p}/" if p else "" for p in prefixes)
    chosen = [e for e in entries if e.sha and e.path.startswith(starts)]
    if not chosen:
        return {}
    out = git(repo, "cat-file", "--batch", stdin="".join(f"{e.sha}\n" for e in chosen).encode())
    files: dict[str, bytes] = {}
    pos = 0
    for entry in chosen:
        header_end = out.index(b"\n", pos)
        size = int(out[pos:header_end].split()[2])
        start = header_end + 1
        files[entry.path] = out[start : start + size]
        pos = start + size + 1
    return files


def worktree_source(repo: Path) -> bytes | None:
    """Reads `scripts/blocks/secret-files.md` from the working tree.

    Args:
        repo: The repository root.

    Returns:
        Its bytes, or None when it is missing.

    Raises:
        DistError: When it is a symlink (never followed).
    """
    path = repo / secret_rule.SOURCE
    if path.is_symlink():
        raise DistError(f"refusing symlink(s): {secret_rule.SOURCE}; replace them with files")
    return path.read_bytes() if path.is_file() else None


def commit_source(repo: Path, commit: str) -> bytes | None:
    """Reads `scripts/blocks/secret-files.md` from a commit, or None when it is not there."""
    found = [
        Entry(mode, path, sha)
        for mode, kind, sha, path in _ls_tree(repo, commit, "--", secret_rule.SOURCE)
        if kind == "blob" and mode != SYMLINK_MODE and path == secret_rule.SOURCE
    ]
    return blob_files(repo, found, ["scripts"]).get(secret_rule.SOURCE)


def with_source(files: Mapping[str, bytes], source: bytes | None) -> dict[str, bytes]:
    """Adds the source file's bytes to a file map when it exists."""
    return {**files, secret_rule.SOURCE: source} if source is not None else dict(files)


LIST_DRIFT = f"its secret-file list differs from {secret_rule.SOURCE}"
"""The one problem of these lists that `make skills` fixes."""


def secret_list_problems(files: Mapping[str, bytes]) -> list[str]:
    """Names each target whose secret-file list is unclear or differs from the source.

    Args:
        files: Repo-relative paths mapped to bytes, with the source file.

    Returns:
        One `path: reason` line per problem; empty when every copy is equal.
    """
    result = secret_rule.sync(files)
    return [*result.errors, *(f"{path}: {LIST_DRIFT}" for path in result.drifted)]


def write_skills(repo: Path) -> int:
    """Writes the secret-file lists, then the portable skills folder (`make skills`).

    Every new file is built in memory before the first write (SECRET-RULE-ONE).

    Args:
        repo: The repository root.

    Returns:
        The number of skill folders written.

    Raises:
        DistError: When a secret-file list cannot be written; no file is written.
    """
    files = worktree_files(repo, RENDER_DIRS)
    result = secret_rule.sync(with_source(files, worktree_source(repo)))
    if result.errors:
        raise DistError("; ".join(result.errors) + "; no file was written")
    files.update(result.new)
    want = portable_render(files)
    for path, data in result.new.items():
        _write(repo / path, path, data)
    target = repo / PORTABLE_DIR
    if target.exists():
        shutil.rmtree(target)
    for path, data in want.items():
        dest = repo / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        _write(dest, path, data)
    return len({p.split("/")[len(PORTABLE_DIR.split("/"))] for p in want})


def _write(dest: Path, name: str, data: bytes) -> None:
    """Writes one file; a write error becomes a `DistError` naming it."""
    try:
        dest.write_bytes(data)
    except OSError as exc:
        raise DistError(f"could not write {name}: {exc.strerror or exc}") from exc


def dist_markdown(path: str, data: bytes, shipped: frozenset[str] | set[str]) -> bytes:
    """Returns the dist form of a README: working links, no maintainer blocks.

    Args:
        path: The file's repo-relative path.
        data: Its bytes.
        shipped: Every path on the dist branch.

    Returns:
        The text with `dist:skip` blocks removed and each relative link whose
        file does not ship pointed at GitHub (`GITHUB_BLOB`, anchor kept), or
        replaced by its label when it leaves the repository.
    """
    folder = posixpath.dirname(path)
    kept: list[str] = []
    skipping = False
    for line in data.decode("utf-8").split("\n"):
        if line.strip() == SKIP_START:
            skipping = True
        elif line.strip() == SKIP_END:
            skipping = False
        elif not skipping:
            kept.append(line)

    def fix(match: re.Match[str]) -> str:
        label, link = match.group(1), match.group(2)
        if link.startswith("#") or re.match(r"^[a-z][a-z0-9+.-]*:", link):
            return match.group(0)
        target, hash_, anchor = link.partition("#")
        file = posixpath.normpath(posixpath.join(folder, target))
        if file in shipped:
            return match.group(0)
        if file == ".." or file.startswith("../"):
            return label
        return f"[{label}]({GITHUB_BLOB}{file}{hash_}{anchor})"

    return LINK_RE.sub(fix, "\n".join(kept)).encode("utf-8")


def _docstrings(tree: ast.Module) -> list[ast.Expr]:
    """Returns the docstring statement of each function and class of a module."""
    found: list[ast.Expr] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                found.append(first)
    return found


def _program(data: bytes) -> str:
    """Returns a file's syntax tree with every line number, docstring texts left out."""
    tree = ast.parse(data)
    for doc in _docstrings(tree):
        doc.value = ast.Constant("", lineno=doc.lineno, col_offset=0)
    for node in ast.walk(tree):
        if hasattr(node, "lineno"):
            node.col_offset = node.end_lineno = node.end_col_offset = 0  # type: ignore[attr-defined]
    return ast.dump(tree, include_attributes=True)


def _strip(source: str) -> str:
    """Blanks the comments and the function and class docstrings of a Python text."""
    lines = source.split("\n")  # as Python counts lines, not `splitlines`
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        row, col = token.start
        if token.type == tokenize.COMMENT and not (row == 1 and token.string.startswith("#!")):
            lines[row - 1] = lines[row - 1][:col].rstrip() + lines[row - 1][token.end[1] :]
    for doc in _docstrings(ast.parse(source)):
        first, last = doc.lineno - 1, (doc.end_lineno or doc.lineno) - 1
        # `ast` counts columns in UTF-8 bytes
        before = lines[first].encode()[: doc.col_offset].decode()
        after = lines[last].encode()[doc.end_col_offset :].decode()
        lines[first : last + 1] = [f'{before}"."{after}', *[""] * (last - first)]
    return "\n".join(lines)


@functools.lru_cache(maxsize=256)  # the tests build many times in one process
def dist_python(path: str, data: bytes) -> bytes:
    """Returns the dist form of a Python file: no comments, docstrings `"."` (DIST-SIZE-AC06).

    A `#!` line and the docstring at the top of the file stay. The docstring is
    not empty, because a dataclass with an empty one gets a text of its own.

    Args:
        path: The file's repo-relative path, for the error.
        data: Its bytes.

    Returns:
        The same program, each statement on the same line.

    Raises:
        DistError: When the file cannot be read as Python in UTF-8, or the
            result is not proven to be the same program.
    """
    try:
        new = _strip(data.decode("utf-8")).encode("utf-8")
        same = _program(new) == _program(data)
    except (SyntaxError, ValueError, tokenize.TokenError) as exc:
        reason = " ".join(str(exc).split())
        raise DistError(f"{path} cannot be read as UTF-8 Python: {reason}") from exc
    if not same:
        raise DistError(
            f"{path}: leaving out comments and docstrings would change the program or its line "
            "numbers; put code that follows a docstring on its own line"
        )
    return new


def python_forms(repo: Path, entries: Sequence[Entry], commit: str | None) -> dict[str, bytes]:
    """Builds the dist form of each Python file that changes (DIST-SIZE-AC06)."""
    raw = _read(repo, [e for e in entries if e.path.endswith(".py")], commit)
    forms = {path: dist_python(path, data) for path, data in raw.items()}
    return {path: new for path, new in forms.items() if new != raw[path]}


def _read(repo: Path, entries: Sequence[Entry], commit: str | None) -> dict[str, bytes]:
    """Reads the entries from the commit, or from the working tree without one."""
    if commit is None:
        return {e.path: (repo / e.path).read_bytes() for e in entries}
    return blob_files(repo, entries, [""])


def _readme_overrides(repo: Path, entries: Sequence[Entry], commit: str | None) -> dict[str, bytes]:
    """Builds the dist form of each README that changes."""
    shipped = {e.path for e in entries}
    raw = _read(repo, [e for e in entries if e.path in DIST_MARKDOWN], commit)
    out: dict[str, bytes] = {}
    for path, data in raw.items():
        new = dist_markdown(path, data, shipped)
        if new != data:
            out[path] = new
    return out


def _with_blobs(repo: Path, entries: Sequence[Entry], new: Mapping[str, bytes]) -> list[Entry]:
    """Writes the changed blobs and points their entries at them."""
    result: list[Entry] = []
    for entry in entries:
        if entry.path in new:
            sha = git(repo, "hash-object", "-w", "--stdin", stdin=new[entry.path])
            entry = Entry(entry.mode, entry.path, sha.decode("utf-8").strip())
        result.append(entry)
    return result


def dirty_paths(repo: Path) -> list[str]:
    """Lists uncommitted changes to files that ship on dist (not in the build).

    Args:
        repo: The repository.

    Returns:
        Repo-relative paths, sorted.
    """
    out = git(repo, "status", "--porcelain", "-z", "--untracked-files=all")
    paths = {record[3:] for record in out.decode("utf-8").split("\0") if len(record) > 3}
    return sorted(p for p in paths if in_dist(p))


def _stale_message(names: Sequence[str]) -> str:
    """Builds the refusal for stale portable skills."""
    return (
        f"the portable skills in {PORTABLE_DIR}/ differ from {SKILLS_DIR}/: "
        f"{', '.join(names)}. Run make skills, commit, then run make dist again"
    )


def release_tags(repo: Path) -> list[str]:
    """Lists the earlier release tags: `v*` tags merged into `HEAD`, minus those at `HEAD`.

    Args:
        repo: The repository.

    Returns:
        Tag names in version order.
    """
    merged = text(repo, "tag", "--merged", "HEAD", "--list", "v*", "--sort=v:refname")
    at_head = set(text(repo, "tag", "--points-at", "HEAD").splitlines())
    return [tag for tag in merged.splitlines() if tag and tag not in at_head]


def _tag_skills(repo: Path, tag: str) -> dict[str, dict[str, str]]:
    """Hashes each portable skill's committed files at one tag.

    Args:
        repo: The repository.
        tag: The release tag.

    Returns:
        Skill folder name to {path inside the skill: SHA-256 of its bytes}; a
        skill holding a link or anything but a file is left out.
    """
    entries: list[Entry] = []
    linked: set[str] = set()
    for mode, kind, sha, path in _ls_tree(repo, tag, "--", f"{PORTABLE_DIR}/"):
        skill = path[len(PORTABLE_DIR) + 1 :].split("/", 1)[0]
        if kind != "blob" or mode == SYMLINK_MODE:
            linked.add(skill)
        else:
            entries.append(Entry(mode, path, sha))
    skills: dict[str, dict[str, str]] = {}
    for path, data in blob_files(repo, entries, [PORTABLE_DIR]).items():
        skill, _, rel = path[len(PORTABLE_DIR) + 1 :].partition("/")
        if rel and skill not in linked:
            skills.setdefault(skill, {})[rel] = hashlib.sha256(data).hexdigest()
    return skills


def release_hashes(repo: Path) -> dict[str, list[dict[str, str]]]:
    """Builds the release hash list of the portable skills.

    Args:
        repo: The repository.

    Returns:
        Skill folder name to its distinct file-hash maps, in tag order.
    """
    releases: dict[str, list[dict[str, str]]] = {}
    for tag in release_tags(repo):
        for skill, hashes in _tag_skills(repo, tag).items():
            maps = releases.setdefault(skill, [])
            if hashes not in maps:
                maps.append(hashes)
    return releases


def _checked_entries(repo: Path, commit: str | None) -> tuple[list[Entry], dict[str, bytes]]:
    """Lists the dist entries and rewritten files after the stale-skills check.

    Args:
        repo: The repository root.
        commit: The source commit, or None for the working tree.

    Returns:
        The entries and the dist form of each README and Python file that changes.

    Raises:
        DistError: When the portable skills are stale, or a Python file has
            no proven dist form.
    """
    entries = source_entries(repo, commit)
    prefixes = [*RENDER_DIRS, PORTABLE_DIR]
    files = (
        blob_files(repo, entries, prefixes)
        if commit is not None
        else worktree_files(repo, prefixes)
    )
    source = worktree_source(repo) if commit is None else commit_source(repo, commit)
    problems = secret_list_problems(with_source(files, source))
    if problems:  # SECRET-RULE-ONE-AC03
        raise DistError(f"{'; '.join(problems)}. Run make skills, commit, then run make dist again")
    stale = stale_skills(files)
    if stale:
        raise DistError(_stale_message(stale))
    readmes = _readme_overrides(repo, entries, commit)
    return entries, readmes | python_forms(repo, entries, commit)


def dist_tree(repo: Path) -> str:
    """Writes the tree `make dist` would build from `HEAD` without moving the branch.

    Args:
        repo: The repository root.

    Returns:
        The tree sha.

    Raises:
        DistError: With no commit, or when the portable skills are stale.
    """
    commit = head_commit(repo)
    if commit is None:
        raise DistError(
            "HEAD has no commit yet, so there is no dist tree to measure. "
            f"Commit first: {FIRST_COMMIT}"
        )
    entries, forms = _checked_entries(repo, commit)
    return make_tree(repo, _with_blobs(repo, entries, forms))


def tree_size(repo: Path, tree: str) -> tuple[int, int]:
    """Measures a tree with `git ls-tree -r -l -z --full-tree`.

    Args:
        repo: The repository.
        tree: A tree-ish.

    Returns:
        The number of files and ceil(bytes / 1024).
    """
    files = 0
    size = 0
    out = git(repo, "ls-tree", "-r", "-l", "-z", "--full-tree", tree)
    for record in out.decode("utf-8").split("\0"):
        if not record:
            continue
        meta = record.split("\t", 1)[0].split()
        if meta[1] == "blob":
            files += 1
            size += int(meta[3])
    return files, math.ceil(size / 1024)


def _signed(value: int) -> str:
    """Formats a change with its sign.

    Args:
        value: The change.

    Returns:
        The change with a leading `+` when not negative, so `+0` when equal.
    """
    return f"+{value}" if value >= 0 else str(value)


def _since(repo: Path, files: int, kb: int) -> str:
    """Builds the part of the size line after `;`: the change since `dist-v<prev>`.

    Args:
        repo: The repository root.
        files: Files in the current dist tree.
        kb: Its KB.

    Returns:
        The change, the `git fetch` line for a missing tag, or `no previous release`.

    Raises:
        DistError: When the previous release cannot be read, also when the
            version file is unreadable (exit 1).
    """
    rule = release_check._tag_rule()
    try:
        prev = rule.pick(rule.local_tags(repo), rule.head_version(repo), rule.head_commit(repo))
    except (rule.ReleaseTagError, OSError) as exc:
        raise DistError(str(exc)) from exc
    if prev is None:
        return "no previous release"
    tag = f"dist-{prev}"
    try:
        text(repo, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{tree}}")
    except DistError:
        return f"no local {tag} tag; run git fetch origin tag {tag}"
    old_files, old_kb = tree_size(repo, f"refs/tags/{tag}")
    return f"since {tag}: {_signed(files - old_files)} files, {_signed(kb - old_kb)} KB"


def size_main(path: Path) -> int:
    """Runs `dist.py size`: the dist size line and the budget check.

    Args:
        path: A folder inside the specone repository.

    Returns:
        0 within the budget, 1 over it or refused, 2 setup error.
    """
    try:
        repo = repo_root(path)
        files, kb = tree_size(repo, dist_tree(repo))
        since = _since(repo, files, kb)
    except DistError as exc:
        print(f"make dist: {exc}", file=sys.stderr)
        return exc.exit_code
    budget = f"budget {DIST_MAX_FILES} files, {DIST_MAX_KB} KB"
    print(f"dist: {files} files, {kb} KB ({budget}); {since}")
    if files > DIST_MAX_FILES or kb > DIST_MAX_KB:
        print(f"make dist: {OVER_BUDGET}", file=sys.stderr)
        return 1
    return 0


def build(repo: Path) -> tuple[DistResult | None, str | None, int]:
    """Builds `build/dist/` and, with a commit, the `dist` branch.

    Args:
        repo: The repository root.

    Returns:
        The branch result (None without a commit), the source commit and
        the number of files.
    """
    commit = head_commit(repo)
    entries, forms = _checked_entries(repo, commit)
    if commit is None:
        write_tree(repo, entries, repo / OUT_DIR, None, forms)
        return None, None, len(entries)
    entries = _with_blobs(repo, entries, forms)
    write_tree(repo, entries, repo / OUT_DIR, commit)
    return commit_dist(repo, commit, entries), commit, len(entries)


def main(argv: Sequence[str] | None = None) -> int:
    """Runs `make dist`.

    Args:
        argv: Command-line arguments without the program name.

    Returns:
        0 done, 1 refused or failed, 2 setup error.
    """
    parser = argparse.ArgumentParser(prog="make dist", description=__doc__.splitlines()[0])
    parser.add_argument(
        "action",
        nargs="?",
        choices=("build", "skills", "releases", "notes", "check-main", "size"),
        default="build",
        help=(
            "build the dist branch (default), write the portable skills, write the skill "
            "release hashes, print release notes, check that a tag is on origin/main, "
            "or measure the dist tree against its size budget"
        ),
    )
    parser.add_argument(
        "--check", action="store_true", help="skills, releases: only report a stale result"
    )
    parser.add_argument("--version", default="", help="notes: the version, with or without v")
    parser.add_argument("--tag", default="", help="check-main: the release tag")
    parser.add_argument("--repo", default=".", help="a folder inside the specone repository")
    args = parser.parse_args(argv)
    if args.action == "skills":
        return skills_main(Path(args.repo), check=args.check)
    if args.action == "releases":
        return releases_main(Path(args.repo), check=args.check)
    if args.action == "notes":
        return notes_main(Path(args.repo), args.version)
    if args.action == "check-main":
        return check_main_main(Path(args.repo), args.tag)
    if args.action == "size":
        return size_main(Path(args.repo))
    try:
        repo = repo_root(Path(args.repo))
        result, commit, count = build(repo)
    except DistError as exc:
        print(f"make dist: {exc}", file=sys.stderr)
        return exc.exit_code
    if result is None or commit is None:
        print(
            "make dist: HEAD has no commit yet, so the dist branch was not created. "
            f"The slim tree ({count} files) is in build/dist/. Commit first, then run "
            f"make dist again: {FIRST_COMMIT}",
            file=sys.stderr,
        )
        return 1
    source = commit
    if result.action == "unchanged":
        source = source_of(repo, result.tip) or commit
    print(
        f"make dist: {result.action} branch {DIST_BRANCH} at {result.tip[:12]} "
        f"from {source[:12]} ({count} files; tree in build/dist/)."
    )
    dirty = dirty_paths(repo)
    if dirty:
        print(f"note: uncommitted changes are not in dist: {', '.join(dirty)}")
    print(f"Nothing was pushed. To publish (owner): git push origin {DIST_BRANCH}")
    return 0


def skills_main(path: Path, *, check: bool) -> int:
    """Runs `make skills` or its `--check` form.

    Args:
        path: A folder inside the specone repository (git is not needed).
        check: Only report stale portable skills.

    Returns:
        0 done or up to date, 1 stale (check only) or refused.
    """
    repo = path.resolve()
    try:
        if check:
            files = worktree_files(repo, [*RENDER_DIRS, PORTABLE_DIR])
            problems = secret_list_problems(with_source(files, worktree_source(repo)))
            for problem in problems:  # SECRET-RULE-ONE-AC03, AC04
                fix = "; run make skills" if problem.endswith(LIST_DRIFT) else ""
                print(f"make skills: {problem}{fix}", file=sys.stderr)
            if problems:
                return 1
            stale = stale_skills(files)
            if stale:
                print(f"make skills: {_stale_message(stale)}", file=sys.stderr)
                return 1
            print("make skills: portable skills are up to date")
            return 0
        count = write_skills(repo)
    except DistError as exc:
        print(f"make skills: {exc}", file=sys.stderr)
        return exc.exit_code
    print(f"make skills: wrote {count} portable skills to {PORTABLE_DIR}/")
    return 0


def _short(digest: str) -> str:
    """A hex SHA-256 in base64 without its `=`: 43 characters, not 64."""
    return base64.b64encode(bytes.fromhex(digest)).decode("ascii").rstrip("=")


def releases_text(releases: Mapping[str, Sequence[Mapping[str, str]]]) -> str:
    """Writes the release hash list as JSON with one line per release.

    The file ships in the dist, so it stays small (DIST-SIZE-AC01): no indentation,
    and each hash is written once, in base64, in the `#` list; a release names its place
    there.
    """
    place: dict[str, int] = {}
    skills = []
    for name in sorted(releases):
        lines = []
        for release in releases[name]:
            row = {file: place.setdefault(release[file], len(place)) for file in sorted(release)}
            lines.append(json.dumps(row, separators=(",", ":")))
        skills.append(f"{json.dumps(name)}:[\n" + ",\n".join(lines) + "\n]")
    table = '"#":[\n' + ",\n".join(json.dumps(_short(value)) for value in place) + "\n]"
    return "{\n" + ",\n".join([table, *skills]) + "\n}\n"


def releases_main(path: Path, *, check: bool) -> int:
    """Runs `make skill-releases` or its `--check` form.

    Args:
        path: A folder inside the specone repository.
        check: Only report a stale or missing list; write nothing.

    Returns:
        0 written or up to date, 1 stale (check only) or a git step failed,
        2 not a git repository or git missing.
    """
    try:
        repo = repo_root(path)
        releases = release_hashes(repo)
    except DistError as exc:
        print(f"make skill-releases: {exc}", file=sys.stderr)
        return exc.exit_code
    want = releases_text(releases).encode("utf-8")
    target = repo / RELEASES_FILE
    if check:
        try:
            have: bytes | None = git(repo, "show", f"HEAD:{RELEASES_FILE}")
        except DistError:
            have = None
        if have != want:
            print(
                f"make skill-releases: {RELEASES_FILE} is stale or missing. "
                "Run make skill-releases, commit, then run make dist again",
                file=sys.stderr,
            )
            return 1
        print(f"make skill-releases: {RELEASES_FILE} is up to date")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(want)
    print(f"make skill-releases: wrote {len(releases)} skills to {RELEASES_FILE}")
    return 0


def changelog_section(text: str, version: str) -> str:
    """Returns the body of one version's section of a changelog.

    Args:
        text: The changelog (Keep a Changelog style: `## [X.Y.Z] - date`).
        version: The version, with or without a leading `v`.

    Returns:
        The lines after the heading up to the next `## ` heading or link
        list, trimmed, with one trailing newline.

    Raises:
        DistError: When the section is missing or empty.
    """
    version = version.removeprefix("v")
    heading = re.compile(rf"^## \[?{re.escape(version)}\]?(?:\s.*)?$")
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise DistError(f"CHANGELOG.md has no section for {version}; add `## [{version}]`")
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("## ") or re.match(r"^\[[^\]]+\]:\s", line):
            break
        body.append(line)
    notes = "\n".join(body).strip()
    if not notes:
        raise DistError(f"the CHANGELOG.md section for {version} is empty")
    return notes + "\n"


def notes_main(path: Path, version: str) -> int:
    """Runs `dist.py notes`: prints one version's CHANGELOG section.

    Args:
        path: The folder that holds `CHANGELOG.md`.
        version: The version to print.

    Returns:
        0 printed, 1 missing or empty section, 2 no CHANGELOG.md.
    """
    try:
        text = (path / "CHANGELOG.md").read_text(encoding="utf-8")
    except OSError as exc:
        print(f"dist.py notes: cannot read CHANGELOG.md: {exc}", file=sys.stderr)
        return 2
    try:
        sys.stdout.write(changelog_section(text, version))
    except DistError as exc:
        print(f"dist.py notes: {exc}", file=sys.stderr)
        return exc.exit_code
    return 0


def check_main_main(path: Path, tag: str) -> int:
    """Runs `dist.py check-main`: refuses a tag that is not on `origin/main`.

    Args:
        path: A folder inside the repository.
        tag: The tag name, for example `v1.2.3`.

    Returns:
        0 the tag's commit is on `origin/main`, 1 it is not or cannot be
        resolved, 2 not a git repository or git missing.
    """
    try:
        repo = repo_root(path)
        if not tag:
            raise DistError("no --tag given; release only a tag on main")
        commit = _resolve_commit(repo, f"refs/tags/{tag}", f"tag {tag}", tag)
        main_commit = _resolve_commit(repo, "refs/remotes/origin/main", "origin/main", tag)
        try:
            git(repo, "merge-base", "--is-ancestor", commit, main_commit)
        except DistError as exc:
            if exc.exit_code == 2:
                raise
            raise DistError(
                f"tag {tag} ({commit[:12]}) is not on main; tag the merge commit on main"
            ) from exc
    except DistError as exc:
        print(f"dist.py check-main: {exc}", file=sys.stderr)
        return exc.exit_code
    print(f"dist.py check-main: tag {tag} ({commit[:12]}) is on main")
    return 0


def _resolve_commit(repo: Path, ref: str, name: str, tag: str) -> str:
    """Resolves a ref to a commit sha.

    Args:
        repo: The repository.
        ref: The full ref name.
        name: The ref as shown in the error.
        tag: The tag being checked, named in the error.

    Returns:
        The commit sha.

    Raises:
        DistError: When the ref is missing or does not point to a commit.
    """
    try:
        return text(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except DistError as exc:
        if exc.exit_code == 2:
            raise
        raise DistError(
            f"{name} does not resolve to a commit, so tag {tag} cannot be checked against main"
        ) from exc


if __name__ == "__main__":
    sys.exit(main())
