"""Lockfile readers (spec: CLI-STACK-AC02, AC03).

Each reader returns `{name: version}` for the packages in a lockfile and
raises `ValueError` (or a subclass) on input it cannot read, except
`read_go_sum` (spec: GO-AUDIT-AC01), which returns a set of `(module,
version)` pairs and never raises: lines it cannot read are skipped.
`transitive_packages` (spec: AUDIT-TRANSITIVE-AC01, AC04, AC05) walks the
dependency tree of an npm v2/v3, pnpm v6+, yarn, uv, Poetry or PDM lockfile
and lists a `Pipfile.lock`; `go_graph_via` (AC06) reads `go mod graph`.
"""

from __future__ import annotations

import json
import posixpath
import re
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any

from specone.stack.files import pep503

PYTHON_LOCKS = ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock")
NODE_LOCKS = {"package-lock.json": "npm", "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn"}
PNPM_SECTIONS = ("dependencies:", "devDependencies:", "optionalDependencies:")
YARN_VERSION_RE = re.compile(r"""^\s+version:?\s+["']?([^"'\s]+)["']?\s*$""")
# Dependency edges one lockfile walk may visit; more raises ValueError, so the
# app stays direct-only with a `lock_tree_unreadable` warning (AUDIT-TRANSITIVE-AC01).
LOCK_TREE_MAX_EDGES = 200_000


def read_python_lock(name: str, text: str) -> dict[str, str]:
    """Reads a Python lockfile.

    Args:
        name: The lockfile name (`uv.lock`, `poetry.lock`, `pdm.lock` or
            `Pipfile.lock`).
        text: The lockfile text.

    Returns:
        PEP 503 names mapped to their locked versions.

    Raises:
        ValueError: When the lockfile cannot be parsed or has the wrong shape.
    """
    found: dict[str, str] = {}
    if name == "Pipfile.lock":
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("Pipfile.lock is not a JSON object")
        for section in ("default", "develop"):
            packages = data.get(section, {})
            if not isinstance(packages, dict):
                raise ValueError(f"Pipfile.lock [{section}] is not an object")
            for package, info in packages.items():
                version = info.get("version") if isinstance(info, dict) else None
                if isinstance(version, str):
                    found.setdefault(pep503(package), version.lstrip("="))
        return found
    packages = tomllib.loads(text).get("package", [])
    if not isinstance(packages, list):
        raise ValueError(f"{name}: [[package]] is not an array of tables")
    for item in packages:
        if isinstance(item, dict):
            package, version = item.get("name"), item.get("version")
            if isinstance(package, str) and isinstance(version, str):
                found.setdefault(pep503(package), version)
    return found


def read_go_sum(text: str) -> set[tuple[str, str]]:
    """Reads a Go `go.sum` (spec: GO-AUDIT-AC01).

    Args:
        text: The go.sum text.

    Returns:
        Each `(module, version)` once, versions as written. `/go.mod` lines
        and lines that are not `<module> <version> <hash>` are skipped.
    """
    found: set[tuple[str, str]] = set()
    for line in text.splitlines():
        words = line.split()
        if len(words) == 3 and not words[1].endswith("/go.mod"):
            found.add((words[0], words[1]))
    return found


_NOT_REGISTRY = (
    "git+",
    "git:",
    "github:",
    "gitlab:",
    "bitbucket:",
    "http:",
    "https:",
    "file:",
    "link:",
    "npm:",
    "workspace:",
    "portal:",
)


def registry_value(value: str) -> str | None:
    """Returns a locked version, or None for git URLs, paths and links (D0019).

    Such values can hold tokens or local paths; they are never a registry
    version, so stack output and `specone audit` leave them out.
    """
    value = value.strip()
    if not value or value.startswith(_NOT_REGISTRY) or "/" in value or "://" in value:
        return None
    return value


