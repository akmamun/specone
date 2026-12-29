# Change note: The guard protects its own launcher and hook files (GUARD-SELF)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/guard-self/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 73 findings; by severity: blocker 2, major 38, minor 30, nit 3; by lens: security 47, spec-compliance 26; open 3, fixed 68, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## What changed

This note covers the change after the earlier note `2026-12-28-guard-self.md`.

- GUARD-SELF-AC01, GUARD-SELF-AC02: an ordinary copy or move into a folder is allowed again. `cp a.json .`, `mv src/a.py .`, `cp -r ../x .` and `cp *.json .` were refused before, because the target folder holds the launcher or a hook file. Now only the paths the copy makes there count.
- Such a copy stays refused when a name it makes is, holds or links to a guarded file, or when the guard cannot read the names for sure: a variable, a quoted command, `dir/`, `dir/.` or `dir/*`, `mv -t`, `xargs`, or a copy inside `( )`. `docs/security.md` lists these forms.
- Fixes from the v0.34 audit, with no AC change: the guard also reads bundled and shortened restore flags, `chmod` and `patch` behind a wrapper such as `sudo`, and `patch` after a shell keyword. The folder and patch work of one hook call now has a limit; past it the call is refused as too complex.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-SELF-AC01 | changed | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC02 | changed | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC03 | unchanged | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC04 | unchanged | `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_owner_commands_cli.py` |
| GUARD-SELF-AC05 | unchanged | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC06 | unchanged | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py` |
| GUARD-SELF-AC07 | unchanged | `plugin/cli/tests/test_guard_self.py` |

## Decisions made during the work

- Approval: akmamun approved the amended AC01 and AC02 on 2026-12-29 (09:11Z).
- The review took four rounds. The first two rounds closed single holes, but each review found new ones. Round 3 changed to a strict list of clear copies: most other forms are refused.
- Forced move by akmamun, 2026-12-29: reviewing to implementing, "Owner: round 4, close F66 to F68 and allow ordinary copies again".
- Following a patch into another folder was built and taken out again, because its cost grew with the square of the input. `docs/security.md` names the gap.
- Waivers from 2026-12-28 stay: F27 (piped patch text is not read) and F28 (`chmod` on a shared hook file), accepted risk by akmamun, "Known gaps by owner decision 2026-12-28, in the spec Constraints and docs/security.md".
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- F72 (major, open): a `cd` in the condition of a `while` loop is followed once, but the shell runs it on every pass. `docs/security.md` lists it as not caught. An open major stops the done step, so it must be fixed or waived by the owner first.
- F71 (minor, open): an unquoted command as the source of a copy (`cp $(ls) .`) is not caught. `docs/security.md` lists it.
- F73 (minor, open): a plain copy into a link to another project that has a launcher is refused.
- Not caught either, from `docs/security.md`: PowerShell's named `-Destination .` and a link more than one folder below the target.
- Not tested: Windows. No run on Windows is recorded for this change. The Windows junction fix (F70) and the PowerShell forms have unit tests only.
