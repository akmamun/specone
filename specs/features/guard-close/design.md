# Design: Close the last open guard findings (GUARD-CLOSE)

## Host plan

None.

## Approach

- Wrappers (AC01) are rows in `WRAPPER_OPTIONS`; `_unwrap` reads each program with a row. Mode tools reuse the `CHMOD` mark, so they count for the same files as `chmod`.
- Writers (AC02) are one table, `OUTPUT_OPTIONS`: per tool a pattern for the options that name a file and one for those that name a folder. `_output_targets` gives the paths to `_self_targets`, so the present target check, `cd` handling and reasons apply. They are not in `WRITE_TOOLS` or `_write_targets`: a new name must not hide a tool read today, and the `[secrets]` config check stays as it is.
- Rollbacks (AC03): a path list gives one path with a leading `:`, which is refused unread today. The environment variable turns on the present `icase` flag.
- Patches (AC04): `_patch_write` keeps a list of folders (the call's, each `cd`, each `-d`, `--directory`, `-C`) and reads each header name and patch file from each. More than `MAX_ROOTS` (16) is too complex. Work is charged to the call's `FolderWork` budget.
- AC05: one early return goes from `_shell_after_option`; the `gh release` label adds words; `guard_text.split` allows a redirect joined to a delimiter that ends in a quote.
- Rejected: expanding globs in patch file names, and judging `find -name` (Known gaps in the spec).
- Risks: a false refusal of everyday work. Covered by the allowed examples, and by a comparison of everyday commands with the guard before this change. Limit: under 5 KB of code.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | Tables, output targets, path list, patch folders, label | AC01-AC05 |
| plugin/cli/src/specone/guard_text.py | Joined heredoc redirect | AC05 |
| docs/security.md | What is no longer a gap, and what stays | AC05 |
| .specone/knowledge/apps/cli/patterns.md | Moved citations | AC05 |
| .specone/knowledge/apps/cli/architecture.md | Moved citations | AC05 |
| .specone/knowledge/apps/cli/patterns/guard-prose.md | Moved citations | AC05 |
| .specone/knowledge/apps/cli/patterns/guard-gaps-three.md | Moved citations | AC05 |
| .specone/knowledge/apps/cli/patterns/guard-hint.md | Moved citations | AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python standard library (`re`, `itertools`, `os`) | 3.11+ | stack.md; already used in guard.py |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing table tests for every AC and the growth test (covers: GUARD-CLOSE-AC01, GUARD-CLOSE-AC02, GUARD-CLOSE-AC03, GUARD-CLOSE-AC04, GUARD-CLOSE-AC05)
- [x] 1.2 The guard rules (covers: GUARD-CLOSE-AC01, GUARD-CLOSE-AC02, GUARD-CLOSE-AC03, GUARD-CLOSE-AC04, GUARD-CLOSE-AC05; reuse: `_self_targets` (plugin/cli/src/specone/guard.py:2924))
- [x] 1.3 `docs/security.md` and the moved citations (covers: GUARD-CLOSE-AC05; new pattern: docs only)
