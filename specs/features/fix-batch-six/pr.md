feat(FIX-BATCH-SIX): fix the small CLI and skill bugs from the 2026-12-28 review

## What changed

- FIX-BATCH-SIX-AC01: the `spec` and `fix` skill descriptions are valid YAML, so Claude Code can pick the skills on its own.
- FIX-BATCH-SIX-AC02: a failed `specone new` leaves no folder behind.
- FIX-BATCH-SIX-AC03: two `specone audit waive` runs at once keep both waivers; the waive refuses when its lock would land outside the project.
- FIX-BATCH-SIX-AC04: writing a state file never sets the umask to 0.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-SIX-AC01 | Skill and agent front matter is valid YAML | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC02 | A failed `specone new` leaves no folder | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC03 | Two waives at once keep both waivers | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC04 | Writing a file never sets the umask to 0 | `plugin/cli/tests/test_fix_batch_six.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=FIX-BATCH-SIX` | 2 | 2026-12-28T07:08:16Z (0.9 s) |
| green | `make -C ../.. test-spec SPEC=FIX-BATCH-SIX` | 0 | 2026-12-28T08:28:11Z (1.3 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-28T08:28:57Z (226 s) |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 2, nit 0; by lens: security 1, spec-compliance 1; open 0, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-fix-batch-six.md](changes/2026-12-28-fix-batch-six.md)
