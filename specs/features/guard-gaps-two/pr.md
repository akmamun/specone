fix(GUARD-GAPS-TWO): Close the guard gaps from the v0.31 command check

## What changed

Fixes GUARD-GAPS-TWO-AC05 (added by this fix). The PreToolUse guard now refuses a Bash call that keeps the specone CLI in a shell variable and runs it (`P=.../specone; "$P" map`), with the reason "write the specone CLI path in full; the guard cannot read a shell variable". A variable run followed by a human-only command (`"$P" approve`) or by a command and `--force` is refused like `specone approve`, also when the variable was set outside the call; `"$P" approve --help` stays allowed. The check reads the call once, in order, so a long command stays fast, and each copy of a command substitution is checked at its own place. HUMAN-ONLY-AC02 got a History line for the amendment. AC01 to AC04 are unchanged.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-GAPS-TWO-AC01 | Every module form that runs the CLI is read as specone | plugin/cli/tests/test_guard_audit.py, plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC02 | Proof-file names match in any letter case | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC03 | More file-writing tools are refused on proof files | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC04 | guard --json prints one document | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC05 | The CLI kept in a shell variable is refused | plugin/cli/tests/test_guard_gaps_two.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-26T18:07:49Z |
| green | `make -C ../.. test` (in `plugin/cli`) | 0 | 2026-12-26T18:15:10Z |

## Review

Review: 16 findings; by severity: blocker 0, major 4, minor 11, nit 1; by lens: security 6, spec-compliance 10; open 0, fixed 16, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-guard-gaps-two.md](changes/2026-12-27-guard-gaps-two.md)
