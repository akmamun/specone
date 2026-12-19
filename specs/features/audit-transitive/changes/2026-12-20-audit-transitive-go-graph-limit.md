# Change note: The Go graph output is read with a byte limit (AUDIT-TRANSITIVE)

- Type: fix
- Date: 2026-12-20
- Spec: `specs/features/audit-transitive/spec.md`
- Commit range: main..fix/audit-transitive
- Earlier note: [2026-12-19-audit-transitive-lockfiles.md](2026-12-19-audit-transitive-lockfiles.md)

## What changed

- `go mod graph` output is read in chunks by a reader thread. Past 16 MiB or `LOCK_TREE_MAX_EDGES` lines, specone ends `go`, keeps nothing more and warns `go_graph_unavailable`.
- The 30-second limit holds by the clock, also when a child of `go` keeps the output pipe open.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC07 | new | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner, 2026-12-20: fix F21 now and ship it in a re-tagged v0.28.0.
- Review: round 1 found 5 (2 major: line limit only after reading, a time-limit test that passed without the timer), all fixed. Round 2: no blocker or major; 2 minor and 2 nit left open (F28 unused fake members, F31 time limit can reach 2 x 30 s in one rare case, F32 killed `go` not reaped until exit, F33 the read-time line count sees only `\n`).

## Follow-ups

- F28, F31, F32, F33.
