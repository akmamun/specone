feat(DEV-PORTABLE): make the dev checks and release gate work on more machines

## What changed

- DEV-PORTABLE-AC01: `make setup`, `test` and `check` stop with one message in a path with a space.
- DEV-PORTABLE-AC02: the Node seeds run `node --test` with two double-quoted globs under `src/todos/` (Node 22 and newer, D0062).
- DEV-PORTABLE-AC03: `publish` first needs a passing GitHub Actions `os-tests (macos-latest)` run on `main` for the tagged commit.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DEV-PORTABLE-AC01 | A path with a space stops `make` with one message | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC02 | The Node seeds name their test files | `plugin/cli/tests/test_dev_portable.py` |
| DEV-PORTABLE-AC03 | A release needs a passing macOS run | `plugin/cli/tests/test_dev_portable.py`, `plugin/cli/tests/test_dist.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 2 | 2026-12-28T07:37:25Z (15.1 s) |
| green | `make -C ../.. test-spec SPEC=DEV-PORTABLE` | 0 | 2026-12-29T06:51:02Z (45.4 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-29T06:58:56Z (1385 s, run by SECRETS-HARDEN-TWO) |

The red run is from before the 2026-12-29 amendment of AC02, whose code was written before its approval and has no failing red run of its own.

## Review

Review: 15 findings; by severity: blocker 3, major 0, minor 1, nit 11; by lens: security 3, spec-compliance 12; open 2, fixed 11, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F4 | no-space-other-test-targets | accepted-risk | test-spec runs one spec's tests; the space check is on setup, test and check | TanmoyShome |
| F8 | single-quoted-globs-not-cmd-safe | accepted-risk | evals run on Linux; a cmd.exe-safe form needs a proposal | TanmoyShome |

F8 has since been fixed with double quotes; the waiver stays as a record.

## Change note

[changes/2026-12-29-dev-portable.md](changes/2026-12-29-dev-portable.md)
