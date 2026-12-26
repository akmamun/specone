feat(UPDATE-NOTICE): specone tells the user when a newer release is out

## What changed

Review and sync fixes; the ACs did not change in this round (the AC03 text was amended earlier by SKILLS-STALE and re-approved by the owner).

- The 2-second limit now covers the whole update request, name lookup and a slow response body included, so `specone next` never waits much longer than 2 seconds for GitHub (review F1).
- `CI` turns the check off unless it is exactly `false`; `CI=FALSE` now also turns it off, as AC02 says.
- The project-copy notice takes the submodule path only from `.gitmodules`. With no `.gitmodules` entry it no longer guesses a folder and gives the uv/pipx command instead (AC04).
- Test and comment wording follow the AC03 text (review F2, F3).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | Check GitHub at most once a day | plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC02 | The user or CI can turn it off | plugin/cli/tests/__init__.py, plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC03 | One notice line; the next step is unchanged | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/test_update_notice_skills.py |
| UPDATE-NOTICE-AC04 | The update command fits the install | plugin/cli/tests/test_update_notice.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=UPDATE-NOTICE` | 2 | 2.0 s |
| green | `make -C ../.. test-spec SPEC=UPDATE-NOTICE` | 0 | 2.7 s |
| verify | `make -C ../.. check` (through the test slot gate) | VERIFY_EXIT | VERIFY_TIME |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 1, nit 2; by lens: security 1, spec-compliance 2; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-update-notice.md](changes/2026-12-26-update-notice.md)
