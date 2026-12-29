# Change note: Close the last open guard findings (GUARD-CLOSE)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/guard-close/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 25 findings; by severity: blocker 0, major 9, minor 9, nit 7; by lens: security 13, spec-compliance 12; open 0, fixed 25, waived 0.

## What changed

- GUARD-CLOSE-AC01: a command behind `stdbuf`, `ionice` or `busybox` is checked like the command itself, also inside `sh -c`. `chown`, `chgrp`, `setfacl`, `chflags` and `chattr` on the guard's own files are refused like `chmod`.
- GUARD-CLOSE-AC02: the output options and arguments of `mkdir`, `mktemp`, `curl`, `wget`, `tar`, `unzip`, `sort` and `find` are read. When one names a guarded file, the command is refused.
- GUARD-CLOSE-AC03: a rollback that takes its paths from a list file, or runs while git matches paths case-blind (`GIT_ICASE_PATHSPECS`), is refused.
- GUARD-CLOSE-AC04: a patch is read in the folder where it applies, after `cd`, `chdir` or the patch command's own folder option, with one work limit per hook call. Past the limit the call is refused as too complex.
- GUARD-CLOSE-AC05: a shell name after an option of a wrapper is read as a shell, a release label no longer hides a secret file, and `cat <<'EOF'>file` with plain text is allowed (it was refused by mistake).
- Fix with no AC change (SECRET-GUARD-AC03): a path with a broken Unicode character no longer makes the guard skip its check.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-CLOSE-AC01 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC02 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC03 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC04 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC05 | new | `plugin/cli/tests/test_guard_close.py` |

## Decisions made during the work

- Approval: akmamun approved the spec on 2026-12-29 (11:09Z).
- The review took four rounds. akmamun allowed the fourth with `--force`: "Owner: round 4, fix F23 to F25 only". It fixed two lost refusals after `chdir` and a slow reading of long curl options.
- `chdir` counts as a folder change only for patches, because bash has no `chdir`: the next command runs in the old folder.
- Compared with the guard before this change, 9,029 audit commands gave 958 new refusals and 9 newly allowed commands. All 9 write a heredoc to a file under `/tmp` (AC05). None of the audit's everyday commands is newly refused.
- The new code is 5,100 bytes, under the 5 KB limit of the Constraints.
- Test runs: see `state.json`. One green run of round 4 failed on a borderline speed test, which now times the option reader itself.

## Follow-ups

- Known gaps, listed in `docs/security.md`: `find -exec` with tools that the guard does not list, output names in a file (`curl -K`, `wget -i`), very short folder options (`patch --di=`), `chdir` before a command that is not a patch, `GIT_WORK_TREE` and `GIT_DIR`, and `cat <<'EOF' | bash`.
- Not tested: Windows.