def read_package_lock(text: str, app_rel: str) -> dict[str, str]:
    """Reads an npm `package-lock.json` (v1, v2 or v3).

    Args:
        text: The lockfile text.
        app_rel: The app folder relative to the lockfile's folder (`""` for
            the same folder).

    Returns:
        Package names mapped to their locked versions; the app's own
        `node_modules` entries win over the lock folder's.

    Raises:
        ValueError: When the lockfile cannot be parsed or has the wrong shape.
    """
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("package-lock.json is not a JSON object")
    found: dict[str, str] = {}
    packages = data.get("packages")
    if isinstance(packages, dict):
        prefixes = ["node_modules/"]
        if app_rel:
            prefixes.append(f"{app_rel}/node_modules/")
        for prefix in prefixes:
            for key, info in packages.items():
                rest = key[len(prefix) :] if key.startswith(prefix) else ""
                if rest and "/node_modules/" not in rest and isinstance(info, dict):
                    version = info.get("version")
                    if isinstance(version, str) and registry_value(version):
                        found[rest] = version
        return found
    dependencies = data.get("dependencies", {})
    if isinstance(dependencies, dict):
        for key, info in dependencies.items():
            version = info.get("version") if isinstance(info, dict) else None
            if isinstance(version, str) and registry_value(version):
                found[key] = version
    return found


def _indent(line: str) -> int:
    """Counts a line's leading spaces."""
    return len(line) - len(line.lstrip(" "))


