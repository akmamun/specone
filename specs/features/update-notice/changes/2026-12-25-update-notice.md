# Change note: specone tells the user when a newer release is out (UPDATE-NOTICE)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/update-notice/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 2 findings; by severity: blocker 0, major 0, minor 0, nit 2; by lens: security 1, spec-compliance 1; open 2, fixed 0, waived 0.

## What changed

INSTALL-DIST (owner-approved, v0.33) amended UPDATE-NOTICE-AC04. UPDATE-NOTICE-AC04 amended: INSTALL-DIST: the plugin update notice gives `claude plugin marketplace update specone`, then `claude plugin update specone@specone` (`--scope project` for a project install), with the way off a pinned `#dist-v...` install (INSTALL-DIST-AC03, approved by the owner)

The code for the amended text was built, tested and reviewed under INSTALL-DIST; this note closes UPDATE-NOTICE again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | unchanged | plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC02 | unchanged | plugin/cli/tests/__init__.py, plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC03 | unchanged | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/test_update_notice_skills.py |
| UPDATE-NOTICE-AC04 | changed | plugin/cli/tests/test_update_notice.py |

## Decisions made during the work

- The ACs changed through `specone amend` from INSTALL-DIST; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
