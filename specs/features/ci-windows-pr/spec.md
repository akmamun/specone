---
id: CI-WINDOWS-PR
title: Windows tests on every pull request
status: active
owner: akmamun
app: cli
code: [.github/workflows/ci.yml, CONTRIBUTING.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=CI-WINDOWS-PR
depends_on: [CI-SPEED, CI-DOCS-FAST, GUARD-WINDOWS, CI-QUEUE-LINUX]
last_reviewed: 2026-12-25
---

# Windows tests on every pull request

## Purpose

Since CI-SPEED, a pull request runs only lint, types and the Linux tests; the Windows tests run in the merge queue or on a manual run. In v0.32 every Windows bug was first seen there, not on the pull request: the merge-queue run 51575885442 failed on both Windows shards, and several fixes were in test files that no path filter would have picked (`d5691e03`: `test_clean_run`, `test_map_fill_branch`, `test_init_conflict_help`, `test_ci_speed`). Each such failure drops the pull request from the queue and costs a fix, a push and a new queue run. This change runs both Windows shards for real on every pull request, with no path filter. They run in parallel with `check`. Windows shard 1 takes longer than `check` (377 to 555 s, about 6.5 to 9.3 min, against about 7 min for `check`), so a pull request run takes as long as shard 1; the owner accepted this cost (History, 2026-12-25). The macOS entry stays on Linux with its steps skipped on a pull request. Expected outcome: no Windows-only failure is first seen in the merge queue.

## Expected outcome

| Measure | Before (v0.32) | After |
|---|---|---|
| Windows-only failures first seen in the merge queue or a manual run | every Windows failure of the batch | 0 |
| Pull request runs that test Windows | 0 | every pull request |
| Pull request wall time against its slowest `check` job | `check` sets it | as long as Windows shard 1 (about 6.5 to 9.3 min), in the median of 10 pull request runs |

How measured: the workflow tests for AC01 and AC02; after merge, `gh run view <id> --json jobs` on the next 10 pull request runs for the job times, and the next batch's merge-queue failures sorted by OS.

## Users and scenarios

- A contributor pushes to a pull request: `check (3.11)`, `check (3.15)` and both Windows shards run for real at the same time; `os-tests (macos-latest)` and `mass` report in seconds with their steps skipped.
- A change breaks only on Windows: the pull request shows the Windows failure before it is queued, and the fix is pushed to the same pull request.
- The contributor pushes again: the older run, with its Windows jobs, is cancelled (CI-SPEED-AC04, unchanged).

## Requirements

- When CI runs for a `pull_request` event to `main`, whatever files it changes, the system shall run both Windows `os-tests` entries on `windows-latest` with every step run.
- When CI runs for a `pull_request` event, the system shall run the macOS `os-tests` entry on `ubuntu-latest` with every step after checkout skipped.

## Acceptance criteria

### CI-WINDOWS-PR-AC01: A pull request runs both Windows shards

- **Given** the `os-tests` job of `.github/workflows/ci.yml`
- **When** its `runs-on` and the `if:` of every step after checkout are evaluated for a `pull_request` event
- **Then** both Windows entries get `windows-latest` with every step run, and the test step runs `python scripts/par_tests.py --jobs 8 --shard K/2 plugin/cli review` with K the entry's shard (CI-SPEED-AC03)
- **And** the macOS entry gets `ubuntu-latest` with every step after checkout skipped
- **And** for every entry the steps after checkout run exactly when the evaluated runner equals `matrix.os`; all those steps carry the same `if:` expression
- **And** the `pull_request` trigger has `branches: [main]` and no `paths` or `paths-ignore`, and `os-tests` has no `needs` and no job-level `if:`, so every pull request runs Windows and all 3 check names report
- **And** `mass` still runs on `ubuntu-latest` with every step after checkout skipped on a pull request (CI-SPEED-AC01)
- **And** evaluated for `merge_group`, `workflow_dispatch`, `push` and any other event (such as `schedule`), each entry gets the same runner and step result as under CI-QUEUE-LINUX-AC02: the macOS entry `ubuntu-latest` with steps skipped on `merge_group` only, else every entry on `matrix.os` with every step run (fail closed)

### CI-WINDOWS-PR-AC02: The docs say a pull request runs Windows

- **Given** the `os-tests` job comment in `ci.yml` and `CONTRIBUTING.md`
- **When** they are read
- **Then** the job comment and the "Where CI runs each check" item say a pull request runs lint, types, the Linux tests and the Windows tests (2 shards), and skips macOS, the fixture matrix, the tool check and the benchmark; each names CI-WINDOWS-PR
- **And** the batch note on the manual run says it tests macOS, which a pull request skips, and still names GUARD-WINDOWS-AC03

## Constraints and non-goals

- Amends approved ACs, each through `specone amend <ID> --source CI-WINDOWS-PR` after this spec is approved (D0034, AMEND-PROOF): CI-SPEED-AC01 (its second And: `os-tests` runs on `matrix.os` for the Windows entries on a pull request; its third And: the `os-tests` step condition is no longer exactly `github.event_name != 'pull_request'`; `mass` keeps it), CI-SPEED-AC05 (a pull request also runs the Windows tests), CI-QUEUE-MACOS-AC01 (its `runs-on` rule: on a pull request only the macOS entry runs on `ubuntu-latest`; the Windows entries run on `windows-latest`), CI-DOCS-FAST-AC01 (the exact `runs-on` text, the shared step condition, and the `pull_request` row: Windows entries get `windows-latest`, steps run), CI-HYGIENE-AC02 (its And on the exact step condition), CLI-HARDENING-AC09 (the exact step condition), CI-FETCH-TAGS-AC01 (its third And: a pull request runs the fetch step on Windows), CLI-WINDOWS-AC03 (its And: the Windows checks no longer report from `ubuntu-latest` on a pull request), UPGRADE-TEST-AC04 (its When: `os-tests` runs the upgrade tests on Windows on a pull request), GUARD-WINDOWS-AC03 (its And "pull request runs are unchanged: they still skip those steps" now holds for macOS and `mass` only; its Then, the manual run of every step on every OS, and its CONTRIBUTING And stay as approved).
- Reverses the GUARD-WINDOWS open-question decision (a manual run instead of Windows on every pull request). The manual run stays, for macOS. GUARD-WINDOWS gets a History line.
- Built after CI-QUEUE-LINUX, in the same batch (v0.33 plan order P3, then P4). The combined `runs-on` gives the macOS entry `ubuntu-latest` on `pull_request` and `merge_group`, and gives each Windows entry `windows-latest` on every event. This spec's tests do not pin the `on:` triggers or the CI-QUEUE-LINUX docs text; `test_ci_queue_macos.py` and the other tests that pin the old expression are updated to the combined one.
- No change to the required checks, the merge-queue ruleset, the Windows test command (CI-SPEED-AC03, CI-WINDOWS-FAST-AC02), `check`, `mass`, `review-smoke`, the concurrency rule (CI-SPEED-AC04) or the merge-queue, push and manual runs (CI-QUEUE-LINUX).
- No path filter (plan P4): a native `paths` filter leaves the required checks pending on a pull request it skips, and a job-level filter needs a new dependency (such as `dorny/paths-filter`). Several v0.32 Windows bugs were in test files a filter would miss.
- Cost, accepted in the plan: 2 Windows runners per pull request run; a newer push cancels the older run, so a busy pull request does not stack Windows jobs.
- macOS stays off pull requests: macOS runners are scarce (CI-QUEUE-MACOS, CI-QUEUE-LINUX) and the Windows shards cover path handling.
- Similar projects run their slow OS legs on every pull request in parallel with lint and Linux tests, and use a merge queue only for the final commit; GitHub's docs say a required check must report on every pull request.
- No new dependency. Tests: 1-2 per Then/And clause, with the expression evaluator of `test_ci_docs_fast.py`; no layout checks.

## Glossary

- **Shard**: one of the 2 halves of the test work list, run on its own Windows runner (CI-SPEED-AC03).
- **Path filter**: a rule that runs a job only when a pull request changes certain files.

## Open questions

## History

- 2026-12-24: Created (v0.33 plan P4, docs/proposals/2026-12-24-v033-plan.md).
- 2026-12-24: Spec review applied: CI-QUEUE-MACOS-AC01 added and CI-DOCS-FAST-AC01, CI-SPEED-AC01 amendments widened; built after CI-QUEUE-LINUX (depends_on); AC01 checks the other events; Requirements 1 and 3 merged; GUARD-WINDOWS decision reversal named.
- 2026-12-25: Owner answer: a pull request run may take as long as Windows shard 1. Correction to the Purpose: shard 1 took 377 to 555 s (6.3 to 9.3 min), not 3 to 7 min, in runs 51575885442, 51629023680, 51631855734, 51635702723, 51635634287, 51623176181 and 51616724015; so the pull request run gets as long as shard 1, longer than `check` (about 7 min). The Expected outcome's wall-time row now reads "a pull request run ends when Windows shard 1 ends (about 6.5 to 9.3 min)". AC text unchanged.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-ci-windows-pr.md.
