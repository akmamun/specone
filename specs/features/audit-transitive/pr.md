fix(AUDIT-TRANSITIVE): one time limit for the Go graph run, reap a killed go

## What changed

- Reading the `go mod graph` output and waiting for `go` to exit share one 30-second deadline, so a slow `go` that never exits no longer holds the audit up to 60 seconds (F31).
- A `go` that specone kills is waited for, for at most 1 second, so it leaves no finished process behind (F32).
- The read-time line count also counts lines that end in a lone `\r` (F33).
- The fake `go` process in the tests lost its unused members (F28).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC08 | The Go graph run has one time limit and leaves no process behind | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T05:11:26Z (174 s) |
| green | `make -C ../.. test` | 0 | 2026-12-20T05:20:15Z (161 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-20T06:16:56Z (270 s) |

## Review

- This round: F28, F31, F32, F33 fixed; new nit F35 fixed; nit F34 open (the bounded 1-second reap wait can add 1 s past the 30-second limit when a kill does not take effect at once).
- Whole spec: 0 blocker, 4 major, 23 minor, 8 nit; open 1, fixed 33, accepted 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-audit-transitive-go-graph-time-limit.md](changes/2026-12-20-audit-transitive-go-graph-time-limit.md)
