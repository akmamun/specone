feat(DEV-PORTABLE): Make the dev checks and release gate work on more machines

## What changed

- DEV-PORTABLE-AC01: `make` also stops with one message when the repository path has a character that a shell can read as code, such as `$`, a quote or `;`. Every target that puts the path in a shell command stops, `make lint` and `make coverage` too. The path itself never becomes shell text.
- DEV-PORTABLE-AC02: the Node eval seeds, the host plan seed and scenario 09 run `node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"`. The globs are in double quotes, so they are written for `sh` and for `cmd.exe` on Windows, on Node 22 and newer (D0062).
- DEV-PORTABLE-AC03: `publish` also stops unless `main` itself pointed to the tagged commit (`git rev-list --first-parent origin/main`). The head commit of a merged pull request is never released.

Known limits:

- Not tested: the release workflow on a real GitHub runner. The tests read the workflow file and run its steps locally or with stubs.
- Not tested: the Node test commands under `cmd.exe` on Windows.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | A path with a space stops `make` with one message | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | The Node seeds name their test files | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | A release needs a passing macOS run | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 2 | 2026-12-29T11:11:13Z (65.8 s) |
| green | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 0 | 2026-12-29T11:12:45Z (41.6 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 17 findings; by severity: blocker 3, major 0, minor 1, nit 13; by lens: security 5, spec-compliance 12; open 0, fixed 14, waived 3. Waived: false-positive 0, accepted-risk 3, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F4 | no-space-other-test-targets | accepted-risk | test-spec runs one spec's tests; the space check is on setup, test and check | TanmoyShome |
| F8 | single-quoted-globs-not-cmd-safe | accepted-risk | evals run on Linux; a cmd.exe-safe form needs a proposal | TanmoyShome |
| F16 | macos-gate-ignores-run-event | accepted-risk | Very rare, closing it needs more permissions for the release job | akmamun |

## Change note

[changes/2026-12-29-dev-portable.md](changes/2026-12-29-dev-portable.md)
