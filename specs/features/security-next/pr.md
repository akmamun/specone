feat(SECURITY-NEXT): Security results end with how to fix them

## What changed

- `/specone:security` lists each open item, most severe first, with its
  `/specone:fix` command (or "no fixed version yet: watch <advisory ID>"),
  and ends with one `Next:` line naming the most severe fix command.
- `specone audit` with advisories ends with a `next:` line naming the
  security skill and the most severe fix command (or "reviews them; no fixed
  version yet"); `--json` gains `next`.
- `specone audit --issue` adds a "How to fix" section after the table.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURITY-NEXT-AC01 | The security skill gives a fix command per open item | `plugin/cli/tests/test_security_next.py` |
| SECURITY-NEXT-AC02 | `specone audit` names the fix command | `plugin/cli/tests/test_security_next.py` |
| SECURITY-NEXT-AC03 | The weekly issue says how to fix | `plugin/cli/tests/test_security_next.py` |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T08:24:22Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T08:34:04Z |

## Review

- By severity: minor 3
- By lens: task 1, spec-compliance 2
- Open 0, fixed 3, waived 0, accepted 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-22-security-next.md](changes/2026-12-22-security-next.md)
