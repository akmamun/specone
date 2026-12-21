fix(GUARD-GAPS): close the --force and human-only guard gaps

## What changed

- `--force` on a specone command is refused behind any prefix and any number of global flags (AC01).
- Joined python flags before `-m` are read (AC02).
- The help description names no other tool (AC03).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-GAPS-AC01 | --force behind any prefix is refused | plugin/cli/tests/test_guard_gaps.py |
| GUARD-GAPS-AC02 | Joined Python flags before -m are read | plugin/cli/tests/test_guard_gaps.py |
| GUARD-GAPS-AC03 | The help description names no other tool | plugin/cli/tests/test_guard_gaps.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T09:48:04Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T09:56:29Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T10:02:54Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T10:07:16Z |

## Review

3 findings (security 2, spec-compliance 1): 1 major fixed, 1 nit fixed, 1 minor open (F2, brace and escape forms; proposal). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-guard-gaps.md](changes/2026-12-21-guard-gaps.md)
