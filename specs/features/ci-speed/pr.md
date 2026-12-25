feat(CI-SPEED): Faster CI: quick pull request checks, full OS tests in the merge queue

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-SPEED-AC01, CI-SPEED-AC02, CI-SPEED-AC05. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-SPEED-AC01 | changed | plugin/cli/tests/test_ci_cache.py, plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_ci_docs_fast.py, plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_ci_hygiene.py, plugin/cli/tests/test_ci_queue_macos.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_fetch_release_tag.py |
| CI-SPEED-AC02 | changed | plugin/cli/tests/test_check_speed_back.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_windows.py |
| CI-SPEED-AC03 | unchanged | plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_ci_windows_fast.py, plugin/cli/tests/test_ci_windows_pr.py |
| CI-SPEED-AC04 | unchanged | plugin/cli/tests/test_ci_queue_linux.py, plugin/cli/tests/test_ci_speed.py |
| CI-SPEED-AC05 | changed | plugin/cli/tests/test_ci_docs_fast.py, plugin/cli/tests/test_ci_speed.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-SPEED` | 2 | 2026-12-23T09:42:35Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z (proven by CI-WINDOWS-PR) |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-speed.md](changes/2026-12-25-ci-speed.md)
