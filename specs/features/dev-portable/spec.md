---
id: DEV-PORTABLE
title: Make the dev checks and release gate work on more machines
status: draft
owner: TanmoyShome
app: cli
code: [Makefile, .github/workflows/release.yml, evals/seeds/node-test-script/package.json, evals/seeds/node-verify-scripts/package.json, evals/implement/09-green-retry-limit.toml, evals/README.md]
tests: [plugin/cli/tests/test_dev_portable.py]
depends_on: [CI-QUEUE-LINUX]
last_reviewed: 2026-12-28
---

# Make the dev checks and release gate work on more machines

## Purpose

The 2026-12-28 code review ran the checks on a Mac with the repository in
a folder whose path has a space. `make check` failed with unclear errors,
because the tools' paths and the tests' fake programs cannot hold a space.
On Node 26.4, `node --test src/todos/` no longer runs a folder, so the
Node seeds fail. And a release can go out before the macOS tests on `main`
have passed, because the release workflow never checks them.

## Users and scenarios

- A contributor whose clone sits in a path with a space gets one clear
  message instead of many failed tests.
- A contributor on the newest Node 26 gets passing seed tests.
- The owner cannot publish a release that macOS has not tested.

## Requirements

- When the repository path has a space, the system shall stop `make`
  with a message that says to move it.
- When a Node seed runs its tests, the system shall name the test files
  in a form that works on Node 22 to 26.4.
- When a release tag is pushed, the system shall stop the release unless
  `os-tests (macos-latest)` passed on the tagged commit.

## Acceptance criteria

### DEV-PORTABLE-AC01: A path with a space stops `make` with one message

- **Given** the repository in a folder whose path has a space
- **When** a developer runs `make setup`, `make check` or `make test`
- **Then** `make` prints `the repository path has a space; move the
  repository to a path without spaces` and exits with a nonzero code
  before it runs any tool
- **And** in a path without a space, every target works as before

### DEV-PORTABLE-AC02: The Node seeds run on Node 26.4

- **Given** the Node seeds and the eval scenarios that name their test
  command
- **When** the test command runs
- **Then** it is `node --test src/todos/*_test.js`, which runs the seed's
  tests on Node 22 to 26.4

### DEV-PORTABLE-AC03: A release needs a passing macOS run

- **Given** a pushed release tag
- **When** the release workflow's preflight job runs
- **Then** it reads the check runs of the tagged commit and stops with an
  error unless `os-tests (macos-latest)` finished with `success`
- **And** the job's token has only the `checks: read` and
  `contents: read` permissions it needs

## Constraints and non-goals

- No new dependency and no new CI action.
- Not covered: making the tests themselves work in a path with a space.
  The kernel cannot run a `#!` line that holds a space.

## Open questions

## History

- 2026-12-28: Created from the 2026-12-28 code review.
