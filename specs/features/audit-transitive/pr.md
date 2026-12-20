fix(AUDIT-TRANSITIVE): the wait after killing go ends inside the one time limit

## What changed

- Reading the `go mod graph` output and waiting for `go` to exit stop 1 second (`GO_REAP_TIMEOUT`) before the 30-second limit; the wait after a kill ends by that limit, so the audit waits for `go` at most 30 seconds in all, as AUDIT-TRANSITIVE-AC08 says (F34).
- The `_go_graph` docstring says how the limit is shared (F37); the reserve is a fixed `GO_REAP_TIMEOUT` (F36).
- CHANGELOG: the v0.28.0 date is now 2026-12-20, the re-tag day; PROGRESS: no open follow-ups for AUDIT-TRANSITIVE.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC08 | The Go graph run has one time limit and leaves no process behind | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T06:53:01Z (179 s) |
| green | `make -C ../.. test` | 0 | 2026-12-20T07:01:56Z (212 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-20T07:05:40Z (261 s) |

## Review

- This round: F34 fixed; new minor F36 and nit F37 fixed.
- Whole spec: 0 blocker, 4 major, 24 minor, 9 nit; open 0, fixed 36, accepted 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-audit-transitive-go-reap-in-limit.md](changes/2026-12-20-audit-transitive-go-reap-in-limit.md)
