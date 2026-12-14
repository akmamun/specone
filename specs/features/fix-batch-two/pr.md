feat(FIX-BATCH-TWO): small fixes and improvements found while building v0.22.0

## What changed

- `testrun --skip-proven` with a non-verify phase exits 2 before the test-command check and records nothing (amends DONE-LEAN-AC02's order only).
- No skill splits an inline code span across lines (30 spans joined in 11 skills + 11 portable copies; same words); a test checks every copy.
- `specone.testrun/1` requires exactly one shape (`run`, or `skipped` + `proof`); the test schema checker supports `oneOf`.
- Tests: HARDENING-AC03 tests run once (helper base class); the NEXT-HINT "in Claude Code" check reads the closing sentence only.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-TWO-AC01 | The phase rule comes first | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC02 | Shown commands stay on one line | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC03 | Shared test helpers do not rerun tests | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC04 | The Claude Code check reads the right sentence | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC05 | The testrun schema requires exactly one shape | `plugin/cli/tests/test_fix_batch_two.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-14T05:16:53Z |
| green | `make -C ../.. test` | 0 | 2026-12-14T05:29:46Z |
| green | `make -C ../.. test` | 0 | 2026-12-14T05:33:10Z |
| green | `make -C ../.. test` | 0 | 2026-12-14T05:37:44Z |

Verify: `make -C ../.. check` passes; the spec's test was `skipped: proven` by DONE-LEAN's `--skip-proven` (a clean passing green run at HEAD); `specone validate --require-tests` clean; spec sync: no mismatches.

## Review

6 findings: minor 4, nit 2; by lens: spec-compliance 5, task 1; security: none. Fixed 4, open 2 (both minor: a duplicate test constant already removed from the test file, and the ARCHITECTURE.md schema keyword list, outside this change). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-14-fix-batch-two.md](changes/2026-12-14-fix-batch-two.md)
