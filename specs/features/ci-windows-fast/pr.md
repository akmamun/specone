feat(CI-WINDOWS-FAST): Faster Windows CI: one queue, biggest first, more workers

## What changed

`scripts/par_tests.py` runs the modules of all projects in one queue, biggest file first, so the slowest module no longer starts last. The Windows `os-tests` job runs 8 workers; other jobs and `make test` keep one per CPU. No test is skipped on Windows.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-WINDOWS-FAST-AC01 | One queue across projects, biggest first | plugin/cli/tests/test_ci_windows_fast.py |
| CI-WINDOWS-FAST-AC02 | The Windows test job uses 8 workers | plugin/cli/tests/test_ci_windows_fast.py, plugin/cli/tests/test_windows.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-21T20:01:04Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-21T20:35:06Z |

Verify: `make -C ../.. check` passed (exit 0, 2026-12-22T08:02:33Z).

## Review

Review: no findings (no `review.sarif`). Design finding F1 (name `run_work` in `design.md`) was fixed before review; 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-ci-windows-fast.md](changes/2026-12-22-ci-windows-fast.md)
