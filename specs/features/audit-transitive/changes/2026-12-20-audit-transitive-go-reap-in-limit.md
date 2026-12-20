# Change note: The wait after killing `go` ends inside the one time limit (AUDIT-TRANSITIVE)

- Type: fix
- Date: 2026-12-20
- Spec: `specs/features/audit-transitive/spec.md`
- Commit range: main..fix/audit-transitive
- Earlier note: [2026-12-20-audit-transitive-go-graph-time-limit.md](2026-12-20-audit-transitive-go-graph-time-limit.md)

## What changed

- Reading the `go mod graph` output and waiting for `go` to exit stop 1 second (`GO_REAP_TIMEOUT`) before the 30-second limit; the wait after a kill ends by that limit, so the audit waits for `go` at most 30 seconds in all, as AUDIT-TRANSITIVE-AC08 says (F34).
- The `_go_graph` docstring says how the limit is shared (F37); the reserve is a fixed `GO_REAP_TIMEOUT`, with no extra term only tests used (F36).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC08 | unchanged (code now meets it) | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner, 2026-12-20: fix F34 and every finding left, then re-tag v0.28.0.
- Review: F34 fixed; new minor F36 and nit F37 fixed. No open findings.

## Follow-ups

- None.