def _unquote(value: str) -> str:
    """Strips one pair of matching outer quotes."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def _pnpm_block(lines: list[str], importer: str) -> tuple[list[str], int]:
    """Selects the lines that hold one importer's dependencies.

    Args:
        lines: The lockfile lines.
        importer: The app folder relative to the lock folder (`.` for the same).

    Returns:
        The block lines and the indent of its section keys.
    """
    if not any(line.rstrip() == "importers:" for line in lines):
        return lines, 0
    start = next(i for i, line in enumerate(lines) if line.rstrip() == "importers:")
    block: list[str] = []
    inside = False
    for line in lines[start + 1 :]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = _indent(line)
        if indent == 0:
            break
        if indent == 2:
            inside = _unquote(line.strip().removesuffix(":")) == importer
        elif inside:
            block.append(line)
    return block, 4


def _pnpm_version(value: str) -> str | None:
    """Cleans a pnpm version value; None for links and local files."""
    value = _unquote(value)
    if not value or registry_value(value) is None:
        return None
    return value.split("(", 1)[0].split("_", 1)[0] or None


def read_pnpm_lock(text: str, importer: str) -> dict[str, str]:
    """Reads a `pnpm-lock.yaml` with a small line parser (v5, v6 and v9).

    Args:
        text: The lockfile text.
        importer: The app folder relative to the lock folder (`.` for the same).

    Returns:
        Direct dependency names of the importer mapped to their versions.
    """
    raw = _pnpm_importer(text.splitlines(), importer)
    return {name: version for name, value in raw.items() if (version := _pnpm_version(value))}


def _pnpm_importer(lines: list[str], importer: str) -> dict[str, str]:
    """Gives one importer's dependency names mapped to their raw lock values.

    Args:
        lines: The lockfile lines.
        importer: The app folder relative to the lock folder (`.` for the same).

    Returns:
        Names mapped to the unquoted values as written (peer suffix kept).
    """
    block, section_indent = _pnpm_block(lines, importer)
    found: dict[str, str] = {}
    in_section = False
    package: str | None = None
    for line in block:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = _indent(line)
        if indent <= section_indent:
            in_section = indent == section_indent and stripped in PNPM_SECTIONS
            package = None
        elif in_section and indent == section_indent + 2:
            key, _, value = stripped.partition(":")
            package = _unquote(key)
            if value.strip():
                found[package] = _unquote(value)
                package = None
        elif in_section and package and indent == section_indent + 4:
            key, _, value = stripped.partition(":")
            if key == "version":
                found[package] = _unquote(value)
    return found


def read_yarn_lock(text: str) -> dict[str, str]:
    """Reads a `yarn.lock` (v1 or berry) with a small line parser.

    Args:
        text: The lockfile text.

    Returns:
        Specs (`name@range`) mapped to their versions.
    """
    found: dict[str, str] = {}
    specs: list[str] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if _indent(line) == 0 and line.rstrip().endswith(":"):
            header = line.rstrip()[:-1]
            specs = [s.strip().strip("\"'").replace("@npm:", "@") for s in header.split(",")]
            continue
        match = YARN_VERSION_RE.match(line)
        if match and specs:
            for spec in specs:
                found[spec] = match.group(1)
            specs = []
    return found


def yarn_version(entries: dict[str, str], name: str, constraint: str) -> str | None:
    """Finds a package's version in yarn.lock entries.

    Args:
        entries: The result of `read_yarn_lock`.
        name: The package name.
        constraint: The constraint from package.json.

    Returns:
        The entry for `name@constraint`, else the only version locked for
        `name`, else None.
    """
    exact = entries.get(f"{name}@{constraint}")
    if exact is not None:
        return exact
    versions = {
        version
        for spec, version in entries.items()
        if spec.rfind("@") > 0 and spec[: spec.rfind("@")] == name
    }
    return versions.pop() if len(versions) == 1 else None


# ---------------------------------------------------------------- transitive tree

LockTree = dict[tuple[str, str], set[str]]
NPM_DEPENDENCY_LISTS = ("dependencies", "optionalDependencies", "peerDependencies")
POETRY_NOT_REGISTRY = frozenset({"git", "directory", "file", "url"})


def transitive_packages(
    name: str,
    text: str,
    app_rel: str,
    direct: set[str],
    *,
    resolved: Mapping[str, str] | None = None,
    extras: Mapping[str, set[str]] | None = None,
) -> LockTree | None:
    """Lists the locked registry packages an app's direct dependencies pull in.

    Spec: AUDIT-TRANSITIVE-AC01, AC02, AC04, AC05. The walk starts at each
    direct dependency and follows the lockfile's own dependency lists. The
    project, workspace members and non-registry entries (git, path, URL,
    link) are never listed nor walked through; entries no direct dependency
    reaches are left out. `Pipfile.lock` records no links: every registry
    entry the app does not name is listed with no parents.

    Args:
        name: The lockfile name (`package-lock.json`, `pnpm-lock.yaml`,
            `yarn.lock`, `uv.lock`, `poetry.lock`, `pdm.lock` or
            `Pipfile.lock`).
        text: The lockfile text.
        app_rel: The app folder relative to the lockfile's folder (`""` for
            the same folder); used for npm, pnpm and uv.
        direct: The app's direct dependency names.
        resolved: The direct dependencies' resolved versions; yarn starts at
            the entries with these versions.
        extras: The extras the app requests per PEP 503 name; PDM starts at
            the entries locked for these extras too.

    Returns:
        `(name, version)` of each reachable package (PEP 503 names for
        Python) mapped to the direct dependencies that reach it, or None for
        an npm v1 lock, a pnpm `lockfileVersion` below 6 or another lockfile.

    Raises:
        ValueError: When the lockfile cannot be parsed or has the wrong shape.
    """
    if name == "package-lock.json":
        return _npm_tree(text, app_rel, direct)
    if name == "pnpm-lock.yaml":
        return _pnpm_tree(text, app_rel, direct)
    if name == "yarn.lock":
        return _yarn_tree(text, resolved or {})
    if name in ("uv.lock", "poetry.lock"):
        return _toml_tree(name, text, app_rel, direct)
    if name == "pdm.lock":
        return _pdm_tree(text, direct, extras or {})
    if name == "Pipfile.lock":
        return _pipfile_tree(text, direct)
    return None


def _walk(
    starts: dict[str, list[str]],
    children: Callable[[str], list[str]],
    key: Callable[[str], tuple[str, str] | None],
) -> LockTree:
    """Walks a lock graph from each direct dependency's entries.

    Each entry's children are read once; the edges visited across the whole
    walk are counted against `LOCK_TREE_MAX_EDGES`.

    Args:
        starts: Each direct dependency mapped to its own entries.
        children: The entries one entry depends on.
        key: An entry's `(name, version)`, or None for a non-registry entry.

    Returns:
        Each reached registry entry's key mapped to the direct dependencies
        that reach it; the direct entries themselves are not listed.

    Raises:
        ValueError: When the walk visits more than `LOCK_TREE_MAX_EDGES` edges.
    """
    direct_keys = {k for nodes in starts.values() for n in nodes if (k := key(n)) is not None}
    cache: dict[str, list[str]] = {}
    edges = 0
    found: LockTree = {}
    for parent, nodes in starts.items():
        seen = set(nodes)
        queue = [node for node in nodes if key(node) is not None]
        while queue:
            node = queue.pop()
            if node not in cache:
                cache[node] = children(node)
            edges += len(cache[node])
            if edges > LOCK_TREE_MAX_EDGES:
                raise ValueError(f"more than {LOCK_TREE_MAX_EDGES} dependency edges")
            for child in cache[node]:
                child_key = key(child)
                if child in seen or child_key is None:
                    continue
                seen.add(child)
                queue.append(child)
                if child_key not in direct_keys:
                    found.setdefault(child_key, set()).add(parent)
    return found


def _npm_registry_entry(path: str, info: dict[str, Any]) -> tuple[str, str] | None:
    """Gives a `package-lock.json` entry's `(name, version)`, or None when not a registry one."""
    version, resolved = info.get("version"), info.get("resolved")
    if info.get("link") or not isinstance(version, str) or registry_value(version) is None:
        return None
    if resolved is not None and not (
        isinstance(resolved, str)
        and resolved.startswith(("https://", "http://"))
        and "/-/" in resolved
        and resolved.endswith(".tgz")
    ):
        return None
    name = info.get("name")
    return (name if isinstance(name, str) else path.rpartition("node_modules/")[2]), version


