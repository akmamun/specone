## How we walk a lockfile's dependency tree

<!-- source: plugin/cli/src/specone/stack/locks.py:328, updated: 2026-12-19 -->

`locks.transitive_packages(name, text, app_rel, direct, resolved=..., extras=...)` gives `{(name, version): parents}` for npm v2/v3 `package-lock.json`, pnpm v6+ `pnpm-lock.yaml`, `yarn.lock` (v1 and berry), `uv.lock`, `poetry.lock` and `pdm.lock`; `Pipfile.lock` gives a flat tree with empty parent sets. It returns None for npm v1 and pnpm below v6 (the app stays direct-only). Every format feeds the one bounded walk `_walk(starts, children, key)`: child lists and keys are cached, `seen` is checked before a key is computed, and the whole walk stops at `LOCK_TREE_MAX_EDGES`, raising ValueError. A format's `children` must not do work the edge count does not see (dedupe repeated specs, index entries once). `audit._trees` turns any read, parse or cap error into a `lock_tree_unreadable` warning (reason cut to 200 characters), never a crash. A new lockfile format only adds a `children`/`key` pair; it never sends non-registry, `exec:` or workspace entries to OSV.

Paths: plugin/cli/src/specone/stack/locks.py, plugin/cli/src/specone/audit.py

## How we name Go parents without network

<!-- source: plugin/cli/src/specone/stack/locks.py:842, updated: 2026-12-19 -->

`audit` runs `go mod graph` only for a Go app with a checked `// indirect` module: list args, no shell, the module folder as cwd, `GO_GRAPH_ENV` (proxy, workspace, VCS, user env file and toolchain switches all off), stderr discarded, 30 s. `locks.go_graph_via` walks `path@version` nodes from each direct module's `go.mod` version with the same `_walk`. A missing tool, error, timeout or over-limit output gives one `go_graph_unavailable` warning per app and `via: []`; the checked modules never change.

Paths: plugin/cli/src/specone/stack/locks.py, plugin/cli/src/specone/audit.py
