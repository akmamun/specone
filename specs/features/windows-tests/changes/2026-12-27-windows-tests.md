# Change note: Three v0.33 test modules pass on Windows (WINDOWS-TESTS)

- Type: fix
- Date: 2026-12-27
- Spec: `specs/features/windows-tests/spec.md`
- Commit range: 32dd108b..fix/windows-tests (merge base with main: 3eca7329, which also holds the rest of v0.33)
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

- WINDOWS-TESTS-AC01: the install-check, run-lock and clean-run tests now pass on the Windows CI shards. Test changes only; no shipped behavior changed.
- The install-check tests set the fake home through both `HOME` and `USERPROFILE`.
- The run-lock tests run their command from a program file instead of a multi-line `python -c`.
- The clean-run removal-failure test asserts the checkout lock is still held (CLEAN-RUN-AC04), then releases it in cleanup before the temporary folder is removed. Its assertion count stays at four.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| WINDOWS-TESTS-AC01 | new | `plugin/cli/tests/test_install_check.py`, `plugin/cli/tests/test_agent_loop_lock.py`, `plugin/cli/tests/test_clean_run.py` |

## Decisions made during the work

- Moves to reviewing were marked no behavior change: the failure is Windows-only, so proof on Windows is the pull request's CI run; the local check ran on macOS.
- Review sync: the lock-held check shares the clean-run test's first assertion, so the assertion count matches main. One nit (History said "five") was fixed. Waivers: none. Forced moves: none.

## Follow-ups

- Confirm both Windows shards pass on the v0.33.0 release pull request.
