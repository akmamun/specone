feat(CI-DOCS-FAST): A docs-only pull request runs the macOS check on Linux

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-DOCS-FAST-AC01 and CI-DOCS-FAST-AC02: a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to `main` and the manual run; `ci.yml` also runs on a push to `main`.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR. Review fix F3 brought the spec's Constraints line on the merge queue in line with AC01 (the macOS entry skips its steps after checkout in the merge queue); AC text and behavior unchanged. This note closes CI-DOCS-FAST again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-DOCS-FAST-AC01 | The OS runner follows the event and the entry | `plugin/cli/tests/test_ci_docs_fast.py` |
| CI-DOCS-FAST-AC02 | The job says why | `plugin/cli/tests/test_ci_docs_fast.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T16:44:31Z |
| green | `make -C ../.. test-spec SPEC=CI-DOCS-FAST` | 0 | 2026-12-26T00:27:21Z |

## Review

Review: 3 findings; by severity: blocker 0, major 1, minor 0, nit 2; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-docs-fast.md](changes/2026-12-26-ci-docs-fast.md)
