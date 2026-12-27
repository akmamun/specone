# Design: Three v0.33 test modules pass on Windows (WINDOWS-TESTS)

## Host plan

None.

## Approach

Test-only changes; no product file changes.

- `test_install_check.py`: `InstallCheckTest.check` sets the stand-in real home through both `HOME` and `USERPROFILE` (Windows `Path.home()` reads `USERPROFILE`).
- `test_agent_loop_lock.py`: `RunLockCase.command` writes the program to `command.py` in a new `self.tmp()` folder and returns `<PY> <quoted file>`, so `cmd.exe` never carries a multi-line `python -c`.
- `test_clean_run.py`: `test_CLEAN_RUN_AC02_removal_failure_keeps_result` takes the locks the in-process run added to `checkout._KEPT_LOCKS`, registers a cleanup that closes them (it runs before the temporary folder removal, LIFO), then asserts the lock is still held (CLEAN-RUN-AC04).

Each change has a comment citing WINDOWS-TESTS-AC01.

Rejected: skipping the tests on Windows (AC01: no new skips); changing `scripts/install_check.py` (Constraints: test changes only).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_install_check.py | fake home via HOME and USERPROFILE | WINDOWS-TESTS-AC01 |
| plugin/cli/tests/test_agent_loop_lock.py | command from a program file | WINDOWS-TESTS-AC01 |
| plugin/cli/tests/test_clean_run.py | assert kept lock, release in cleanup | WINDOWS-TESTS-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `specone.checkout._KEPT_LOCKS` | in repo | plugin/cli/src/specone/checkout.py:38 |
| Python `os.path.expanduser` on Windows uses `USERPROFILE` | python >=3.11 | Python docs, os.path.expanduser (3.8 change) |

## New dependencies

None.

## Tasks

### 1. Portable tests (the three test modules)

- [x] 1.1 Make the three test modules portable to Windows; same tests, no new skips, AC01 comments (covers: WINDOWS-TESTS-AC01; reuse: tmp (plugin/cli/tests/test_workflow.py:147))
