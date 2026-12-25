# Change note: CI fetches only the previous release tag for the upgrade tests (CI-FETCH-TAGS)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/ci-fetch-tags/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-FETCH-TAGS-AC01. CI-FETCH-TAGS-AC01 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes CI-FETCH-TAGS again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-FETCH-TAGS-AC01 | changed | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC02 | unchanged | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC03 | unchanged | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC04 | unchanged | plugin/cli/tests/test_upgrade_release.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
