# Change note: CI hygiene: docs-only PRs, evals lint, one version everywhere (CI-HYGIENE)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/ci-hygiene/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 2 findings; by severity: blocker 0, major 0, minor 1, nit 1; by lens: spec-compliance 2; open 1, fixed 1, waived 0.

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-HYGIENE-AC02, CI-HYGIENE-AC03. CI-HYGIENE-AC02, CI-HYGIENE-AC03 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes CI-HYGIENE again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-HYGIENE-AC01 | unchanged | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC02 | changed | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC03 | changed | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC04 | unchanged | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC05 | unchanged | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC06 | unchanged | plugin/cli/tests/test_ci_hygiene.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
