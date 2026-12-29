# Design: Make the dev checks and release gate work on more machines (DEV-PORTABLE)

## Host plan

None.

## Approach

- AC01: a `no-space` target that `setup`, `test` and `check` depend on. It
  checks `$(CURDIR)` for a space in the shell and exits 2 with the message.
  `make -n` prints its recipe without running it, so dry runs still work.
  Amended 2026-12-29: the check runs in `make` functions, never in the
  shell. It also stops on a character that the shell can read as code. A
  tab, a line break, `$`, `#`, `(`, `)`, `;` and a backslash come through
  variables, which GNU Make 3.81 needs. `lint`, `format`, `typecheck`,
  `coverage` and `release-check` depend on `no-space` too, because their
  commands hold `$(BIN)` or `$(CURDIR)`.
- AC02: the two Node seeds, the `09-green-retry-limit` scenario, the
  host-plan seed and `evals/README.md` use
  `node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"`: Node
  expands the quoted globs (double quotes, because `cmd.exe` keeps single
  quotes and Node then runs 0 tests and exits 0, review finding F8), so both naming styles run, in subfolders too,
  and nothing outside `src/todos/` (one `*_test.js` glob skipped
  `*.test.js` and passed with no tests, review finding
  glob-skips-dot-test-files; plain `node --test` also ran the seed's
  failing TypeScript test). D0062 records the
  change to D0044 item 2; the SKILL-IMPLEMENT, SKILL-VERIFY and
  SKILL-REVIEW tests that run or name the command follow it.
- AC03: the first step of `publish` lists the tagged commit's check runs
  named `os-tests (macos-latest)` (`filter=all`) and counts only a
  completed, successful one whose check suite's `head_branch` is `main`.
  The merge queue reports the same name with its steps skipped
  (CI-QUEUE-LINUX), on the same commit, but from a `gh-readonly-queue/...`
  suite. `publish` already holds a token; it adds `checks: read`. The
  other jobs stay tokenless (RELEASE-GUARD-AC02); INSTALL-ANY-TOOL-AC04's
  step list gets the new step.
  Amended 2026-12-29: after its checkout, `publish` also lists the
  first-parent commits of `refs/remotes/origin/main` and stops unless the
  tagged commit is one of them, or when the list cannot be read.

## Files to change

| File | Change | ACs |
|---|---|---|
| Makefile | `no-space` target, shell characters, more targets that need it | DEV-PORTABLE-AC01 |
| evals/seeds/node-test-script/package.json | test command | DEV-PORTABLE-AC02 |
| evals/seeds/node-verify-scripts/package.json | test command | DEV-PORTABLE-AC02 |
| evals/implement/09-green-retry-limit.toml | test command | DEV-PORTABLE-AC02 |
| evals/seeds/todo-important-host-plan/specs/001-todo-important/plan.md | test command | DEV-PORTABLE-AC02 |
| evals/README.md | test command | DEV-PORTABLE-AC02 |
| docs/decisions/0062-node-seeds-name-test-files.md | New: supersedes D0044 item 2 | DEV-PORTABLE-AC02 |
| plugin/cli/tests/test_skill_implement.py, test_skill_verify.py, test_skill_review.py | the new command | DEV-PORTABLE-AC02 |
| .github/workflows/release.yml | macOS gate as `publish`'s first step, `checks: read`; first-parent step before `make dist` | DEV-PORTABLE-AC03 |
| CONTRIBUTING.md | the path rule and the first-parent rule | DEV-PORTABLE-AC01, DEV-PORTABLE-AC03 |
| plugin/cli/tests/test_dist.py | the new steps in the step list | DEV-PORTABLE-AC03 |
| plugin/cli/tests/test_dev_portable.py | New: AC tests | DEV-PORTABLE-AC01, DEV-PORTABLE-AC02, DEV-PORTABLE-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| GitHub REST `commits/{sha}/check-runs`, `check-suites/{id}` | REST v3 | `head_branch` on check suites; `checks: read` covers both |
| Node `--test` with a glob | Node 26.4 and 26.15.1 local | run in a scratch folder, 2026-12-28 and 2026-12-29 |

## New dependencies

None.

## Tasks

### 1. Failing tests

- [x] 1.1 Write failing tests for AC01 to AC03 (covers: DEV-PORTABLE-AC01, DEV-PORTABLE-AC02, DEV-PORTABLE-AC03; reuse: none)

### 2. Code

- [x] 2.1 `no-space` target (covers: DEV-PORTABLE-AC01; reuse: Makefile)
- [x] 2.2 Node test command and D0062 (covers: DEV-PORTABLE-AC02; reuse: none)
- [x] 2.3 Release macOS gate (covers: DEV-PORTABLE-AC03; reuse: release.yml preflight)

### 3. Amendment of 2026-12-29

- [ ] 3.1 Write failing tests for AC01 and AC03 (covers: DEV-PORTABLE-AC01, DEV-PORTABLE-AC03; reuse: plugin/cli/tests/test_dev_portable.py)
- [ ] 3.2 Shell characters in `no-space`, more targets depend on it (covers: DEV-PORTABLE-AC01; reuse: Makefile)
- [ ] 3.3 First-parent step in `publish` (covers: DEV-PORTABLE-AC03; reuse: release.yml)
