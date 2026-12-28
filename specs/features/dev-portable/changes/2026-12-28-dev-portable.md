# Change note: Make the dev setup work on more machines (DEV-PORTABLE)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/dev-portable/spec.md`
- Commit range: a156a05a..feat/dev-portable (merge base with main; the branch also holds the rest of v0.34)
- Review: 10 findings; by severity: blocker 3, major 0, minor 0, nit 7; by lens: security 1, spec-compliance 9; open 0, fixed 8, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## What changed

- DEV-PORTABLE-AC01: `make setup`, `make test` and `make check` stop with one clear message when the repository path has a space, before any tool runs.
- DEV-PORTABLE-AC02: the Node eval seeds and scenario 09 run `node --test 'src/todos/**/*.test.js' 'src/todos/**/*_test.js'`, which works on Node 22 to 26.4 and runs only the `src/todos/` tests (D0062).
- DEV-PORTABLE-AC03: the release workflow's `publish` job first checks that an `os-tests (macos-latest)` run made by GitHub Actions passed on `main` for the tagged commit; it adds only `checks: read`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | new | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | new (amended twice) | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | new (amended twice) | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Decisions made during the work

- AC02 and AC03 were amended after review round 1 (owner's choice): the gate moved into `publish` because RELEASE-GUARD-AC02 keeps every other job tokenless. AC02 was amended again: plain `node --test` also ran the node-npm-next seed's failing TypeScript test, so two quoted globs keep the run in `src/todos/` (D0062, which supersedes item 2 of D0044).
- Spec sync found the GitHub Actions app filter (from review finding gate-trusts-any-app-check-run) had no AC. The owner chose to change the spec: AC03 was amended and approved again; the move back to reviewing was marked no behavior change.
- The review of the amended AC03 found PROGRESS.md out of date (nit); it was fixed (docs only).
- Waived by the owner (TanmoyShome), accepted risk: F4 no-space-other-test-targets ("test-spec runs one spec's tests; the space check is on setup, test and check") and F8 single-quoted-globs-not-cmd-safe ("evals run on Linux; a cmd.exe-safe form needs a proposal").
- Verify ran `make check` from a clone whose path has no space. Forced moves: none.

## Follow-ups

- A proposal for a `cmd.exe`-safe seed test command, if the evals ever run on Windows (F8).
