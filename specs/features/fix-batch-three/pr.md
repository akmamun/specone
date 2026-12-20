fix(FIX-BATCH-THREE): fixes for the open findings of older specs (v0.29.0)

## What changed

- Findings close only when their code was really checked. An older finding stays open with `baseline unknown` when its path leaves the project, when a git lookup fails or times out, or when the path is a folder, a non-regular file, unreadable (also a permission error), a symlink loop or holds a NUL byte. A repository with no commit, no git program, or nothing at the path closes it as before.
- The AC hash reads fences the way the spec parser does (a fence closes only with its own marker; an unclosed fence runs to the end), and the H2 heading pattern is linear.
- Secret-copy detection hashes rename candidates one by one when the batch fails, so a copied secret is still found.
- A NUL byte in a git argument (such as the approval time) no longer ends in an internal error.
- Stack drift ignores dependencies named `package-manager` or `python`.
- `--role plan`, `test` and `implement` keep only the app's own `modules/` files; review and the plain output are unchanged.
- On Windows the launcher never starts a `specone.bat` or `specone.cmd`; it uses a `specone.exe` (in the same or a later PATH folder), then `python -m specone`.
- No-behavior cleanups: tests start the CLI through Python on every OS; one state path per spec in `validate`; shared `secrets.in_git_tree` and hash helpers; doc and spec wording for CI-FAST, PROOF-INPUTS, RELEASE-GUARD, CLI-WINDOWS and `docs/cli-json.md`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-THREE-AC01 | A path outside the project keeps an older finding open | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC02 | A git failure keeps an older finding open | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC03 | An unreadable file keeps a finding open | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC04 | The AC hash reads fences like the parser | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC05 | Rename candidates are hashed one by one when the batch fails | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC06 | A NUL byte in a git argument is a git failure | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC07 | A long heading line is read in linear time | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC08 | Stack drift ignores dependency names | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC09 | Trimmed roles keep only the app's own module files | `plugin/cli/tests/test_fix_batch_three.py` |
| FIX-BATCH-THREE-AC10 | The Windows launcher never starts a batch file | `plugin/cli/tests/test_fix_batch_three.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T09:54:39Z |
| green | `make -C ../.. test` | 0 | 2026-12-20T10:04:25Z |

## Review

22 findings (blocker 0, major 2, minor 15, nit 5; security 2, spec-compliance 10, task 10): 22 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-fix-batch-three.md](changes/2026-12-20-fix-batch-three.md). It holds the owner's close-out script for the old findings.
