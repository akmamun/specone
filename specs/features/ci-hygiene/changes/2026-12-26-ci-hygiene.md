# Change note: CI hygiene: docs-only PRs, evals lint, one version everywhere (CI-HYGIENE)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/ci-hygiene/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-HYGIENE-AC02 and CI-HYGIENE-AC03: a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to `main` and the manual run; `ci.yml` also runs on a push to `main`.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR. Review fixes F3 and F4 brought the spec's Purpose, scenario, Requirements and Constraints in line with the amended AC02 and AC03 (Windows test steps on pull requests, macOS skipped in the merge queue, the push to `main`, the matrix OS in step conditions); AC text and behavior unchanged. This note closes CI-HYGIENE again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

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
- No waivers.
- No forced moves.

## Follow-ups

-
