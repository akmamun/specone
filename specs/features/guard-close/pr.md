feat(GUARD-CLOSE): Close the last open guard findings

## What changed

- GUARD-CLOSE-AC01: a command behind `stdbuf`, `ionice` or `busybox` is checked like the command itself, also inside `sh -c`. `chown`, `chgrp`, `setfacl`, `chflags` and `chattr` on the guard's own files are refused like `chmod`.
- GUARD-CLOSE-AC02: the output options and arguments of `mkdir`, `mktemp`, `curl`, `wget`, `tar`, `unzip`, `sort` and `find` are read. When one names a guarded file, the command is refused.
- GUARD-CLOSE-AC03: a rollback that takes its paths from a list file, or runs while git matches paths case-blind (`GIT_ICASE_PATHSPECS`), is refused.
- GUARD-CLOSE-AC04: a patch is read in the folder where it applies, after `cd`, `chdir` or the patch command's own folder option, with one work limit per hook call. Past the limit the call is refused as too complex.
- GUARD-CLOSE-AC05: a shell name after an option of a wrapper is read as a shell, a release label no longer hides a secret file, and `cat <<'EOF'>file` with plain text is allowed (it was refused by mistake).
- Fix with no AC change (SECRET-GUARD-AC03): a path with a broken Unicode character no longer makes the guard skip its check.

Known limits:

- Known gaps, listed in `docs/security.md`: `find -exec` with tools that the guard does not list, output names in a file (`curl -K`, `wget -i`), very short folder options (`patch --di=`), `chdir` before a command that is not a patch, `GIT_WORK_TREE` and `GIT_DIR`, and `cat <<'EOF' | bash`.
- Not tested: Windows.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-CLOSE-AC01 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC02 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC03 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC04 | new | `plugin/cli/tests/test_guard_close.py` |
| GUARD-CLOSE-AC05 | new | `plugin/cli/tests/test_guard_close.py` |

## Red and green

The last red and green runs; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-CLOSE` | 2 | 2026-12-29T12:42:06Z (74.2 s) |
| green | `make -C ../.. test-spec SPEC=GUARD-CLOSE` | 0 | 2026-12-29T12:50:13Z (17.4 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 25 findings; by severity: blocker 0, major 9, minor 9, nit 7; by lens: security 13, spec-compliance 12; open 0, fixed 25, waived 0.

## Waivers

None.

## Change note

[changes/2026-12-29-guard-close.md](changes/2026-12-29-guard-close.md)
