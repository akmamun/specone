# Change note: Close the guard gaps from the v0.31 command check (GUARD-GAPS-TWO)

- Type: fix
- Date: 2026-12-27
- Spec: `specs/features/guard-gaps-two/spec.md`
- Commit range: 3eca73295cf4..HEAD (full lane)
- Review: 16 findings; by severity: blocker 0, major 4, minor 11, nit 1; by lens: security 6, spec-compliance 10; open 0, fixed 16, waived 0.

## What changed

Fixes GUARD-GAPS-TWO-AC05 (added by this fix). The PreToolUse guard now refuses a Bash call that keeps the specone CLI in a shell variable and runs it (`P=.../specone; "$P" map`), with the reason "write the specone CLI path in full; the guard cannot read a shell variable". A variable run followed by a human-only command (`"$P" approve`) or by a command and `--force` is refused like `specone approve`, also when the variable was set outside the call; `"$P" approve --help` stays allowed. The check reads the call once, in order, so a long command stays fast, and each copy of a command substitution is checked at its own place. HUMAN-ONLY-AC02 got a History line for the amendment. AC01 to AC04 are unchanged.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-GAPS-TWO-AC01: Every module form that runs the CLI is read as specone | unchanged | plugin/cli/tests/test_guard_audit.py, plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC02: Proof-file names match in any letter case | unchanged | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC03: More file-writing tools are refused on proof files | unchanged | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC04: guard --json prints one document | unchanged | plugin/cli/tests/test_guard_gaps_two.py |
| GUARD-GAPS-TWO-AC05: The CLI kept in a shell variable is refused | new | plugin/cli/tests/test_guard_gaps_two.py |

## Decisions made during the work

- Reopened as a fix from the v0.33 release eval; owner choice "Fix in v0.33".
- Spec review of AC05: 9 findings applied (see the spec History).
- Review rounds: 16 findings, all fixed (F1 to F16), none waived. F15 (major): the substitution rescan was quadratic (a 64k-character mix took 3.65 s); one in-order pass brings it to about 0.3 s, with a counted-work linear-time test. F16 (minor): a repeated substitution was checked only at its first copy; each copy is now checked at its own place.
- Review sync: the AC05 Constraints say how option-value expansions, quoted substitutions, same-command prefix assignments, later-part assignments and unquoted heredoc bodies (all the call's CLI variables, failing closed) are read; no AC change.
- The owner moved the spec back to implementing for the F15/F16 fix round.
- No waivers, no new dependency.

## Follow-ups

- None.
