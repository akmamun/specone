# Change note: Make the dev checks and release gate work on more machines (DEV-PORTABLE)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/dev-portable/spec.md`
- Commit range: a156a05a..track/v034-pr165 (merge base with main; the branch also holds the rest of v0.34)
- Review: 15 findings; by severity: blocker 3, major 0, minor 1, nit 11; by lens: security 3, spec-compliance 12; open 2, fixed 11, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## What changed

This note covers the change after PR #165 was merged. It replaces what the first note, `2026-12-28-dev-portable.md`, says about AC02 and F8.

- DEV-PORTABLE-AC02: the Node eval seeds, the host plan seed and scenario 09 run `node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"`. The globs are in double quotes, so they are written for `sh` and for `cmd.exe` on Windows, on Node 22 and newer (D0062).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | unchanged | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | changed | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | unchanged | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Decisions made during the work

- F8 (single-quoted-globs-not-cmd-safe) is fixed, not only accepted: under `cmd.exe` the single-quoted globs matched no file. The owner chose double quotes (2026-12-29). Commit `52baa465` changed `evals/seeds/node-test-script/package.json`, `evals/seeds/node-verify-scripts/package.json`, `evals/seeds/todo-important-host-plan/specs/001-todo-important/plan.md` and `evals/implement/09-green-retry-limit.toml`; `plugin/cli/tests/test_dev_portable.py` checks it. The waiver of 2026-12-28 stays in `review.sarif` as a record. The commands were not run on Windows for this change.
- F4 (no-space-other-test-targets) keeps its waiver by TanmoyShome, accepted risk: "test-spec runs one spec's tests; the space check is on setup, test and check".
- The code and tests were written before the approval, so the red run passed and does not count. The move to review was marked no behavior change.
- The review added an exact check of the `publish` job's four permissions and corrected two texts about which runs on `main` count.
- Verify used the full `make check` that SECRETS-HARDEN-TWO ran on the same commit. Forced moves: none.

## Follow-ups

- F11 (nit, open): the macOS gate checks the branch name of a run, not its event. A fix adds a refusal that AC03 does not name, so the owner decides.
- F12 (nit, open): the check for a space puts the folder path into shell text.
