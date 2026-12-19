fix(CLI-TRACE): cancelled specs need no tests

## What changed

New CLI-TRACE-AC06: a spec in state `cancelled` gets no `untested_ac` issue in any `specone validate` run, so `specone validate --require-tests` no longer fails on cancelled specs (DONE-LESSON, REDACT-PATHS). Its ACs stay defined (no `unknown_ac`); an unreadable state file counts as not cancelled. The FAST-STATUS sequence golden is recaptured for the two validate reads after its cancel step.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-TRACE-AC01 | Test file discovery | `plugin/cli/tests/test_trace.py` |
| CLI-TRACE-AC02 | Hyphen and underscore forms | `plugin/cli/tests/test_trace.py` |
| CLI-TRACE-AC03 | Unknown and untested ACs | `plugin/cli/tests/test_trace.py`, `plugin/cli/tests/test_validate.py` |
| CLI-TRACE-AC04 | Trace report | `plugin/cli/tests/test_trace.py` |
| CLI-TRACE-AC05 | Cited Python test file that does not parse | `plugin/cli/tests/test_trace.py` |
| CLI-TRACE-AC06 | Cancelled specs need no tests | `plugin/cli/tests/test_trace.py`, `plugin/cli/tests/test_fast_status.py` |

## Red and green

| Phase | Command | Exit | Commit | Time |
|---|---|---|---|---|
| red | `make -C ../.. test` | 2 (new AC06 test fails on its assertion) | d0775ee5 | 2026-12-19T00:40:17Z |
| green | `make -C ../.. test` | 0 | cd7bf36c | 2026-12-19T00:47:51Z |
| green (last) | `make -C ../.. test` | 0 | e0bb3062 | 2026-12-19T05:08:37Z |
| verify | `make -C ../.. check` | 0 | 56008afd | 2026-12-19T05:11:21Z |

## Review

Findings by severity (whole spec history): blocker 0, major 0, minor 7, nit 5. By lens: spec-compliance 10, security 2. Status: open 1 (F7, minor), fixed 9, accepted 2, waived 0. This fix's rounds: F7 to F12; F8 to F12 fixed, F7 settled by the owner's spec change.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-cli-trace.md](changes/2026-12-19-cli-trace.md)
