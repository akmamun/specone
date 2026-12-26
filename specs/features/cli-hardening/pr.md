feat(CLI-HARDENING): CLI hardening from the v0.21.0 audit

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CLI-HARDENING-AC09: a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to `main` and the manual run; `ci.yml` also runs on a push to `main`.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; review fixes F2 to F4 of this close were fixed in their own commits. This note closes CLI-HARDENING again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-HARDENING-AC01 | audit --sarif never overwrites a specone file | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC02 | Damaged specone files give a clean error | `plugin/cli/tests/test_cli_hardening.py`, `plugin/cli/tests/test_hardening.py`, `plugin/cli/tests/test_skill_review.py` |
| CLI-HARDENING-AC03 | Numbers stay finite and capped | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC04 | Bounded reads | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC05 | One-line values in new specs | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC06 | Duplicate spec IDs are refused | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC07 | The config test line lands in its table | `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC08 | Stored run output holds no local paths | `plugin/cli/tests/test_clean_run.py`, `plugin/cli/tests/test_cli_hardening.py`, `plugin/cli/tests/test_skill_verify.py`, `plugin/cli/tests/test_workflow.py` |
| CLI-HARDENING-AC09 | CI runs the OS tests fail closed | `plugin/cli/tests/test_ci_hygiene.py` |
| CLI-HARDENING-AC10 | Tests copy the tracked files | `plugin/cli/tests/git_support.py`, `plugin/cli/tests/test_cli_hardening.py` |
| CLI-HARDENING-AC11 | The Go version is checked | `plugin/cli/tests/test_cli_hardening.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CLI-HARDENING` | 2 | 2026-12-25T11:21:31Z |
| green | `make -C ../.. test-spec SPEC=CLI-HARDENING` | 0 | 2026-12-25T11:29:12Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: security 1, spec-compliance 3; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-cli-hardening.md](changes/2026-12-26-cli-hardening.md)