def _npm_tree(text: str, app_rel: str, direct: set[str]) -> LockTree | None:
    """Walks a v2/v3 `package-lock.json` with npm's `node_modules` resolution."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("package-lock.json is not a JSON object")
    packages, lock_version = data.get("packages"), data.get("lockfileVersion")
    if not isinstance(packages, dict) or not isinstance(lock_version, int) or lock_version < 2:
        return None
    entries: dict[str, dict[str, Any]] = {k: v for k, v in packages.items() if isinstance(v, dict)}

    def resolve(location: str, package: str) -> str | None:
        while True:
            path = f"{location}/node_modules/{package}" if location else f"node_modules/{package}"
            if path in entries:
                return path
            if not location:
                return None
            location = location.rpartition("/")[0]

    def children(path: str) -> list[str]:
        names: set[str] = set()
        for field in NPM_DEPENDENCY_LISTS:
            table = entries[path].get(field)
            if isinstance(table, dict):
                names.update(table)
        return [found for n in sorted(names) if (found := resolve(path, n)) is not None]

    starts = {d: [found] for d in direct if (found := resolve(app_rel, d)) is not None}
    return _walk(starts, children, lambda path: _npm_registry_entry(path, entries[path]))


def _toml_registry_entry(name: str, item: dict[str, Any]) -> tuple[str, str] | None:
    """Gives a uv or Poetry entry's `(name, version)`, or None when not a registry one."""
    source = item.get("source")
    if name == "uv.lock":
        registry = isinstance(source, dict) and "registry" in source
    else:
        registry = not isinstance(source, dict) or source.get("type") not in POETRY_NOT_REGISTRY
    version = str(item["version"])
    if not registry or registry_value(version) is None:
        return None
    return pep503(str(item["name"])), version


def _toml_dependencies(deps: object) -> list[tuple[str, str | None, list[str]]]:
    """Lists dependencies as `(PEP 503 name, version or None, extras)`.

    uv writes a list of `{name, version?, extra?}` tables; Poetry a
    `[package.dependencies]` table keyed by name (no extras followed).
    """
    if isinstance(deps, dict):
        return [(pep503(dep), None, []) for dep in deps]
    found: list[tuple[str, str | None, list[str]]] = []
    for dep in deps if isinstance(deps, list) else []:
        if isinstance(dep, dict) and isinstance(dep.get("name"), str):
            version, extras = dep.get("version"), dep.get("extra")
            found.append(
                (
                    pep503(dep["name"]),
                    version if isinstance(version, str) else None,
                    [e for e in extras if isinstance(e, str)] if isinstance(extras, list) else [],
                )
            )
    return found


