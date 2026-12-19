## How we walk a lockfile's dependency tree

<!-- source: plugin/cli/src/specone/stack/locks.py:299, updated: 2026-12-19 -->

`locks.transitive_packages(name, text, app_rel, direct)` gives `{(name, version): parents}` for npm v2/v3 `package-lock.json`, `uv.lock` and `poetry.lock`, and None for any other lockfile (the app stays direct-only). Every format feeds the one bounded walk `_walk(starts, children, key)`: child lists are cached and capped while built, and the whole walk stops at `LOCK_TREE_MAX_EDGES`, raising ValueError. `audit._trees` turns any read, parse or cap error into a `lock_tree_unreadable` warning, never a crash. A new lockfile format only adds a `children`/`key` pair; it never sends non-registry or workspace entries to OSV.

Paths: plugin/cli/src/specone/stack/locks.py, plugin/cli/src/specone/audit.py
