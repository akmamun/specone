fix(CLI-HARDENING): CLI hardening from the v0.21.0 audit

## What changed

Fixes from the v0.21.0 final audit: `audit --sarif` cannot overwrite specone files; damaged specone JSON gives a clean error; finite capped numbers; bounded reads everywhere (symlinks refused on every OS); one-line values in `specone new`; duplicate IDs refused; the config test line stays in its table; stored run output masks local paths; CI fails closed; the test fixture copies tracked files only; the Go version line is checked.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-HARDENING-AC01 | audit --sarif never overwrites a specone file | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC02 | Damaged specone files give a clean error | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC03 | Numbers stay finite and capped | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC04 | Bounded reads | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC05 | One-line values in new specs | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC06 | Duplicate spec IDs are refused | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC07 | The config test line lands in its table | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC08 | Stored run output holds no local paths | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC09 | CI runs the OS tests unless the change check says docs only | plugin/cli/tests/test_ci_hygiene.py |
| CLI-HARDENING-AC10 | Tests copy the tracked files | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC11 | The Go version is checked | plugin/cli/tests/test_cli_hardening.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-13T04:50:15Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-13T05:42:18Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 2 major, 11 minor, 2 nit (task reviews).
- 13 fixed, 2 open (F1 nit, F12 minor: owner scrub), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-13-cli-hardening.md](changes/2026-12-13-cli-hardening.md)
