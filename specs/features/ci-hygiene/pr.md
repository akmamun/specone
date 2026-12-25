feat(CI-HYGIENE): CI hygiene: docs-only PRs, evals lint, one version everywhere

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-HYGIENE-AC02, CI-HYGIENE-AC03. CI-HYGIENE-AC02, CI-HYGIENE-AC03 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-HYGIENE-AC01 | No docs-only check is left | `plugin/cli/tests/test_ci_hygiene.py` |
| CI-HYGIENE-AC02 | The OS jobs still report | `plugin/cli/tests/test_ci_hygiene.py` |
| CI-HYGIENE-AC03 | Everything runs outside a pull request and the merge queue | `plugin/cli/tests/test_ci_hygiene.py` |
| CI-HYGIENE-AC04 | evals is linted | `plugin/cli/tests/test_ci_hygiene.py` |
| CI-HYGIENE-AC05 | One version everywhere | `plugin/cli/tests/test_ci_hygiene.py` |
| CI-HYGIENE-AC06 | The example workflow has no stale TODO | `plugin/cli/tests/test_ci_hygiene.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-12T11:10:58Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 1, nit 1; by lens: spec-compliance 2; open 1, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-hygiene.md](changes/2026-12-25-ci-hygiene.md)
