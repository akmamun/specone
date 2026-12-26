# Change note: The merge queue does not wait on macOS runners (CI-QUEUE-MACOS)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/ci-queue-macos/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 5 findings; by severity: blocker 1, major 0, minor 3, nit 2; by lens: security 1, spec-compliance 5; open 0, fixed 6, waived 0.

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-QUEUE-MACOS-AC01. CI-QUEUE-MACOS-AC01 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes CI-QUEUE-MACOS again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

Review finding F6 (spec-compliance, minor): the CI-FAST Precondition still said a direct push to `main` is not tested by CI. It was fixed in CI-FAST (its review fix F3): the Precondition now says a push to `main` is tested after it lands. No behavior change.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-QUEUE-MACOS-AC01 | changed | plugin/cli/tests/test_ci_queue_macos.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
