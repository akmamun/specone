feat(CI-QUEUE-MACOS): The merge queue does not wait on macOS runners

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-QUEUE-MACOS-AC01. CI-QUEUE-MACOS-AC01 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-QUEUE-MACOS-AC01 | The macOS check reports from Linux before the merge | `plugin/cli/tests/test_ci_queue_macos.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T17:44:26Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z |

## Review

Review: 5 findings; by severity: blocker 1, major 0, minor 2, nit 2; by lens: security 1, spec-compliance 4; open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-queue-macos.md](changes/2026-12-25-ci-queue-macos.md)
