fix(REMOVE-UNUSED): fix/03 checks SKILL-FIX-AC03, which it covers

## What changed

- REMOVE-UNUSED-AC06: `evals/fix/03-ac-and-approval.toml` now checks SKILL-FIX-AC03, which it covers: a hard `unchanged` check of `app/**` and `testsuite/**` and no `red` run before the owner approves. Its `covers` is unchanged.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REMOVE-UNUSED-AC01 | The unused guard function is gone | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_state_size.py |
| REMOVE-UNUSED-AC02 | No eval needs the agent to run a human-only command | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC03 | Comments name what is there | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC04 | One Supported AI tools table | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC05 | The seven scenarios check the owner's command | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_skill_spec_review.py, plugin/cli/tests/test_skill_fix.py |
| REMOVE-UNUSED-AC06 | fix/03 checks every AC it covers | plugin/cli/tests/test_remove_unused.py, evals/fix/03-ac-and-approval.toml |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=REMOVE-UNUSED | 2 | 2026-12-25T08:53:17Z |
| green | make -C ../.. test-spec SPEC=REMOVE-UNUSED | 0 | 2026-12-25T08:55:54Z |
| green | make -C ../.. test-spec SPEC=REMOVE-UNUSED | 0 | 2026-12-25T09:03:04Z |
| verify | make -C ../.. check | 0 | 2026-12-25T10:44:13Z |

## Review

Review: 8 findings; by severity: blocker 0, major 5, minor 2, nit 1; by lens: spec-compliance 4, task 4; open 0, fixed 8, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-remove-unused-2.md](changes/2026-12-25-remove-unused-2.md)
