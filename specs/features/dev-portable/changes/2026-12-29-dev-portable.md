# Change note: Make the dev checks and release gate work on more machines (DEV-PORTABLE)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/dev-portable/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 17 findings; by severity: blocker 3, major 0, minor 1, nit 13; by lens: security 5, spec-compliance 12; open 0, fixed 14, waived 3. Waived: false-positive 0, accepted-risk 3, wont-fix 0.

## What changed

This note covers the two changes of 2026-12-29, after the first note `2026-12-28-dev-portable.md`. It replaces what that note says about AC02 and F8.

- DEV-PORTABLE-AC01: `make` also stops with one message when the repository path has a character that a shell can read as code, such as `$`, a quote or `;`. Every target that puts the path in a shell command stops, `make lint` and `make coverage` too. The path itself never becomes shell text.
- DEV-PORTABLE-AC02: the Node eval seeds, the host plan seed and scenario 09 run `node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"`. The globs are in double quotes, so they are written for `sh` and for `cmd.exe` on Windows, on Node 22 and newer (D0062).
- DEV-PORTABLE-AC03: `publish` also stops unless `main` itself pointed to the tagged commit (`git rev-list --first-parent origin/main`). The head commit of a merged pull request is never released.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | changed | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | changed | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | changed | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Decisions made during the work

- Approvals: akmamun approved the amended AC02 on 2026-12-29 (06:40Z), and the amended AC01 and AC03 on the same day (10:53Z).
- F11 (the macOS gate checked only the branch name) led to the AC03 change, and F12 (the path went into shell text) to the AC01 change. Both are fixed. F17 (`make help` with an odd Makefile path) is fixed too.
- F8 (single quotes match no file under `cmd.exe`) is fixed with double quotes. Its waiver of 2026-12-28 by TanmoyShome stays in `review.sarif` as a record.
- F4 keeps its waiver by TanmoyShome, accepted risk: "test-spec runs one spec's tests; the space check is on setup, test and check".
- F16 is waived by akmamun on 2026-12-29, accepted risk: "Very rare, closing it needs more permissions for the release job".
- For the AC02 change the code came before the approval, so that red run passed and does not count. AC01 and AC03 have a failing red run. Forced moves: none.
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: the release workflow on a real GitHub runner. The tests read the workflow file and run its steps locally or with stubs.
- Not tested: the Node test commands under `cmd.exe` on Windows.
