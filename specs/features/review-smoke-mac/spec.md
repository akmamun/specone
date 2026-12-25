---
id: REVIEW-SMOKE-MAC
title: The review smoke job runs on Linux only
status: active
owner: akmamun
app: cli
code: [.github/workflows/ci.yml, review/README.md, specs/features/smoke-docs/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=REVIEW-SMOKE-MAC
depends_on: [SMOKE-DOCS, CI-QUEUE-LINUX]
last_reviewed: 2026-12-25
---

# The review smoke job runs on Linux only

## Purpose

The `review-smoke` job in `.github/workflows/ci.yml` runs the review Action
for real on pull requests, on `ubuntu-latest` and `macos-latest`, when the
repository variable `SPECONE_REVIEW_SMOKE` is `true`. Its macOS job was
cancelled with no runner on pull request runs 51627587498 and 51637338050,
the same failure CI-QUEUE-LINUX fixed for `os-tests` by running real macOS
tests only on a push to `main` and on the manual run. The owner asked to
move the macOS leg the same way. That cannot work: the Action reviews a
pull request, and on a `push` or `workflow_dispatch` event it stops with
`event 'push' has no pull request to review`
(`review/src/specone_review/run.py` `_sources`). So this change drops the
macOS leg: `review-smoke` runs on `ubuntu-latest` only, still on pull
requests and still behind the variable. The review code keeps macOS
coverage of its Python code: `os-tests (macos-latest)` runs the review
Action's test suite on every push to `main` and on the manual run
(CI-QUEUE-LINUX).

## Expected outcome

| Measure | Before | After |
|---|---|---|
| macOS runner jobs per pull request from `review-smoke` (variable on) | 1, cancelled with no runner twice (runs above) | 0 (AC01) |
| `review-smoke` on Linux for a pull request (variable on) | runs | runs, unchanged (AC01) |
| Review Action tests on macOS | on every push to `main` and the manual run (`os-tests`) | the same, unchanged |

How measured: the workflow tests for AC01 and AC02; after the merge,
`gh run view <id> --json jobs` on a pull request run with the variable on.

## Users and scenarios

- A maintainer turns `SPECONE_REVIEW_SMOKE` on again: each pull request
  runs `review-smoke` on Linux and never waits for a macOS runner.
- A macOS-only bug in the review code shows in `os-tests (macos-latest)` on
  `main` after the merge, as for the CLI (CI-QUEUE-LINUX residual risk).

## Requirements

- When CI runs for a pull request and `SPECONE_REVIEW_SMOKE` is `true`, the
  system shall run `review-smoke` on `ubuntu-latest` only.

## Acceptance criteria

### REVIEW-SMOKE-MAC-AC01: review-smoke runs on Linux only

- **Given** the `review-smoke` job of `.github/workflows/ci.yml`
- **When** a test reads it
- **Then** the job has `runs-on: ubuntu-latest`, no `strategy` key and no
  `matrix`, and no line of the job outside comments contains `macos`,
  ignoring case
- **And** its job-level `if:` is unchanged:
  `${{ vars.SPECONE_REVIEW_SMOKE == 'true' && github.event_name == 'pull_request' }}`
- **And** its steps (checkout with `fetch-depth: 0`, the `./review` step
  with `mode: analyze` and `fail-on: never`, and the output check of
  SMOKE-DOCS-AC01) and its `timeout-minutes: 15` are unchanged

### REVIEW-SMOKE-MAC-AC02: The docs say where the smoke job runs

- **Given** the comment above the `review-smoke` job in `ci.yml` and the
  `review-smoke` paragraph of `review/README.md`
- **When** they are read
- **Then** each says the job runs the Action on Linux on pull requests when
  `SPECONE_REVIEW_SMOKE` is `true`, and that the review tests run on macOS
  in `os-tests` on every push to `main` and on the manual run
- **And** the `ci.yml` comment says why there is no macOS leg: the Action
  needs a pull request event, and a macOS job on pull requests waited for a
  runner and was cancelled; it names REVIEW-SMOKE-MAC
- **And** the `ci.yml` comment still names ACTION-IO-AC01 and still says
  how to turn the job on (set `SPECONE_REVIEW_SMOKE` to `true`)
- **And** neither text contains `Linux and macOS`, `both OSes` or
  `both matrix systems`

## Constraints and non-goals

- Changes SMOKE-DOCS-AC01 by an `Amended by REVIEW-SMOKE-MAC` History line
  in that spec, written by the build, with no AC rewrite and no
  re-approval: "failing the job on both matrix systems" now means the one
  Linux job. Its test for that clause is renamed to say "Linux" and keeps
  its checks.
- GUARD-WINDOWS-AC03 ("`review-smoke` is unchanged") needs no amend: the
  job's `if:` stays the same, so a manual run still skips it.
- The texts "review-smoke stays Linux and macOS" in CLI-WINDOWS and the
  "review-smoke unchanged" lines in CI-SPEED, CI-QUEUE-LINUX and
  CI-WINDOWS-PR are constraints of done specs, not ACs; they get an
  `Amended by REVIEW-SMOKE-MAC` History line each only where the text
  names macOS (CLI-WINDOWS).
- Residual risk: no CI job runs the
  composite action (`./review`) end to end on macOS any more;
  `os-tests (macos-latest)` runs only the review Python tests.
  ACTION-IO-AC01's text is unchanged (it says where the action can run,
  not which CI job proves it); a macOS-only break in the action's setup
  steps would be found by a user or a manual check.
- `review-smoke` is not a required check, so its check name changing from
  `review-smoke (ubuntu-latest)` to `review-smoke` blocks nothing.
- Rejected option: move the macOS leg to `push` on `main` and
  `workflow_dispatch`, as the owner asked (the Action refuses any event
  without a pull request, so that job would always fail).
- Rejected option: teach the Action to pass a `push` event with nothing to
  review and run the macOS leg there (a change to the review Action's
  behavior for a CI smoke run; `os-tests` already tests the review code on
  macOS).
- No change to `check`, `os-tests`, `mass`, the triggers, the concurrency
  rule, the required checks, `release.yml` or `cache-warm.yml`. No new
  dependency. Tests: 1-2 per Then/And clause, reading the workflow as the
  existing CI workflow tests do; no layout checks.

## Glossary

- **`review-smoke`:** the CI job that runs this repository's review Action
  for real, in `mode: analyze`.
- **`os-tests`:** the CI job that runs the CLI and review test suites on
  macOS and Windows.
- **Repository variable:** a GitHub Actions setting (`vars.*`);
  `SPECONE_REVIEW_SMOKE` set to `true` turns `review-smoke` on.
- **Manual run:** a `ci` run started with `gh workflow run ci --ref <branch>`
  (GUARD-WINDOWS-AC03).
- **Leg:** one runner OS of a job's matrix.

## Open questions

## History

- 2026-12-25: Created.
- 2026-12-25: Drafted from the owner's v0.33 request and CI-QUEUE-LINUX's
  follow-up; moving the macOS leg to `push` was checked against the Action
  code and left out (see Purpose).
- 2026-12-25: Spec review applied: AC01 checks parsed lines outside
  comments, ignoring case; AC02 keeps the ACTION-IO-AC01 reference and the
  variable sentence and bans fixed phrases; residual risk for the
  composite action on macOS stated; glossary entries added.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-review-smoke-mac.md.