def _folder(path: str) -> str:
    """Normalizes a relative folder path; `""` for the lockfile's own folder."""
    folder = posixpath.normpath(path or ".")
    return "" if folder == "." else folder


def _uv_project_extras(items: list[dict[str, Any]], app_rel: str) -> dict[str, set[str]]:
    """Gives the extras the app's own `uv.lock` entry requests per name.

    Only the project or workspace entry whose `virtual` or `editable` path is
    the app's folder counts, so one member's extras never reach another's tree.
    """
    requested: dict[str, set[str]] = {}
    for item in items:
        source = item.get("source")
        if not isinstance(source, dict):
            continue
        path = source.get("virtual", source.get("editable"))
        if not isinstance(path, str) or _folder(path) != _folder(app_rel):
            continue
        lists = [item.get("dependencies")]
        for field in ("optional-dependencies", "dev-dependencies"):
            table = item.get(field)
            lists += list(table.values()) if isinstance(table, dict) else []
        for deps in lists:
            for dep, _version, extras in _toml_dependencies(deps):
                requested.setdefault(dep, set()).update(extras)
    return requested


def _toml_tree(name: str, text: str, app_rel: str, direct: set[str]) -> LockTree:
    """Walks a `uv.lock` or `poetry.lock` from its `[[package]]` dependency lists.

    A node is an entry's index, or `index[extra]` for a uv entry's requested
    extra, whose children are that `[package.optional-dependencies]` list.
    """
    packages = tomllib.loads(text).get("package", [])
    if not isinstance(packages, list):
        raise ValueError(f"{name}: [[package]] is not an array of tables")
    items = [
        p
        for p in packages
        if isinstance(p, dict)
        and isinstance(p.get("name"), str)
        and isinstance(p.get("version"), str)
    ]
    by_name: dict[str, list[str]] = {}
    for index, item in enumerate(items):
        by_name.setdefault(pep503(item["name"]), []).append(str(index))

    def children(node: str) -> list[str]:
        index, _, extra = node.partition("[")
        item = items[int(index)]
        deps = item.get("dependencies")
        if extra:
            optional = item.get("optional-dependencies")
            deps = optional.get(extra[:-1]) if isinstance(optional, dict) else None
        found: dict[str, None] = {}
        for dep, version, extras in _toml_dependencies(deps):
            for n in by_name.get(dep, []):
                if version in (None, items[int(n)]["version"]):
                    found.update(dict.fromkeys([n, *(f"{n}[{e}]" for e in extras)]))
                    if len(found) > LOCK_TREE_MAX_EDGES:
                        raise ValueError(f"more than {LOCK_TREE_MAX_EDGES} dependency edges")
        return list(found)

    requested = _uv_project_extras(items, app_rel) if name == "uv.lock" else {}
    starts: dict[str, list[str]] = {}
    for d in direct:
        nodes = by_name.get(pep503(d), [])
        extras = sorted(requested.get(pep503(d), ()))
        starts[d] = [*nodes, *(f"{n}[{e}]" for n in nodes for e in extras)]
    return _walk(
        starts,
        children,
        lambda node: _toml_registry_entry(name, items[int(node.partition("[")[0])]),
    )


# ---------------------------------------------------------------- pnpm, yarn, PDM, Pipfile

PNPM_DEPENDENCY_LISTS = ("dependencies:", "optionalDependencies:")
YARN_DEPENDENCY_LISTS = ("dependencies:", "optionalDependencies:")
YARN_PAIR_RE = re.compile(r"""^("[^"]+"|'[^']+'|[^\s:"']+):?\s+(.+)$""")
PEP508_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[([^\]]*)\])?")
PDM_NOT_REGISTRY = ("git", "path", "url", "editable")
PIPFILE_NOT_REGISTRY = ("git", "path", "file", "editable")


