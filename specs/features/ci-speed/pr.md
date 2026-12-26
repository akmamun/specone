feat(CI-SPEED): Faster CI: quick pull request checks, full checks in the merge queue

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-SPEED-AC01, CI-SPEED-AC02 and CI-SPEED-AC05. A pull request now runs lint, types, the Linux tests and both Windows shards. The macOS entry reports from Linux on pull requests and in the merge queue, and runs for real on a push to `main` and on the manual run. `ci.yml` also runs on a push to `main`. In this round the `mass` comment names the manual run, `CONTRIBUTING.md` states the Windows required-check replacement as AC05 says, and the spec prose matches the amended ACs.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-SPEED-AC01 | A pull request runs the fast checks and the Windows tests | plugin/cli/tests/test_ci_cache.py, plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_ci_docs_fast.py, plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_ci_hygiene.py, plugin/cli/tests/test_ci_queue_macos.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_fetch_release_tag.py, plugin/cli/tests/test_guard_windows.py |
| CI-SPEED-AC02 | The required checks report on both events | plugin/cli/tests/test_check_speed_back.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_windows.py |
| CI-SPEED-AC03 | The Windows tests split over 2 runners | plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_ci_windows_fast.py, plugin/cli/tests/test_ci_windows_pr.py |
| CI-SPEED-AC04 | Older pull request runs are cancelled | plugin/cli/tests/test_ci_queue_linux.py, plugin/cli/tests/test_ci_speed.py |
| CI-SPEED-AC05 | The docs say where each check runs | plugin/cli/tests/test_ci_docs_fast.py, plugin/cli/tests/test_ci_speed.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-SPEED` | 2 | 2026-12-23T09:42:35Z |
| green | `make -C ../.. test-spec SPEC=CI-SPEED` | 0 | 2026-12-26T11:40:35Z |
| verify | `make -C ../.. check` | 0 | 2026-12-26T14:05:34Z |

## Review

Review: 5 findings; by severity: blocker 0, major 0, minor 3, nit 2; by lens: spec-compliance 5; open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-speed.md](changes/2026-12-26-ci-speed.md)
