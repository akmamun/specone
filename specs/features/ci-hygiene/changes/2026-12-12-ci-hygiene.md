# Change note: CI hygiene: docs-only PRs, evals lint, one version everywhere (CI-HYGIENE)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/ci-hygiene/spec.md`
- Commit range: 6e893cb..HEAD

## What changed

A pull request that changes only docs no longer waits about 14 minutes for
the macOS and Windows test steps. A new `changes` job runs
`scripts/ci_changes.py` (standard library only), which decides from the
changed paths whether the pull request is docs-only. The `os-tests` jobs
still start and report, so the required checks `os-tests (macos-latest)` and
`os-tests (windows-latest)` never block a merge, but they skip their test
steps. The merge queue, pushes, any other event and any git error run every
step; a git error is logged in one line. `make lint` now also checks
`evals/` (ruff rule sets E and F, plus formatting; the fixture projects are
left out), and `make format` formats and fixes it; 63 `evals/` files were
reformatted with no behavior change. A new test checks that every version in
the release files and every specone release tag in the docs equal the CLI
version. The example review workflows no longer carry a `TODO(owner)`; they
say to replace `RELEASE_SHA` with the release tag or its full commit SHA.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-HYGIENE-AC01: Docs-only changes are recognised | new | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC02: The OS jobs still report | new | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC03: Everything runs outside a readable pull request | new | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC04: evals is linted | new | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC05: One version everywhere | new | plugin/cli/tests/test_ci_hygiene.py |
| CI-HYGIENE-AC06: The example workflow has no stale TODO | new | plugin/cli/tests/test_ci_hygiene.py |

## Decisions made during the work

- CLI-WINDOWS-AC03 (amended, owner-approved with CI-HYGIENE): History line
  only, AC text unchanged, following the PROOF-INPUTS and HARDENING
  precedent; the CI-HYGIENE constraint was reworded to match.
- Glossary "Release tag (AC05)": a "since vX.Y.Z" history note and the
  version comment after a pinned third-party action's SHA are not specone
  release tags.
- Owner, verify spec sync: `make format` also runs `ruff check --fix` on
  `evals/` (as for the other folders), and the script prints `code=` to
  stdout when `GITHUB_OUTPUT` is unset (local runs); both noted as
  constraints.
- Review fixes: the test file reuses the `load` helper from
  `test_test_fast.py` instead of a copy (major), `ci_changes.py` logs a git
  error (minor), a test checks the output wiring of the `changes` job.
- No waivers and no forced moves.

## Follow-ups

- Hardening ideas from the security review, for the final audit: a PR that
  changes only `docs/schemas` skips the OS test steps (Linux still runs
  every test); a missing `changes` output would skip rather than run the
  steps (not reachable today; the `== 'true'` condition is approved AC02
  text).
- Local dev tools: ruff 0.17.5 here vs the 0.17.6 pin in
  `requirements-dev.txt`.
- One open minor (F2): resolved by the reworded constraint, but it points at
  an unchanged CLI-WINDOWS line, so it stays open.
