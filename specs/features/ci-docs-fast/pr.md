feat(CI-DOCS-FAST): A docs-only pull request runs the macOS check on Linux

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-DOCS-FAST-AC01, CI-DOCS-FAST-AC02. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-DOCS-FAST-AC01 | changed | plugin/cli/tests/test_ci_docs_fast.py |
| CI-DOCS-FAST-AC02 | changed | plugin/cli/tests/test_ci_docs_fast.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T16:44:31Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z (proven by CI-WINDOWS-PR) |

## Review

Review: 2 findings; by severity: blocker 0, major 1, minor 0, nit 1; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-docs-fast.md](changes/2026-12-25-ci-docs-fast.md)
