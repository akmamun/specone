feat(UPGRADE-TEST): Constraint names the tag fetch in every workflow job

## What changed

- Spec sync 2026-12-26: a Constraint says every workflow job that runs the
  CLI suite (`release.yml`'s `check` job too) fetches the previous release
  tag before the tests, checked by a test over every workflow; AC04 covers
  `ci.yml` only. No AC text and no code changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPGRADE-TEST-AC01 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC02 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC03 | unchanged | - |
| UPGRADE-TEST-AC04 | unchanged | plugin/cli/tests/test_upgrade_release.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T23:55:34Z |
| green | `make -C ../.. test-spec SPEC=UPGRADE-TEST` | 0 | 2026-12-26T09:34:53Z |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-upgrade-test.md](changes/2026-12-26-upgrade-test.md)
