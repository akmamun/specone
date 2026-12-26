---
id: CI-DOCS-FAST
title: A docs-only pull request runs the macOS check on Linux
status: active
owner: akmamun
app: cli
code: []
tests: []
depends_on: [CI-QUEUE-MACOS, CI-HYGIENE, CI-DEDUP, CI-FAST, CI-CACHE]
last_reviewed: 2026-12-25
---

# A docs-only pull request runs the macOS check on Linux

## Purpose

Branch protection requires the `os-tests (macos-latest)` check in `.github/workflows/ci.yml`. On a docs-only pull request (`scripts/ci_changes.py` gives `code=false`) every step after checkout is skipped, yet the job still waits for a free macOS runner. On PR #150 (docs only) it waited 15 minutes for a macOS runner with every test step skipped. In the merge queue the macOS entry already runs on `ubuntu-latest` (CI-QUEUE-MACOS-AC01). This spec does the same for a docs-only pull request, so the check reports in seconds; a pull request that changes code still runs on macOS, and any doubt still means code. CI-SPEED later extended this to every pull request. Since CI-QUEUE-LINUX and CI-WINDOWS-PR, the macOS entry runs on Linux with its steps skipped on a pull request and in the merge queue, and for real on a push to `main` and on the manual run; the Windows entries always run on `windows-latest`.

## Users and scenarios

- A maintainer opens a pull request: the macOS check reports without a macOS runner; the Windows shards run on Windows.
- The pull request enters the merge queue: the macOS check again reports from Linux; the Windows shards run on Windows.
- A commit lands on `main`, or the owner starts a manual run: the macOS entry runs on macOS.

## Requirements

- When a pull request or the merge queue runs CI, the system shall run the macOS `os-tests` entry on `ubuntu-latest` with its steps after checkout skipped (CI-QUEUE-LINUX, CI-WINDOWS-PR).
- When the workflow runs on any other event, or for a Windows entry, the system shall run the entry on its `matrix.os`.

## Acceptance criteria

### CI-DOCS-FAST-AC01: The OS runner follows the event and the entry

- **Given** `.github/workflows/ci.yml`
- **When** its `os-tests` job is read
- **Then** its `runs-on` is exactly `${{ matrix.os == 'macos-latest' && (github.event_name == 'pull_request' || github.event_name == 'merge_group') && 'ubuntu-latest' || matrix.os }}` (whitespace normalized; CI-QUEUE-LINUX, CI-WINDOWS-PR)
- **And** every step after checkout has the same condition, `matrix.os != 'macos-latest' || (github.event_name != 'pull_request' && github.event_name != 'merge_group')`, so the runner and the steps always agree
- **And** evaluated for each case, it gives: the macOS entry on `pull_request` or `merge_group` → `ubuntu-latest`, every step after checkout skipped
- **And** a Windows entry on any event, and the macOS entry on any other event (`push`, `workflow_dispatch`, `schedule`) → `matrix.os`, steps run
- **And** `os-tests` has no `name:` key and no `exclude`, and `timeout-minutes` is unchanged, so the checks are still named `os-tests (macos-latest)`, `os-tests (windows-latest, 1)` and `os-tests (windows-latest, 2)` when they run on `ubuntu-latest` (CI-SPEED-AC01, CI-SPEED-AC02)

### CI-DOCS-FAST-AC02: The job says why

- **Given** the `os-tests` job
- **When** its comment is read
- **Then** the comment contains "pull request", "Linux" and "fail closed" (case-insensitive) and names CI-DOCS-FAST and CI-SPEED
- **And** it says the merge queue reports `os-tests (macos-latest)` from a Linux runner, so it never waits for a macOS runner (CI-QUEUE-LINUX, CI-SPEED-AC05)

## Constraints and non-goals

