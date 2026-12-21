---
id: CI-QUEUE-MACOS
title: The merge queue does not wait on macOS runners
status: draft
owner: akmamun
app: cli
code: [.github/workflows/ci.yml]
tests: [plugin/cli/tests/test_ci_queue_macos.py]
depends_on: []
last_reviewed: 2026-12-21
---

# The merge queue does not wait on macOS runners

## Purpose

The merge queue re-runs CI before it merges a pull request. Twice during the v0.30.0 release its macOS test job waited 15 minutes for a GitHub macOS runner, was cancelled without running a test, and dropped the pull request from the queue. The pull request checks already run the macOS tests on the same code, so the queue need not wait on a macOS runner again.

## Users and scenarios

- A maintainer enqueues a pull request whose checks passed; the queue merges it without waiting for a macOS runner.
- A contributor opens a pull request; the macOS and Windows tests still run on it as before.

## Requirements

- When CI runs for a `merge_group` event, the system shall leave the macOS job out of the `os-tests` matrix.
- When CI runs for a `pull_request` event, the system shall run `os-tests` on macOS and Windows as before.

## Acceptance criteria

### CI-QUEUE-MACOS-AC01: The merge queue runs no macOS os-tests job

- **Given** `.github/workflows/ci.yml`
- **When** its `os-tests` job is read
- **Then** its matrix still lists `macos-latest` and `windows-latest`, and its `exclude` drops `macos-latest` only when `github.event_name` is `merge_group` (an expression on the event name), so a `pull_request` run keeps both jobs and a `merge_group` run has only the Windows job; a comment in the job says why

## Constraints and non-goals

- No change to the merge-queue ruleset, the other jobs, or the Windows job.
- The `review-smoke` macOS job is out of scope (it does not run in the merge queue).
- Residual risk, accepted: the merged result is not re-tested on macOS; the pull request run tested the same code.

## Glossary

## Open questions

## History

- 2026-12-21: Created.
