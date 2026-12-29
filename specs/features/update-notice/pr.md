feat(UPDATE-NOTICE): specone tells the user when a newer release is out

## What changed

- UPDATE-NOTICE-AC05: when the update check has failed on 3 or more days, `specone next` shows one line with the cause (certificate, network, GitHub limit or other), a link to the fix and the way to turn the check off. The line shows on one day a week and is gone after a check that works.
- UPDATE-NOTICE-AC01: after a failed check, specone asks again after 4 hours instead of 24.
- UPDATE-NOTICE-AC04: the notice names `specone upgrade`, or `.specone/bin/specone upgrade` when the project's launcher runs that install. A plugin without such a launcher still gets the two `claude plugin` commands.
- UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03: the texts name `specone upgrade`, which the off switches do not stop, and the new line.
- Two fixes from the review: a version with a very long number no longer ends `specone next` with an error, and a failed cache write leaves no temporary file behind.
- `docs/install.md` has a new section, "Update check fails". The JSON schema has the optional field `check_failed`.

Known limits:

- Not tested: a real failed check over several days. The tests set the clock and the cache.
- Not tested: the certificate fix for Python from python.org on a real Mac. Not tested: Windows. No run on Windows is recorded for this change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | Check GitHub at most once a day, sooner after a failure | `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_update_notice_failures.py` |
| UPDATE-NOTICE-AC02 | The user or CI can turn it off | `plugin/cli/tests/__init__.py`, `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_upgrade_cmd.py` |
| UPDATE-NOTICE-AC03 | One notice line; the next step is unchanged | `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_update_notice_skills.py` |
| UPDATE-NOTICE-AC04 | The notice names `specone upgrade` | `plugin/cli/tests/test_install_dist.py`, `plugin/cli/tests/test_update_notice_failures.py` |
| UPDATE-NOTICE-AC05 | Repeated failures are shown | `plugin/cli/tests/test_update_notice_failures.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=UPDATE-NOTICE` | 2 | 2026-12-29T11:19:23Z (59.7 s) |
| green | `make -C ../.. test-spec SPEC=UPDATE-NOTICE` | 0 | 2026-12-29T11:21:15Z (53.1 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 13 findings; by severity: blocker 0, major 2, minor 6, nit 5; by lens: security 3, spec-compliance 10; open 0, fixed 13, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-update-notice.md](changes/2026-12-29-update-notice.md)
