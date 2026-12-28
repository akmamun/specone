# Change note: Faster agent loop without dropping checks (LOOP-SPEED)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/loop-speed/spec.md`
- Commit range: a156a05a..HEAD
- Review: 3 findings; by severity: blocker 0, major 2, minor 0, nit 1; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## What changed

- `specone knowledge record` now exits 1 with `patterns_over_budget` while the spec's app pattern files are over `[knowledge] patterns_token_budget`. The message names the app folder, the tokens and the budget. The done step runs `specone validate --json` again after writing knowledge, and merges or shortens pattern entries (at most 3 rounds) before the record.
- This repo's pattern test no longer fails on a per-spec pattern file.
- Before the green run, and after each fix, the implement step runs the app's `lint` and `typecheck` (this repo now sets them for `cli`).
- The review asks the owner once when a fix would add a behavior no AC names, and the spec reopen adds that behavior to an AC before the fix is built.
- A no-behavior fix now records a spec-scoped green run (`specone testrun <ID> --phase green --json`) instead of the full suite. Verify's full check still runs after it.
- `[[apps]].timeout_s` sets the `specone testrun` limit when `--timeout` is not given (default 900; this repo sets 1800). The docs say to wait for a test slot before `specone testrun`, never inside `--cmd`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| LOOP-SPEED-AC01 | new | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC02 | new | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC03 | new | plugin/cli/tests/test_loop_speed.py, plugin/cli/tests/test_knowledge_fresh_repo.py |
| LOOP-SPEED-AC04 | new | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC05 | new | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC06 | new | plugin/cli/tests/test_loop_speed.py, plugin/cli/tests/test_green_once.py, plugin/cli/tests/test_skill_verify.py |
| LOOP-SPEED-AC07 | new | plugin/cli/tests/test_loop_speed.py |

## Decisions made during the work

- No waivers and no forced moves.
- Amends KNOWLEDGE-FRESH-AC02/AC03, PATTERNS-PER-SPEC-AC02, SKILL-DONE-AC02, CLI-KNOWLEDGE-AC02, SKILL-IMPLEMENT-AC05, SKILL-REVIEW-AC04 and GREEN-ONCE-AC04 by History lines (AC text unchanged). The pinned GREEN-ONCE and SKILL-VERIFY tests were updated with comments that name LOOP-SPEED-AC06.
- The first verify run timed out at 2,452 s with no output: the machine was suspended while it ran, and the run clock counts sleep. The second run of the same command passed in 1,039 s.
- The done step dropped 7 rarely used pattern entries and corrected 8 `workflow.py` line citations that this change had moved.

## Follow-ups

- The spec's front matter `tests:` stays empty (the approval covers it). `specone map --fill` left out test_loop_speed.py, test_knowledge_fresh_repo.py, test_green_once.py and test_skill_verify.py; they can be added only with a new approval.
