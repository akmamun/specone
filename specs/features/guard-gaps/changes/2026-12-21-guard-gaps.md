# Change note: Close the --force and human-only guard gaps (GUARD-GAPS)

- Spec: specs/features/guard-gaps/spec.md
- Date: 2026-12-21
- Type: fix
- Commits: 29068bc2..HEAD on feat/guard-gaps (stacked on FIX-DEPS-INIT)

## What changed

- AC01: `specone <command> ... --force` is refused after any prefix (`eval`, `stdbuf`, `flock`, `uv --directory x run`), with any number of global flags before the command name; a help word before `--force` lets it through; command names come from the CLI's own command list without imports.
- AC02: python's joined no-value flags before `-m` (`R` included, `-Imspecone`) are read as `python -m specone`.
- AC03: the help description names no other tool; the body keeps the Codex all-commands text.
- `$'...'` and `$"..."` words are read as bash reads them.
- FIX-BATCH-FOUR-AC01's done test runs the real done move from another folder (review F6).

## Decisions

- History lines on FIX-BATCH-FOUR (AC07 widened), HUMAN-ONLY (`eval` non-goal narrowed) and DESC-TRIM (help description), D0057.
- `specone state set A done --force --help` is now refused: help counts only before `--force` (AC01).

## Review

3 findings: F1 major (flag padding) fixed, F3 nit fixed, F2 minor open (brace expansion and escaped `$'...'` forms; deliberate obfuscation, the guard is best effort; proposal).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-GAPS-AC01 | --force behind any prefix is refused | plugin/cli/tests/test_guard_gaps.py |
| GUARD-GAPS-AC02 | Joined Python flags before -m are read | plugin/cli/tests/test_guard_gaps.py |
| GUARD-GAPS-AC03 | The help description names no other tool | plugin/cli/tests/test_guard_gaps.py |

## Runs

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T09:48:04Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T09:56:29Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T10:02:54Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T10:07:16Z |