def _pnpm_lock_version(lines: list[str]) -> float | None:
    """Gives a `pnpm-lock.yaml` `lockfileVersion`, or None when it has none."""
    for line in lines:
        if line.startswith("lockfileVersion:"):
            return float(_unquote(line.partition(":")[2]))
    return None


def _pnpm_entries(lines: list[str], section: str) -> dict[str, dict[str, str]]:
    """Reads the `packages:` (v6) or `snapshots:` (v9) entries.

    Returns:
        Each entry key mapped to its `dependencies` and
        `optionalDependencies` names and raw values.
    """
    entries: dict[str, dict[str, str]] = {}
    inside = in_lists = False
    entry: dict[str, str] | None = None
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = _indent(line)
        if indent == 0:
            inside, entry = stripped == section, None
        elif inside and indent == 2:
            key = stripped.removesuffix("{}").rstrip().removesuffix(":")
            entry, in_lists = entries.setdefault(_unquote(key), {}), False
        elif entry is not None and indent == 4:
            in_lists = stripped in PNPM_DEPENDENCY_LISTS
        elif entry is not None and in_lists and indent == 6:
            package, _, value = stripped.partition(":")
            entry[_unquote(package)] = _unquote(value)
    return entries


def _pnpm_key(node: str) -> tuple[str, str] | None:
    """Gives a pnpm entry key's `(name, version)`, or None for a non-registry one."""
    spec = node.removeprefix("/").split("(", 1)[0]
    at = spec.rfind("@")
    version = registry_value(spec[at + 1 :]) if at > 0 else None
    return (spec[:at], version) if version else None


def _pnpm_tree(text: str, app_rel: str, direct: set[str]) -> LockTree | None:
    """Walks a `pnpm-lock.yaml` v6 or later; None below v6 (AUDIT-TRANSITIVE-AC02, AC04)."""
    lines = text.splitlines()
    version = _pnpm_lock_version(lines)
    if version is None or version < 6:
        return None
    snapshots = any(line.rstrip() == "snapshots:" for line in lines)
    entries = _pnpm_entries(lines, "snapshots:" if snapshots else "packages:")
    prefix = "" if snapshots else "/"

    def node(package: str, value: str) -> str:
        return value if value in entries else f"{prefix}{package}@{value}"

    importer = _pnpm_importer(lines, app_rel or ".")
    starts = {d: [node(d, importer[d])] for d in direct if d in importer}
    return _walk(
        starts,
        lambda n: [node(p, v) for p, v in sorted(entries[n].items())],
        lambda n: _pnpm_key(n) if n in entries else None,
    )


@dataclass
class _YarnEntry:
    """One `yarn.lock` entry: its header specs, version, source and child specs."""

    specs: list[str]
    version: str | None = None
    source: str | None = None
    children: list[str] = dataclass_field(default_factory=list)


def _yarn_spec(spec: str) -> str:
    """Normalizes a yarn spec as `read_yarn_lock` does (`name@npm:range` -> `name@range`)."""
    return spec.strip().strip("\"'").replace("@npm:", "@")


def _yarn_pair(text: str) -> tuple[str, str] | None:
    """Splits a v1 (`name "value"`) or berry (`name: value`) line."""
    match = YARN_PAIR_RE.match(text)
    return (_unquote(match.group(1)), _unquote(match.group(2))) if match else None


def _yarn_child(package: str, value: str) -> str:
    """Gives the spec a dependency line resolves to; a `patch:` goes to its npm package."""
    if value.startswith("patch:"):
        return _yarn_spec(value.removeprefix("patch:").split("#", 1)[0].replace("%3A", ":"))
    return _yarn_spec(f"{package}@{value}")


def _yarn_entries(text: str) -> list[_YarnEntry]:
    """Reads the entries of a `yarn.lock` (v1 or berry) with a line parser."""
    entries: list[_YarnEntry] = []
    entry: _YarnEntry | None = None
    in_lists = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = _indent(line)
        if indent == 0:
            entry = None
            if stripped.endswith(":") and stripped != "__metadata:":
                entry = _YarnEntry([_yarn_spec(s) for s in stripped[:-1].split(",")])
                entries.append(entry)
        elif entry is not None and indent == 2:
            in_lists = stripped in YARN_DEPENDENCY_LISTS
            pair = _yarn_pair(stripped)
            if pair and pair[0] == "version":
                entry.version = pair[1]
            elif pair and pair[0] in ("resolved", "resolution"):
                entry.source = pair[1]
        elif entry is not None and in_lists and indent == 4 and (pair := _yarn_pair(stripped)):
            entry.children.append(_yarn_child(*pair))
    return entries


