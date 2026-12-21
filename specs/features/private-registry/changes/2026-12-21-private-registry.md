# Change note: Keep private-registry packages out of OSV (PRIVATE-REGISTRY)

- Spec: specs/features/private-registry/spec.md
- Date: 2026-12-21
- Type: feat
- Commits: fa880472..HEAD on feat/private-registry

## What changed

- AC01: a `package-lock.json` (v1-v3) or yarn v1 `yarn.lock` entry whose `resolved` host is not `registry.npmjs.org` or `registry.yarnpkg.com` is never sent to OSV; a direct one is listed in `not_checkable` by name only (`private registry`, `constraint` null). The walk does not go below a private entry. An `npm:` alias from a private host is kept out under its folder name (the app's own top-level entry first), without hiding a public package with that name and version, which stays checked and marked transitive. URLs with a backslash count as private.
- AC02: the same for `uv.lock` (`source.registry`; a path is private), Poetry `legacy` sources and `Pipfile.lock` (`index`, else the first `_meta.sources` entry; an index with no known URL is private unless it is `pypi`).
- AC03: `[audit] public_registries` adds proxy hosts; a bad value exits 1 with `specone.error/1` before any OSV call; a non-table `audit` key is ignored.
- AC04: Go modules matching `GOPRIVATE` (Go's `path.Match` on leading path elements, one trailing `/` trimmed, empty items ignored) are not sent; a malformed pattern exits 1.
- AC05: docs/security.md (the rule, hosts, config, GOPRIVATE and every limit), the guide's `[audit]` row, a troubleshooting section, docs/cli-json.md and the CHANGELOG. History lines on FIX-DEPS-INIT, AUDIT-TRANSITIVE and CLI-AUDIT.

## Why

`specone audit` sent every locked package name to the public OSV service, also packages from a company's private registry, which can reveal internal package names (docs/proposals/2026-12-21-v030-followups.md item 7; the owner chose to keep them out).

## Review

24 findings over five review rounds (3 major, 13 minor, 8 nit), all fixed, none waived: two real leaks (npm aliases, a GOPRIVATE trailing `/`), Go `path.Match` parity, the Pipfile unknown index, one lockfile read, workspace and alias edge cases, and missing tests.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| PRIVATE-REGISTRY-AC01 | Private npm and yarn entries are not sent | plugin/cli/tests/test_private_registry.py |
| PRIVATE-REGISTRY-AC02 | Private Python entries are not sent | plugin/cli/tests/test_private_registry.py |
| PRIVATE-REGISTRY-AC03 | Proxy hosts can be named public | plugin/cli/tests/test_private_registry.py |
| PRIVATE-REGISTRY-AC04 | GOPRIVATE modules are not sent | plugin/cli/tests/test_private_registry.py |
| PRIVATE-REGISTRY-AC05 | The docs say what is and is not sent | plugin/cli/tests/test_private_registry.py |

## Runs

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T13:56:16Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:02:13Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T14:11:38Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:16:22Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T14:22:59Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:29:03Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T14:35:05Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:39:44Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T14:44:38Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:48:21Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T14:52:28Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T14:55:46Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T15:02:46Z |
