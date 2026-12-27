feat(CI-HYGIENE): CI hygiene: docs-only PRs, evals lint, one version everywhere

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CI-HYGIENE-AC02 and CI-HYGIENE-AC03: a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to `main` and the manual run; `ci.yml` also runs on a push to `main`.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR. Review fixes F3 and F4 brought the spec's Purpose, scenario, Requirements and Constraints in line with the amended AC02 and AC03 (Windows test steps on pull requests, macOS skipped in the merge queue, the push to `main`, the matrix OS in step conditions); AC text and behavior unchanged. This note closes CI-HYGIENE again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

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
| green | `make -C ../.. test` | 0 | 2026-12-26T01:41:12Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-hygiene.md](changes/2026-12-26-ci-hygiene.md)
