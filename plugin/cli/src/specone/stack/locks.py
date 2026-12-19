"""Lockfile readers (spec: CLI-STACK-AC02, AC03).

Each reader returns `{name: version}` for the packages in a lockfile and
raises `ValueError` (or a subclass) on input it cannot read, except
`read_go_sum` (spec: GO-AUDIT-AC01), which returns a set of `(module,
version)` pairs and never raises: lines it cannot read are skipped.
`transitive_packages` (spec: AUDIT-TRANSITIVE-AC01) walks the dependency
tree of an npm v2/v3, uv or Poetry lockfile.
"""

from __future__ import annotations

import json
import posixpath
import re
import tomllib
from collections.abc import Callable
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
    block, section_indent = _pnpm_block(text.splitlines(), importer)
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
            version = _pnpm_version(value) if value.strip() else None
            if version:
                found[package] = version
                package = None
        elif in_section and package and indent == section_indent + 4:
            key, _, value = stripped.partition(":")
            version = _pnpm_version(value) if key == "version" else None
            if version:
                found[package] = version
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


def transitive_packages(name: str, text: str, app_rel: str, direct: set[str]) -> LockTree | None:
    """Lists the locked registry packages an app's direct dependencies pull in.

    Spec: AUDIT-TRANSITIVE-AC01, AC02. The walk starts at each direct
    dependency and follows the lockfile's own dependency lists. The project,
    workspace members and non-registry entries (git, path, URL, link) are
    never listed nor walked through; entries no direct dependency reaches are
    left out.

    Args:
        name: The lockfile name (`package-lock.json`, `uv.lock` or
            `poetry.lock`).
        text: The lockfile text.
        app_rel: The app folder relative to the lockfile's folder (`""` for
            the same folder); used for npm only.
        direct: The app's direct dependency names.

    Returns:
        `(name, version)` of each reachable package (PEP 503 names for
        Python) mapped to the direct dependencies that reach it, or None for
        an npm v1 lock or another lockfile.

    Raises:
        ValueError: When the lockfile cannot be parsed or has the wrong shape.
    """
    if name == "package-lock.json":
        return _npm_tree(text, app_rel, direct)
    if name in ("uv.lock", "poetry.lock"):
        return _toml_tree(name, text, app_rel, direct)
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
