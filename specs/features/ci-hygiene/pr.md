feat(CI-HYGIENE): CI hygiene: docs-only PRs, evals lint, one version everywhere

## What changed

Docs-only pull requests no longer wait for the macOS and Windows test steps: a new `changes` job runs `scripts/ci_changes.py`, and `os-tests` skips its test steps (but still runs and reports, so the required checks never block). The merge queue, pushes and any git error run everything. `make lint` and `make format` now cover `evals/` (E and F rules plus formatting; fixtures left out; 63 files reformatted, no behavior change). A test ties every release-file version and specone release tag in the docs to the CLI version. The example review workflows say how to replace `RELEASE_SHA` instead of a `TODO(owner)`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-HYGIENE-AC01 | Docs-only changes are recognised | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC02 | The OS jobs still report | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC03 | Everything runs outside a readable pull request | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC04 | evals is linted | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC05 | One version everywhere | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC06 | The example workflow has no stale TODO | plugin/cli/tests/test_ci_hygiene.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T10:43:38Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T11:13:05Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 1 major, 4 minor, 0 nit.
- By lens: task 3, spec-compliance 2; security: no findings.
- 4 fixed, 1 open (minor, resolved by the reworded constraint), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-ci-hygiene.md](changes/2026-12-12-ci-hygiene.md)
