fix(ACTION-HARDENING): Review Action hardening from the v0.21.0 audit

## What changed

The Action ignores a symlinked `.specone` folder or config and a config outside the checkout (reusing `head_file`); a non-UTF-8 spec, mapped file or config gives one `specone-review: error:` line naming the file instead of a traceback.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| ACTION-HARDENING-AC01 | The config is read only from inside the checkout | review/tests/test_action_hardening.py |
| ACTION-HARDENING-AC02 | A non-UTF-8 file gives a one-line error | review/tests/test_action_hardening.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C .. test` | 2 | 2026-12-13T05:20:03Z |
| green (last) | `make -C .. test` | 0 | 2026-12-13T05:30:55Z |

Verify: `make -C .. check` passed (exit 0).

## Review

- By severity: 0 blocker, 1 major, 0 minor, 0 nit.
- By lens: spec-compliance 1.
- 1 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-13-action-hardening.md](changes/2026-12-13-action-hardening.md)
