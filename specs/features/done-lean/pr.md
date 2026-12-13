feat(DONE-LEAN): the done step needs no second review and verify runs tests once

## What changed

- The done step's own files (`spec.md` with unchanged AC hashes, `pr.md`, `changes/*.md`, `state.json`, `metrics.json`, its pattern file) no longer make the end review stale.
- `specone testrun <id> --phase verify --cmd "<test>" --skip-proven` records nothing and prints `skipped: "proven"` plus the proving run when a passing, clean (`dirty` false) green or verify run of the same command is at HEAD with no later failed run; the done guard accepts that run as the `test` proof. Another phase is a usage error (exit 2).
- The verify skill passes the flag; `docs/cli-json.md` and the `testrun-1` schema describe the skip output. Amends VERIFY-CHECK-AC02/AC03 (approved in the spec).

Stacked on #94 (FIX-BATCH); merge #94 first.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DONE-LEAN-AC01 | Done-step files do not make the review stale | `plugin/cli/tests/test_hardening_batch.py` |
| DONE-LEAN-AC02 | Verify runs the spec's test only when needed | `plugin/cli/tests/test_done_lean.py`, `plugin/cli/tests/test_skill_verify.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-13T17:25:46Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T17:47:14Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T17:54:11Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T17:59:58Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T18:09:46Z |
| red | `make -C ../.. test` | 2 | 2026-12-13T18:14:40Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T18:19:19Z |

Verify: `make -C ../.. check` and `make -C ../.. test` pass (3,240 tests); `specone validate --require-tests` clean; spec sync: no mismatches.

## Review

11 findings, all fixed: major 4, minor 5, nit 2; by lens: task 7, spec-compliance 4; security: none. Open 0, fixed 11, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-14-done-lean.md](changes/2026-12-14-done-lean.md)
