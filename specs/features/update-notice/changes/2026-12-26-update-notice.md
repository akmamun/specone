# Change note: specone tells the user when a newer release is out (UPDATE-NOTICE)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/update-notice/spec.md`
- Commit range: 3eca73295cf4..HEAD (full lane)
- Review: 3 findings; by severity: blocker 0, major 0, minor 1, nit 2; by lens: security 1, spec-compliance 2; open 0, fixed 3, waived 0.

## What changed

Review and sync fixes; the ACs did not change in this round (the AC03 text was amended earlier by SKILLS-STALE and re-approved by the owner).

- The 2-second limit now covers the whole update request, name lookup and a slow response body included, so `specone next` never waits much longer than 2 seconds for GitHub (review F1).
- `CI` turns the check off unless it is exactly `false`; `CI=FALSE` now also turns it off, as AC02 says.
- The project-copy notice takes the submodule path only from `.gitmodules`. With no `.gitmodules` entry it no longer guesses a folder and gives the uv/pipx command instead (AC04).
- Test and comment wording follow the AC03 text (review F2, F3).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01: Check GitHub at most once a day | unchanged | plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC02: The user or CI can turn it off | unchanged | plugin/cli/tests/__init__.py, plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC03: One notice line; the next step is unchanged | unchanged (amended earlier by SKILLS-STALE) | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/test_update_notice_skills.py |
| UPDATE-NOTICE-AC04: The update command fits the install | unchanged | plugin/cli/tests/test_update_notice.py |

## Decisions made during the work

- The AC03 amend from SKILLS-STALE (review F3) was approved by the owner (akmamun) on 2026-12-26.
- `map --fill` left the two test files out of the approved `tests:` list; adding them needs a new approval.
- No waivers, no forced moves, no new dependency.

## Follow-ups

- None.
