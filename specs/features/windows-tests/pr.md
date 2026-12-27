fix(WINDOWS-TESTS): three v0.33 test modules pass on Windows

## What changed

- WINDOWS-TESTS-AC01: the install-check, run-lock and clean-run tests are portable to Windows. Test changes only; no shipped behavior changed.
- Fake home set through both `HOME` and `USERPROFILE`; run-lock command runs from a program file; the clean-run test releases the checkout lock it kept, after asserting it is held.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| WINDOWS-TESTS-AC01 | The three test modules pass on Windows | `plugin/cli/tests/test_install_check.py`, `plugin/cli/tests/test_agent_loop_lock.py`, `plugin/cli/tests/test_clean_run.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | none: Windows-only failure (no behavior change); red is the v0.33.0 PR's Windows CI run | | |
| green | `make -C ../.. test-spec SPEC=WINDOWS-TESTS` | 0 | 2026-12-26T19:54:05Z (559 s) |
| verify | `make -C ../.. check` | 0 | at f2d350be |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-windows-tests.md](changes/2026-12-27-windows-tests.md)
