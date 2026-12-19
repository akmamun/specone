fix(INIT-TEST-COMMAND): init checks the real program of a test command

## What changed

INIT-TEST-COMMAND-AC01: `specone init` no longer warns `test_command_not_found` for a test command that starts with environment settings (`PYTHONPATH=src python3 -m unittest`). It skips leading `NAME=value` words and checks the first real program; a missing program is named in the warning; a command of only `NAME=value` words gets no warning. `docs/cli-json.md` updated to match.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| INIT-TEST-COMMAND-AC01 | Leading environment settings are not the program | `plugin/cli/tests/test_init_test_command.py` |

## Red and green

| Phase | Command | Exit | Commit | Time |
|---|---|---|---|---|
| red | `make -C ../.. test` | 2 (3 AC01 tests fail on assertions) | 4719aa3d | 2026-12-19T07:18:25Z |
| green | `make -C ../.. test` | 0 | bfbee2b9 | 2026-12-19T07:21:54Z |
| green (last, clean tree) | `make -C ../.. test` | 0 | b859f44e | 2026-12-19T07:31:00Z |
| verify | `make -C ../.. check` | 0 | 3281c1a1 | 2026-12-19T07:33:27Z |

## Review

Findings: blocker 0, major 0, minor 1, nit 0 (spec-compliance 1, security 0). Fixed 1, open 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-init-test-command.md](changes/2026-12-19-init-test-command.md)
