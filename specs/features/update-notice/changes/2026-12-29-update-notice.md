# Change note: specone tells the user when a newer release is out (UPDATE-NOTICE)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/update-notice/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 13 findings; by severity: blocker 0, major 2, minor 6, nit 5; by lens: security 3, spec-compliance 10; open 0, fixed 13, waived 0.

## What changed

This note covers the change after the earlier note `2026-12-26-update-notice.md`.

- UPDATE-NOTICE-AC05: when the update check has failed on 3 or more days, `specone next` shows one line with the cause (certificate, network, GitHub limit or other), a link to the fix and the way to turn the check off. The line shows on one day a week and is gone after a check that works.
- UPDATE-NOTICE-AC01: after a failed check, specone asks again after 4 hours instead of 24.
- UPDATE-NOTICE-AC04: the notice names `specone upgrade`, or `.specone/bin/specone upgrade` when the project's launcher runs that install. A plugin without such a launcher still gets the two `claude plugin` commands.
- UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03: the texts name `specone upgrade`, which the off switches do not stop, and the new line.
- Two fixes from the review: a version with a very long number no longer ends `specone next` with an error, and a failed cache write leaves no temporary file behind.
- `docs/install.md` has a new section, "Update check fails". The JSON schema has the optional field `check_failed`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | changed | `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_update_notice_failures.py` |
| UPDATE-NOTICE-AC02 | changed | `plugin/cli/tests/__init__.py`, `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_upgrade_cmd.py` |
| UPDATE-NOTICE-AC03 | changed | `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_update_notice_skills.py` |
| UPDATE-NOTICE-AC04 | changed | `plugin/cli/tests/test_install_dist.py`, `plugin/cli/tests/test_update_notice_failures.py` |
| UPDATE-NOTICE-AC05 | new | `plugin/cli/tests/test_update_notice_failures.py` |

## Decisions made during the work

- Approval: akmamun approved the five amended ACs on 2026-12-29 (10:24Z).
- Three review rounds, shared with UPGRADE-CMD, found ten findings (F4 to F13); all are fixed. Waivers: none. Forced moves: none.
- This change also amends INSTALL-DIST-AC03: the plugin notice names `specone upgrade`.
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: a real failed check over several days. The tests set the clock and the cache.
- Not tested: the certificate fix for Python from python.org on a real Mac. Not tested: Windows. No run on Windows is recorded for this change.
