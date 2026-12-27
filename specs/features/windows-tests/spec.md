---
id: WINDOWS-TESTS
title: Three v0.33 test modules pass on Windows
status: active
owner: akmamun
app: cli
code: []
tests: [plugin/cli/tests/test_install_check.py, plugin/cli/tests/test_agent_loop_lock.py, plugin/cli/tests/test_clean_run.py]
depends_on: [INSTALL-DIST, AGENT-LOOP, CLEAN-RUN, CI-WINDOWS-PR]
last_reviewed: 2026-12-27
---

# Three v0.33 test modules pass on Windows

## Purpose

The v0.33.0 release pull request was the first to run both Windows test
shards (CI-WINDOWS-PR), and three test modules written in this batch failed
there. The product code is not at fault: each test leans on a POSIX habit.
The install-check tests set a fake home through `HOME` only, but on Windows
Python reads the home folder from `USERPROFILE`. The run-lock tests pass a
multi-line `python -c` program inside a shell command, which `cmd.exe`
cannot carry. And a clean-run test leaves a checkout lock open in the test
process, so Windows cannot delete the temporary folder. This fix makes the
tests portable so the release can merge.

## Users and scenarios

- A maintainer opens a pull request; both Windows shards pass.

## Requirements

- When the test suite runs on Windows, the system shall pass the
  install-check, run-lock and clean-run tests as it does on Linux and macOS.

## Acceptance criteria

### WINDOWS-TESTS-AC01: The three test modules pass on Windows

- **Given** the CI Windows shards (`os-tests (windows-latest, 1)` and `2`)
- **When** they run `tests.test_install_check`, `tests.test_agent_loop_lock`
  and `tests.test_clean_run`
- **Then** every test in them passes, as on Linux and macOS
- **And** each test still checks the AC it names: the install-check tests
  set the fake home through both `HOME` and `USERPROFILE`, the run-lock
  tests run their command from a program file instead of a multi-line
  `python -c`, and the clean-run test first asserts that the checkout lock
  is still held after the failed removal (CLEAN-RUN-AC04), then releases it
  in cleanup, before the temporary folder is removed
- **And** no test in the three modules is newly skipped on Windows, and the
  number of tests and assertions in each module is the same as before
- **And** each of the three changes carries a comment citing
  WINDOWS-TESTS-AC01 next to it; test names keep their original AC IDs

## Constraints and non-goals

- Test changes only: no product file (`plugin/cli/src/**`, `scripts/**`)
  changes, so no shipped behavior changes. If a product file turns out to
  need a change, stop and ask the owner.
- `make install-check` itself stays POSIX-only, as INSTALL-DIST says
  (Windows not covered). This spec makes only its unit tests portable; it
  does not make the child env set `USERPROFILE`.
- The approved ACs of INSTALL-DIST, AGENT-LOOP and CLEAN-RUN are unchanged;
  their tests keep their AC IDs.
- Proof on Windows is the pull request's CI run; the local check runs on
  macOS.
- Tests: 1-2 per Then/And clause; no new dependency.

## Glossary

- **Shard:** one of the two halves of the test suite that CI runs in
  parallel on Windows.
- **POSIX:** the Unix-style rules Linux and macOS share.
- **Run lock:** the per-worktree file lock of AGENT-LOOP-AC02.
- **Checkout lock:** the lock file a clean run holds while its checkout
  exists (CLEAN-RUN-AC04).
- **cmd.exe:** the Windows command shell that `subprocess` uses with
  `shell=True`.

## Open questions

## History

- 2026-12-27: Created from the v0.33.0 release pull request (#161) CI run:
  both Windows shards failed on these three modules.
- 2026-12-27: Spec review: 5 findings applied (no new skips, the clean-run
  lock assertion first, install-check stays POSIX-only, AC comments, Glossary).
- 2026-12-27: Review sync: the clean-run lock-held check shares that test's
  first assertion, so its assertion count stays at four, as on main.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-windows-tests.md.
