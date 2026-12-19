fix(AUDIT-TRANSITIVE): read the Go graph output with a byte limit

## What changed

- `go mod graph` output is read in chunks by a reader thread; past 16 MiB or `LOCK_TREE_MAX_EDGES` lines, `go` is ended and the app gets `go_graph_unavailable`.
- The 30-second limit holds by the clock, also when a child of `go` keeps the pipe open.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC07 | The Go graph output is read with a byte limit | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 |
| green | `make -C ../.. test` | 0 |

## Review

Round 1: 5 findings (2 major, 3 minor), fixed. Round 2: 2 minor and 2 nit open (F28, F31, F32, F33). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-audit-transitive-go-graph-limit.md](changes/2026-12-20-audit-transitive-go-graph-limit.md)
