refactor(MINORS-CLEANUP): Minor follow-ups: one git helper, one head-file helper, a missing test

## What changed

No user-visible change. CLI: `workflow.git` removed; single git text values go through `secrets.git_text` (listings, diffs and splits keep raw output by design; four `--show-prefix` reads are named exceptions), enforced by a source test. Review Action: one `head_file` helper used by fork, run and store (never raises, never reads), plus a real-git regression test that a symlinked `specs-path` lists no outside spec. A direct `spec_folder(spec=)` test. Knowledge: the review Action's first `patterns.md` and `stack.md`, a `git_text` pattern, the SKILL-UPGRADE design wording.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| MINORS-CLEANUP-AC01 | A loaded spec never changes the chosen folder | plugin/cli/tests/test_minors_cleanup.py |
| MINORS-CLEANUP-AC02 | The CLI has one text git helper | plugin/cli/tests/test_minors_cleanup.py |
| MINORS-CLEANUP-AC03 | One helper checks a file inside the head tree | review/tests/test_minors_cleanup.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T13:40:46Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T14:27:37Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 0 major, 5 minor, 0 nit.
- By lens: task 2, spec-compliance 3.
- 4 fixed, 1 open (head_file `..` rule, documented as a Constraint), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-minors-cleanup.md](changes/2026-12-12-minors-cleanup.md)
