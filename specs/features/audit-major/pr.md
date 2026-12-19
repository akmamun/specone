docs(AUDIT-MAJOR): name every lockfile the audit reads

## What changed

- `docs/security.md` lists npm v2/v3, pnpm v6+, yarn, uv, Poetry, PDM and Pipfile lockfiles, and Go parents via `go mod graph`.
- The AC03 test compares flattened text.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-MAJOR-AC03 | CI recipe in docs/security.md (reworded) | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 |
| green | `make -C ../.. test` | 0 |

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-audit-major-lockfiles.md](changes/2026-12-19-audit-major-lockfiles.md)
