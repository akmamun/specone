feat(UPGRADE-TEST): CI proves an upgrade from the previous release keeps skills, specs and state

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended UPGRADE-TEST-AC04. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPGRADE-TEST-AC01 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC02 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC03 | unchanged | - |
| UPGRADE-TEST-AC04 | changed | plugin/cli/tests/test_upgrade_release.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T23:55:34Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z (proven by CI-WINDOWS-PR) |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-upgrade-test.md](changes/2026-12-25-upgrade-test.md)
