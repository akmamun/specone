# Change note: CI proves an upgrade from the previous release keeps skills, specs and state (UPGRADE-TEST)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/upgrade-test/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended UPGRADE-TEST-AC04. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes UPGRADE-TEST again on that work, with an end review of this spec at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPGRADE-TEST-AC01 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC02 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC03 | unchanged | - |
| UPGRADE-TEST-AC04 | changed | plugin/cli/tests/test_upgrade_release.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
