feat(REMOVE-UNUSED): Remove dead code, stale eval checks and drifted docs

## What changed

- Removed the unused `workflow.green_since_implementing`; the STATE-SIZE test compares `green_missing_note`.
- Deleted the six never-run `evals/install-any-tool/` scenarios; a test keeps every eval from expecting the agent to run a human-only command.
- Seven paid eval scenarios now end at the owner's shown command (`/specone:approve`, with or without the ID, or `/specone:waive`), with a max = 0 tool-call check and, for approve, a `spec_review`/no-approval state check.
- `.gitattributes`, `.gitignore` and `Makefile` comments name what is there.
- One Supported AI tools table in `docs/install.md`; the README links to it.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REMOVE-UNUSED-AC01 | The unused guard function is gone | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_state_size.py |
| REMOVE-UNUSED-AC02 | No eval needs the agent to run a human-only command | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC03 | Comments name what is there | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC04 | One Supported AI tools table | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC05 | The seven scenarios check the owner's command | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_skill_spec_review.py, plugin/cli/tests/test_skill_fix.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=REMOVE-UNUSED | 2 | 2026-12-25T06:50:04Z |
| green | make -C ../.. test-spec SPEC=REMOVE-UNUSED | 0 | 2026-12-25T07:06:06Z |
| green | make -C ../.. test | 0 | 2026-12-25T07:47:05Z |

## Review

Review: 7 findings; by severity: blocker 0, major 5, minor 1, nit 1; by lens: spec-compliance 3, task 4; open 1, fixed 6, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-remove-unused.md](changes/2026-12-25-remove-unused.md)
