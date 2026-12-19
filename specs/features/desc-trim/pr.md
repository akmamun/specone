feat(DESC-TRIM): shorter agent and internal-skill descriptions

## What changed

The 7 agent descriptions and the 5 internal-step skill descriptions are now one short line each (1,923 characters in total, was 3,967), so every Claude Code session with specone loads about 510 fewer tokens. Agents end with `Used by ...` naming every skill that starts them; internal steps read `Internal step of /specone:spec. ... Not for direct use.` No body line changed; `make skills` regenerated the portable copies. A new test keeps the limits.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DESC-TRIM-AC01 | Short agent descriptions | `plugin/cli/tests/test_desc_trim.py` |
| DESC-TRIM-AC02 | Short internal-step descriptions | `plugin/cli/tests/test_desc_trim.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 (only `test_desc_trim` failed, on assertions) |
| green | `make -C ../.. test` | 0 (116 modules, 3485 tests) |

Verify: `make check` exit 0.

## Review

Review: no findings (one reviewer, spec-compliance and security).

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-desc-trim.md](changes/2026-12-19-desc-trim.md)
