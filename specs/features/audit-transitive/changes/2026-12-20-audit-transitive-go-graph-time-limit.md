# Change note: The Go graph run has one time limit and leaves no process behind (AUDIT-TRANSITIVE)

- Type: fix
- Date: 2026-12-20
- Spec: `specs/features/audit-transitive/spec.md`
- Commit range: main..fix/audit-transitive
- Earlier note: [2026-12-20-audit-transitive-go-graph-limit.md](2026-12-20-audit-transitive-go-graph-limit.md)

## What changed

- Reading the `go mod graph` output and waiting for `go` to exit share one 30-second deadline, so a slow `go` that never exits no longer holds the audit up to 60 seconds (F31).
- A `go` that specone kills is waited for, for at most 1 second, so it leaves no finished process behind (F32).
- The read-time line count also counts lines that end in a lone `\r`, matching how the graph is parsed (F33).
- The fake `go` process in the tests lost its unused members (F28).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC08 | new | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner, 2026-12-20: fix F28, F31, F32 and F33 now and release them.
- Review: no blocker or major; F28, F31, F32, F33 fixed. New nit F35 (test comment) fixed. Nit F34 left open: the bounded reap wait (up to 1 s) after the kill can add 1 s past the 30-second limit when a kill does not take effect at once.

## Follow-ups

- F34.