def _yarn_name(spec: str) -> str:
    """Gives the package name of a normalized `name@range` spec."""
    return spec[: spec.find("@", 1)] if spec.find("@", 1) > 0 else spec


def _yarn_key(entry: _YarnEntry) -> tuple[str, str] | None:
    """Gives a yarn entry's `(name, version)`, or None when not a registry one."""
    version = registry_value(entry.version or "")
    ranges = [spec[spec.find("@", 1) + 1 :] for spec in entry.specs if spec.find("@", 1) > 0]
    source = entry.source
    if not version or len(ranges) != len(entry.specs) or not all(map(registry_value, ranges)):
        return None
    if source is not None and "/-/" not in source and "@npm:" not in source:
        return None
    name = source[: source.find("@npm:")] if source and "@npm:" in source else ""
    return (name or _yarn_name(entry.specs[0])), version


def _yarn_tree(text: str, resolved: Mapping[str, str]) -> LockTree:
    """Walks a `yarn.lock` from the entries of each direct dependency's resolved version."""
    entries = _yarn_entries(text)
    by_spec = {spec: str(i) for i, entry in enumerate(entries) for spec in entry.specs}
    starts = {
        name: [
            str(i)
            for i, entry in enumerate(entries)
            if entry.version == version and name in map(_yarn_name, entry.specs)
        ]
        for name, version in resolved.items()
    }
    return _walk(
        starts,
        lambda n: [by_spec[s] for s in entries[int(n)].children if s in by_spec],
        lambda n: _yarn_key(entries[int(n)]),
    )


def _pep508(requirement: str) -> tuple[str, set[str]] | None:
    """Gives a PEP 508 requirement's PEP 503 name and requested extras."""
    match = PEP508_NAME_RE.match(requirement)
    if match is None:
        return None
    extras = {pep503(e.strip()) for e in (match.group(2) or "").split(",") if e.strip()}
    return pep503(match.group(1)), extras


def pyproject_extras(text: str) -> dict[str, set[str]]:
    """Gives the extras a `pyproject.toml` requests per PEP 503 name (AUDIT-TRANSITIVE-AC04).

    Reads `[project]` dependencies and optional dependencies,
    `[dependency-groups]` and `[tool.pdm.dev-dependencies]`.

    Raises:
        ValueError: When the text is not TOML.
    """
    data = tomllib.loads(text)
    project, tool = data.get("project"), data.get("tool")
    pdm = tool.get("pdm") if isinstance(tool, dict) else None
    lists: list[object] = [project.get("dependencies") if isinstance(project, dict) else None]
    for table in (
        project.get("optional-dependencies") if isinstance(project, dict) else None,
        data.get("dependency-groups"),
        pdm.get("dev-dependencies") if isinstance(pdm, dict) else None,
    ):
        lists += list(table.values()) if isinstance(table, dict) else []
    requested: dict[str, set[str]] = {}
    for items in lists:
        for item in items if isinstance(items, list) else []:
            parsed = _pep508(item) if isinstance(item, str) else None
            if parsed and parsed[1]:
                requested.setdefault(parsed[0], set()).update(parsed[1])
    return requested


def _pdm_key(item: dict[str, Any]) -> tuple[str, str] | None:
    """Gives a `pdm.lock` entry's `(name, version)`, or None when not a registry one."""
    version = registry_value(str(item["version"]))
    if any(item.get(k) for k in PDM_NOT_REGISTRY) or not version:
        return None
    return pep503(str(item["name"])), version


def _pdm_extras(item: dict[str, Any]) -> set[str]:
    """Gives the extras a `pdm.lock` entry is locked for (empty for the plain entry)."""
    extras = item.get("extras")
    return {pep503(e) for e in extras if isinstance(e, str)} if isinstance(extras, list) else set()


