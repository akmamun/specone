# Change note: A docs-only pull request runs the macOS check on Linux (CI-DOCS-FAST)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/ci-docs-fast/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 3 findings; by severity: blocker 0, major 1, minor 0, nit 2; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-DOCS-FAST-AC01 and CI-DOCS-FAST-AC02: a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to `main` and the manual run; `ci.yml` also runs on a push to `main`.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR. Review fix F3 brought the spec's Constraints line on the merge queue in line with AC01 (the macOS entry skips its steps after checkout in the merge queue); AC text and behavior unchanged. This note closes CI-DOCS-FAST again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-DOCS-FAST-AC01 | changed | plugin/cli/tests/test_ci_docs_fast.py |
| CI-DOCS-FAST-AC02 | changed | plugin/cli/tests/test_ci_docs_fast.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers.
- No forced moves.

## Follow-ups

-