- CI-QUEUE-MACOS keeps its AC and Requirement text and gets a History line (owner decision, D0034: done ACs are frozen): "Changed by CI-DOCS-FAST (owner-approved, docs/proposals/2026-12-22-v032-plan.md C3): a docs-only pull request also runs the macOS entry on ubuntu-latest; test_ci_queue_macos.py now expects the CI-DOCS-FAST expression."
- The `runs-on` tests of CI-QUEUE-MACOS, CI-FAST (AC01) and CI-CACHE (AC02) are updated to the AC01 expression. CI-CACHE still reads both runners for the macOS entry (`macos-latest` and `ubuntu-latest`), so the warm-cache matrix check is unchanged. Any other `runs-on` that contains `github.` or `needs.` fails those tests (the `needs.` rejection is new in `test_ci_cache.py`). CI-FAST and CI-CACHE get a History line: tests changed, AC text unchanged.
- Since CI-SPEED there is no `changes` job and no `scripts/ci_changes.py` (CI-HYGIENE-AC01): the runner and the step conditions read only the event name, so they cannot disagree. The merge queue runs every step except the macOS entry's steps after checkout, which run on a push to `main` and the manual run (CI-QUEUE-LINUX).
- `ci.yml` runs on `pull_request`, `merge_group`, a `push` to `main` (CI-QUEUE-LINUX) and `workflow_dispatch` (GUARD-WINDOWS-AC03). On `push` and `workflow_dispatch` every entry runs on its `matrix.os`. The CI-FAST-AC03 and CI-CACHE-AC01 tests pin `on:` to exactly these four triggers.
- The Windows entries first stayed on `windows-latest` (owner decision, plan item C3 covered only macOS); CI-SPEED moved them to `ubuntu-latest` for pull requests, and CI-WINDOWS-PR moved them back to `windows-latest` on every event, as AC01 says.
- The `check` and `mass` jobs, the `review-smoke` workflow, branch protection and the merge-queue ruleset are out of scope.
- Residual risk, accepted: a pull request and the merge queue run no macOS tests; a macOS-only failure is first seen on `main` after the merge (CI-QUEUE-LINUX).
- Expected result, measured after merge (not by a test): on the next pull request every required check reports and each `os-tests` entry finishes in under 2 minutes.
- No new dependency.

## Glossary

- **Docs-only pull request**: one `scripts/ci_changes.py` reports with `code=false`.
- **Merge queue**: GitHub re-tests a pull request as a `merge_group` event before merging it.
- **Required check**: a check name that branch protection must see pass.
- **Runner**: the GitHub-hosted machine a job runs on.
- **Fail closed**: on any doubt, run the tests on macOS.
- **The `changes` job**: the CI job that runs `scripts/ci_changes.py` and outputs `code`.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-22: Created (v0.32 plan item C3).
- 2026-12-22: Revised after spec review: exact `runs-on` expression, all cases listed, check name kept, Windows reason, AC03 moved to Constraints (ID retired).
- 2026-12-23: Amended by CI-SPEED-AC01/AC05: CI-DOCS-FAST-AC01, CI-DOCS-FAST-AC02: `os-tests` runs on Linux for every pull request, not only docs-only ones, and on `matrix.os` in the merge queue; the matrix gains 2 Windows shards. Applies only through `specone amend` after the owner approves CI-SPEED. AC text unchanged.
- 2026-12-23: CI-DOCS-FAST-AC01 and AC02 amended by CI-SPEED-AC01/AC05: `os-tests` runs on Linux, steps skipped, for every pull request, not only docs-only ones, and on `matrix.os` in the merge queue; the matrix gains 2 Windows shards.
- 2026-12-23: CI-DOCS-FAST-AC01, CI-DOCS-FAST-AC02 amended: CI-SPEED-AC01/AC05: os-tests runs on Linux, steps skipped, for every pull request and on matrix.os in the merge queue
- 2026-12-23: Purpose, scenarios, Requirements and Constraints updated to the amended ACs (v0.32 final audit): no `changes` job or `scripts/ci_changes.py`; every pull request runs the OS entries on Linux with steps skipped. AC text unchanged.
- 2026-12-24: Done (full lane); change note changes/2026-12-24-ci-docs-fast.md.
- 2026-12-25: Amended by CI-WINDOWS-PR: CI-DOCS-FAST-AC01, CI-DOCS-FAST-AC02 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.
- 2026-12-25: Done (full lane), amended AC01, AC02 (CI-WINDOWS-PR); change note changes/2026-12-25-ci-docs-fast.md.
- 2026-12-26: Constraints line on the merge queue updated to AC01 (review fix F3): the macOS entry skips its steps after checkout in the merge queue. AC text unchanged.
