---
id: DEV-PORTABLE
title: Make the dev checks and release gate work on more machines
status: active
owner: TanmoyShome
app: cli
code: [Makefile, .github/workflows/release.yml, evals/seeds/node-test-script/package.json, evals/seeds/node-verify-scripts/package.json, evals/implement/09-green-retry-limit.toml, evals/README.md, .github/workflows/ci.yml, docs/decisions/0044-node-26-in-ci.md, docs/decisions/0062-node-seeds-name-test-files.md, docs/decisions/README.md, evals/seeds/todo-important-host-plan/specs/001-todo-important/plan.md, CONTRIBUTING.md, docs/PROGRESS.md]
tests: [plugin/cli/tests/test_dev_portable.py]
depends_on: [CI-QUEUE-LINUX]
last_reviewed: 2026-12-29
---

# Make the dev checks and release gate work on more machines

## Purpose

The 2026-12-28 code review ran the checks on a Mac with the repository in
a folder whose path has a space. `make check` failed with unclear errors,
because the tools' paths and the tests' fake programs cannot hold a space.
The Node seeds run `node --test src/todos/`, and whether Node accepts a
folder there depends on its version (Node 24 does not, D0044). And a release can go out
before the macOS tests on `main` have passed, because the release workflow
never checks them.

## Users and scenarios

- A contributor whose clone sits in a path with a space gets one clear
  message instead of many failed tests.
- A contributor on any Node from 22, on Windows too, gets seed tests that
  really run.
- The owner cannot publish a release that macOS has not tested.

## Requirements

- When the repository path has a space or a character that a shell can read
  as code, the system shall stop `make` with a message that says to move it.
- When a Node seed runs its tests, the system shall use a command that
  finds every test file on Node 22 and newer, through `sh` and `cmd.exe`.
- When a release tag is pushed, the system shall stop the release unless
  `os-tests (macos-latest)` passed on the tagged commit and that commit is on
  the first-parent history of `main`.

## Acceptance criteria

### DEV-PORTABLE-AC01: A path with a space stops `make` with one message

- **Given** the repository in a folder whose path has a space
- **When** a developer runs `make setup`, `make check` or `make test`
- **Then** `make` prints `the repository path has a space; move the
  repository to a path without spaces` and exits with a nonzero code
  before it runs any tool
- **And** when the path has no space but a character that a shell can read
  as code (a tab, a line break or one of ``$ ` " ' \ ; & | < > ( ) * ? [ ]
  { } ! #``), they stop the same way with `the repository path has a
  character that the shell can read as code; move the repository`
- **And** every other target that puts the path in a shell command (such as
  `make coverage` or `make lint`) stops the same way for both cases, so the
  path never becomes shell text
- **And** in any other path, also one with letters such as `é`, every target
  works as before

### DEV-PORTABLE-AC02: The Node seeds name their test files

- **Given** the seeds `node-test-script` and `node-verify-scripts`, the plan
  of the seed `todo-important-host-plan` and the scenario
  `implement/09-green-retry-limit`, which name the `src/todos/` test command
- **When** the test command runs, through `sh` or, on Windows, `cmd.exe`
- **Then** it is `node --test "src/todos/**/*.test.js"
  "src/todos/**/*_test.js"`, which runs every `*.test.js` and `*_test.js`
  file under `src/todos/`, and no other test, on Node 22 and newer
- **And** a failing test in either naming style makes it exit with a
  nonzero code

### DEV-PORTABLE-AC03: A release needs a passing macOS run

- **Given** a pushed release tag
- **When** the release workflow's `publish` job runs
- **Then** its first step reads the check runs of the tagged commit and
  stops with an error unless an `os-tests (macos-latest)` run that GitHub
  Actions made (app `github-actions`), from a check suite on `main`,
  finished with `success`
- **And** a step after the checkout and before `make dist` stops with an error
  unless `git rev-list --first-parent origin/main` lists the tagged commit,
  also when `origin/main` cannot be read, so the head commit of a merged pull
  request is never released
- **And** the `publish` job's permissions add only `checks: read`; the
  other jobs still hold no token (RELEASE-GUARD-AC02)

## Constraints and non-goals

- No new dependency and no new CI action.
- AC03 is stricter than RELEASE-GUARD-AC01: that check accepts any commit
  that `main` contains, `publish` only first-parent commits.
- With no matching test file the command runs 0 tests and exits 0.
- Not covered: making the tests themselves work in a path with a space.
  The kernel cannot run a `#!` line that holds a space.

## Open questions

## Spec review

- 2026-12-29 (amend): AC02 names the seeds it covers; the 0-test limit is in
  Constraints.

## History

- 2026-12-28: Created from the 2026-12-28 code review.
- 2026-12-28: Amended AC02 and AC03 after the review (owner's choice):
  AC02 runs `node --test`, because `src/todos/*_test.js` skips
  `*.test.js` files and passes with no tests; AC03 puts the gate in
  `publish`, because RELEASE-GUARD-AC02 keeps every other job tokenless.
- 2026-12-28: DEV-PORTABLE-AC02, DEV-PORTABLE-AC03 amended: AC02: node --test (the *_test.js glob skips *.test.js and passes with 0 tests); AC03: gate in publish (RELEASE-GUARD-AC02 keeps other jobs tokenless). Owner's choice, 2026-12-28.
- 2026-12-28: Amended AC02 again (owner's choice): plain `node --test`
  also runs TypeScript tests on Node 26, such as the node-npm-next seed's
  `src/lib/price.test.ts`, which fails; two quoted globs keep the run to
  `src/todos/`.
- 2026-12-28: DEV-PORTABLE-AC02 amended: AC02 again: plain node --test runs the seed's unrelated .ts test on Node 26; two quoted globs under src/todos. Owner's choice, 2026-12-28.
- 2026-12-28: DEV-PORTABLE-AC03 amended: AC03: only a run that GitHub Actions made counts (review finding gate-trusts-any-app-check-run; spec sync). Owner's choice, 2026-12-28.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-dev-portable.md.
- 2026-12-29: DEV-PORTABLE-AC02 amended: Owner decision 2026-12-29 (merge of PR 165): AC02 uses double-quoted globs, which also work under cmd.exe on Windows (review finding F8; its waiver does not stand), and the reason in the Purpose and D0062 is corrected.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-dev-portable.md.
- 2026-12-29: DEV-PORTABLE-AC01, DEV-PORTABLE-AC03 amended: AC01: also stop on shell characters in the path (review F12); AC03: only a commit main itself pointed to is released (review F11)