def _pdm_tree(text: str, direct: set[str], extras: Mapping[str, set[str]]) -> LockTree:
    """Walks a `pdm.lock` from its PEP 508 `dependencies` lists.

    A requirement reaches the plain entries of its name and the entries
    locked for one of the extras it requests.
    """
    packages = tomllib.loads(text).get("package", [])
    if not isinstance(packages, list):
        raise ValueError("pdm.lock: [[package]] is not an array of tables")
    items = [
        p
        for p in packages
        if isinstance(p, dict) and isinstance(p.get("name"), str) and "version" in p
    ]
    by_name: dict[str, list[int]] = {}
    for index, item in enumerate(items):
        by_name.setdefault(pep503(item["name"]), []).append(index)

    def matches(name: str, wanted: set[str]) -> list[str]:
        return [
            str(i)
            for i in by_name.get(name, [])
            if not _pdm_extras(items[i]) or _pdm_extras(items[i]) & wanted
        ]

    def children(node: str) -> list[str]:
        deps = items[int(node)].get("dependencies")
        found: dict[str, None] = {}
        for dep in deps if isinstance(deps, list) else []:
            parsed = _pep508(dep) if isinstance(dep, str) else None
            found.update(dict.fromkeys(matches(*parsed) if parsed else []))
        return list(found)

    starts = {d: matches(pep503(d), set(extras.get(pep503(d), ()))) for d in direct}
    return _walk(starts, children, lambda node: _pdm_key(items[int(node)]))


def _pipfile_tree(text: str, direct: set[str]) -> LockTree:
    """Lists a `Pipfile.lock`'s registry entries the Pipfile does not name, with no parents.

    Spec: AUDIT-TRANSITIVE-AC05. The file records no dependency links.
    """
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Pipfile.lock is not a JSON object")
    named = {pep503(d) for d in direct}
    found: LockTree = {}
    for section in ("default", "develop"):
        packages = data.get(section, {})
        if not isinstance(packages, dict):
            raise ValueError(f"Pipfile.lock [{section}] is not an object")
        for package, info in packages.items():
            if not isinstance(info, dict) or any(info.get(k) for k in PIPFILE_NOT_REGISTRY):
                continue
            locked = info.get("version")
            version = registry_value(locked.lstrip("=")) if isinstance(locked, str) else None
            if version and pep503(package) not in named:
                found.setdefault((pep503(package), version), set())
    return found


# ---------------------------------------------------------------- Go module graph


def _go_node(node: str) -> tuple[str, str] | None:
    """Gives a `go mod graph` node's `(path, version)`; None for the main module."""
    path, at, version = node.rpartition("@")
    return (path, version) if at and path else None


def go_graph_via(text: str, direct: Mapping[str, str], indirect: set[str]) -> dict[str, list[str]]:
    """Names the direct requirements that pull in each `// indirect` module.

    Spec: AUDIT-TRANSITIVE-AC06. The walk starts at each direct module's
    `path@<go.mod version>` node and follows the graph edges node by node.

    Args:
        text: The `go mod graph` output (`<from> <to>` per line).
        direct: The direct module paths mapped to their go.mod versions.
        indirect: The `// indirect` module paths.

    Returns:
        Each indirect module mapped to the sorted direct paths whose node
        reaches a node of that module's path (`[]` when none does).

    Raises:
        ValueError: When the walk visits more than `LOCK_TREE_MAX_EDGES` edges.
    """
    edges: dict[str, list[str]] = {}
    for line in text.splitlines():
        words = line.split()
        if len(words) == 2:
            edges.setdefault(words[0], []).append(words[1])
    starts = {path: [f"{path}@{version}"] for path, version in direct.items()}
    tree = _walk(starts, lambda node: edges.get(node, []), _go_node)
    via: dict[str, set[str]] = {module: set() for module in indirect}
    for (path, _version), parents in tree.items():
        if path in via:
            via[path] |= parents
    return {module: sorted(parents) for module, parents in via.items()}
