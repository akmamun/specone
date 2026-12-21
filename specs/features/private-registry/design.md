# Design: Keep private-registry packages out of OSV (PRIVATE-REGISTRY)

## Host plan

None.

## Approach

- `stack/locks.py`: `PUBLIC_HOSTS`, `url_host(url)` (host after `user@`, lower-cased, no port; None for a path or a value with no host) and `private_entries(name, text, public, app_rel)`: the `(name, version)` keys of a lockfile's registry entries whose host is not public: npm v1 (`dependencies`, recursive) and v2/v3 (`packages`) `resolved`; yarn v1 `resolved` (a berry `name@npm:` resolution has no host, so it stays public); uv `source.registry` (a path is private); Poetry `legacy` source `url`; Pipfile `index` (else the first `_meta.sources` entry) `url`; an `index` that names no source with a URL counts as private unless it is `pypi`. An entry with no URL stays public. `private_entries` returns `PrivateEntries`: `walk` (each entry's own key, skipped by the walk) and `direct` (plus the folder name of an npm `npm:` alias at the app's own top-level `node_modules` (its `<app_rel>/node_modules` entry wins over the root one), matched against direct dependencies only; `transitive_marks` and `_tree_queries` skip private direct keys, so a public twin is sent and marked transitive).
- `transitive_packages(..., private=frozenset())` threads the set to `_walk`, whose key reads a private key as None, so the walk neither lists nor passes it (the FIX-DEPS-INIT-AC02 path); `_pipfile_tree` skips it.
- `audit.py`: `public_hosts(config)` checks `[audit] public_registries` (list of strings; no scheme, `/`, `:`, `@`, `*` or whitespace; lower-cased) and `go_private(environ)` parses `GOPRIVATE` (`path.Match` patterns on leading path elements; empty items ignored; a malformed one is an error). Both raise `SpeconeError` (exit 1, `specone.error/1`) before `detect` and any OSV call. `_trees(root, detection, public)` reads each app's lockfile once, gets its private keys (`locks.private_entries`), passes them to the walk and returns them; `collect(..., private=..., go_private=...)` lists a direct private dependency or a matching Go module as `"reason": "private registry"` with `"constraint": null`, and sends no query for it.
- Docs: docs/security.md, the `[audit]` row in docs/guide.md, a troubleshooting section; CHANGELOG.

Rejected: reading `.npmrc`/`pip.conf` (they can hold tokens); a sentinel version in `Dependency.resolved` (it would leak into `stack.md`).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/stack/locks.py | `PUBLIC_HOSTS`, `url_host`, `private_entries`, `private` through the walks | PRIVATE-REGISTRY-AC01, PRIVATE-REGISTRY-AC02 |
| plugin/cli/src/specone/audit.py | `public_hosts`, `go_private`, `_trees` private keys, `collect` rows, `run` order | PRIVATE-REGISTRY-AC01, PRIVATE-REGISTRY-AC02, PRIVATE-REGISTRY-AC03, PRIVATE-REGISTRY-AC04 |
| docs/security.md | what is and is not sent | PRIVATE-REGISTRY-AC05 |
| docs/guide.md | `[audit] public_registries` row | PRIVATE-REGISTRY-AC05 |
| docs/troubleshooting.md | every package shows `private registry` | PRIVATE-REGISTRY-AC05 |
| CHANGELOG.md | 0.30.0 entry | PRIVATE-REGISTRY-AC05 |
| docs/cli-json.md | `private registry` reason | PRIVATE-REGISTRY-AC05 |
| specs/features/fix-deps-init/spec.md | History line | PRIVATE-REGISTRY-AC01 |
| specs/features/audit-transitive/spec.md | History line | PRIVATE-REGISTRY-AC01 |
| specs/features/cli-audit/spec.md | History line | PRIVATE-REGISTRY-AC01 |
| plugin/cli/tests/test_private_registry.py | New: AC tests | PRIVATE-REGISTRY-AC01, PRIVATE-REGISTRY-AC02, PRIVATE-REGISTRY-AC03, PRIVATE-REGISTRY-AC04, PRIVATE-REGISTRY-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `urllib.parse`, `re`, `json`, `tomllib` | python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

### 1. Failing tests (plugin/cli/tests/test_private_registry.py)

- [x] 1.1 Write failing tests for AC01 to AC05 through `specone audit --json` with a fake OSV (covers: PRIVATE-REGISTRY-AC01, PRIVATE-REGISTRY-AC02, PRIVATE-REGISTRY-AC03, PRIVATE-REGISTRY-AC04, PRIVATE-REGISTRY-AC05; reuse: audit test helpers (plugin/cli/tests/test_fix_deps_init.py:1))

### 2. Code

- [x] 2.1 Lockfile hosts and the walk (covers: PRIVATE-REGISTRY-AC01, PRIVATE-REGISTRY-AC02; reuse: _walk (plugin/cli/src/specone/stack/locks.py:395))
- [x] 2.2 Audit config, GOPRIVATE, rows and docs (covers: PRIVATE-REGISTRY-AC03, PRIVATE-REGISTRY-AC04, PRIVATE-REGISTRY-AC05; reuse: collect (plugin/cli/src/specone/audit.py:465))
