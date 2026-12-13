# Change note: Review Action hardening from the v0.21.0 audit (ACTION-HARDENING)

- Type: fix
- Date: 2026-12-13
- Spec: `specs/features/action-hardening/spec.md`
- Commit range: 8792482..HEAD (on batch/v021)

## What changed

The review Action now ignores `.specone/config.toml` when the `.specone`
folder or the file is a symlink, or the file is not a regular file inside
the checkout (it uses the default specs folder, as for a missing file); the
check reuses `head_file`. A `spec.md` (head or base), another mapped text
file, or the config that is not UTF-8 now stops the Action with one
`specone-review: error:` line naming the file, not a Python traceback.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| ACTION-HARDENING-AC01: The config is read only from inside the checkout | new | review/tests/test_action_hardening.py |
| ACTION-HARDENING-AC02: A non-UTF-8 file gives a one-line error | new | review/tests/test_action_hardening.py |

## Decisions made during the work

- The `action` app has no test command; red and green ran `make -C .. test`.
- No waivers and no forced moves.
