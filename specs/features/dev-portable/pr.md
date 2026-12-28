feat(DEV-PORTABLE): make the dev setup work on more machines

## What changed

- DEV-PORTABLE-AC01: `make setup`, `test` and `check` stop with one message in a path with a space.
- DEV-PORTABLE-AC02: the Node seeds run `node --test` with two quoted globs under `src/todos/` (Node 22 to 26.4, D0062).
- DEV-PORTABLE-AC03: `publish` first needs a passing GitHub Actions `os-tests (macos-latest)` run on `main` for the tagged commit.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | A path with a space stops `make` with one message | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | The Node seeds run on Node 26.4 | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | A release needs a passing macOS run | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 2 | 2026-12-28T07:14:26Z (2.3 s) |
| green | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 0 | 2026-12-28T08:28:16Z (16.6 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-28T08:28:57Z (226 s, proven by FIX-BATCH-SIX at the same commit) |

## Review

Review: 9 findings; by severity: blocker 3, major 0, minor 0, nit 6; by lens: security 1, spec-compliance 8; open 0, fixed 7, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F4 | no-space-other-test-targets | accepted-risk | test-spec runs one spec's tests; the space check is on setup, test and check | TanmoyShome |
| F8 | single-quoted-globs-not-cmd-safe | accepted-risk | evals run on Linux; a cmd.exe-safe form needs a proposal | TanmoyShome |

## Change note

[changes/2026-12-28-dev-portable.md](changes/2026-12-28-dev-portable.md)
