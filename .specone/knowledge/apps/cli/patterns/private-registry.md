# Patterns from PRIVATE-REGISTRY

## How the audit keeps private-registry packages out of OSV

- Use: `_trees` reads each app's lockfile once and calls `locks.private_entries(name, text, public, app_rel)`, which gives `walk` keys (each entry's own `(name, version)`, skipped by `_walk`) and `direct` keys (plus top-level `npm:` alias folder names). `collect`, `_tree_queries` and `transitive_marks` take the `direct` keys; a private direct dependency becomes a `private registry` row with no constraint. `public_hosts` and `go_private` raise `SpeconeError` before detection. Test through `specone audit --json` with `FakeOsv` and `sent()` (PRIVATE-REGISTRY-AC01..AC04).
- Paths: `plugin/cli/src/specone/stack/locks.py`, `plugin/cli/src/specone/audit.py`, `plugin/cli/tests/test_private_registry.py`

<!-- source: plugin/cli/src/specone/stack/locks.py:378, updated: 2026-12-21 -->
