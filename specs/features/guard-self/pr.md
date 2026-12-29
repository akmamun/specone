feat(GUARD-SELF): The guard protects its own launcher and hook files

## What changed

- GUARD-SELF-AC01, GUARD-SELF-AC02: an ordinary copy or move into a folder is allowed again. `cp a.json .`, `mv src/a.py .`, `cp -r ../x .` and `cp *.json .` were refused before, because the target folder holds the launcher or a hook file. Now only the paths the copy makes there count.
- Such a copy stays refused when a name it makes is, holds or links to a guarded file, or when the guard cannot read the names for sure: a variable, a quoted command, `dir/`, `dir/.` or `dir/*`, `mv -t`, `xargs`, or a copy inside `( )`. `docs/security.md` lists these forms.
- Fixes from the v0.34 audit, with no AC change: the guard also reads bundled and shortened restore flags, `chmod` and `patch` behind a wrapper such as `sudo`, and `patch` after a shell keyword. The folder and patch work of one hook call now has a limit; past it the call is refused as too complex.

Known limits:

- F72 (major, waived by the owner): a `cd` in the condition of a `while` loop is followed once, but the shell runs it on every pass. `docs/security.md` lists it as not caught.
- F71 (minor, waived by the owner): an unquoted command as the source of a copy (`cp $(ls) .`) is not caught. `docs/security.md` lists it.
- F73 (minor, waived by the owner): a plain copy into a link to another project that has a launcher is refused.
- Not caught either, from `docs/security.md`: PowerShell's named `-Destination .` and a link more than one folder below the target.
- Not tested: Windows. No run on Windows is recorded for this change. The Windows junction fix (F70) and the PowerShell forms have unit tests only.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-SELF-AC01 | Agents cannot write the launcher or the specone hook file | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC02 | Shared hook files keep the specone hook | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC03 | Proof files cannot be restored or patched from git | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py`, `plugin/cli/tests/test_guard_self_final.py` |
| GUARD-SELF-AC04 | Owner steps run only the launcher specone writes | `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_owner_commands_cli.py` |
| GUARD-SELF-AC05 | init still writes the launcher and the hooks | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC06 | The docs say what is protected and what is not | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_guard_self_audit.py` |
| GUARD-SELF-AC07 | init rewrites a launcher an older specone wrote | `plugin/cli/tests/test_guard_self.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-SELF` | 2 | 2026-12-29T10:37:35Z (42.2 s) |
| green | `make -C ../.. test-spec SPEC=GUARD-SELF` | 0 | 2026-12-29T10:50:04Z (27.0 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 73 findings; by severity: blocker 2, major 38, minor 30, nit 3; by lens: security 47, spec-compliance 26; open 0, fixed 68, waived 5. Waived: false-positive 0, accepted-risk 4, wont-fix 1.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F27 | piped-patch-text-unchecked | accepted-risk | Known gaps by owner decision 2026-12-28, in the spec Constraints and docs/security.md | akmamun |
| F28 | shared-hook-chmod-unreadable | accepted-risk | Known gaps by owner decision 2026-12-28, in the spec Constraints and docs/security.md | akmamun |
| F71 | substitution-source-only-simple-form | accepted-risk | Documented known gaps, the pull request diff is the control | akmamun |
| F72 | clear-while-cd-repeats | accepted-risk | Documented known gaps, the pull request diff is the control | akmamun |
| F73 | clear-link-target-newly-refused | wont-fix | Rare false refusal, the owner can run the copy | akmamun |

## Change note

[changes/2026-12-29-guard-self.md](changes/2026-12-29-guard-self.md)
