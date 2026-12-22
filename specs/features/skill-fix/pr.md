feat(SKILL-FIX): /specone:fix: spec-driven bug fix

## What changed

`/specone:fix` edits the owning spec's AC first, then reopens it with
`specone amend` (for an approved, in-progress or `done` spec; `done` goes
through `draft`). Only a `blocked` spec moves before the edit, with the
user's answer. The user never sees `specone amend`, only the changed AC and
the approve step. The finish shows a human-only step and never offers to
run it (AC04 now names this existing behavior).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SKILL-FIX-AC01 | Owning spec | `evals/fix/01-new-owning-spec.toml`, `evals/fix/02-several-owners.toml`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_review16.py` |
| SKILL-FIX-AC02 | Correct behavior as an AC | `evals/fix/03-ac-and-approval.toml`, `evals/fix/06-in-progress-reopen.toml`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_review16.py` |
| SKILL-FIX-AC03 | Reproduce first | `evals/fix/03-ac-and-approval.toml`, `evals/fix/04-not-reproduced.toml`, `plugin/cli/tests/test_skill_fix.py` |
| SKILL-FIX-AC04 | Lane and finish | `evals/fix/05-lane-and-finish.toml`, `evals/fix/06-in-progress-reopen.toml`, `plugin/cli/tests/test_plugin_files.py`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_review16.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T07:26:32Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T08:39:34Z |

## Review

Review: no findings (0 open, 0 fixed, 0 waived).

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-skill-fix.md](changes/2026-12-22-skill-fix.md)
