# Change note: Leaner context with a short main-session output and role bundles (CONTEXT-TRIM)

- Type: feature
- Date: 2026-12-21
- Spec: `specs/features/context-trim/spec.md`
- Commit range: 75e250e3..HEAD

## What changed

- `specone context <ID> --brief --json` prints a short output
  (`specone.context-brief/1`): `spec_id`, `state`, `lane`, `question`,
  `verify_rounds`, `step` and `design` totals; with `--task` also `task`,
  `estimated_tokens` and `over_budget`. The text form prints one
  `field: value` line per field.
- A task bundle lists a data fixture from the test folders only when the
  task's test files, task line, plan rows or listed `conftest.py` and
  helper modules name it.
- Role bundles drop `state.last_run.output_tail` (all roles but
  `implement`), the plan role's trace line numbers and, with `--task`, the
  design's other tasks. These fields are optional in `context-1`.
- The main session reads `--brief` after each step, in plan steps 7 and 8,
  for a task's `over_budget` and for `verify_rounds`.
- The review's second pass runs only for blocker and major findings, in
  both lanes and inline; minor and nit findings are recorded as found.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CONTEXT-TRIM-AC01 | new | plugin/cli/tests/test_context_trim.py |
| CONTEXT-TRIM-AC02 | new | plugin/cli/tests/test_context_trim.py |
| CONTEXT-TRIM-AC03 | new | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_step_knowledge.py |
| CONTEXT-TRIM-AC04 | new | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_step_knowledge.py, plugin/cli/tests/test_skill_build.py |
| CONTEXT-TRIM-AC05 | new | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_skill_review.py, plugin/cli/tests/test_skill_review16.py |

## Decisions made during the work

- Owner decision D0056 items 2, 3 and 4; History lines added to
  CLI-CONTEXT, STEP-KNOWLEDGE and SKILL-REVIEW (AC text unchanged).
- Review F1 (major, fixed): a task with no test file whose task line or
  plan rows name a fixture also gets the fixtures a listed `conftest.py`
  or helper module names. F2 (major, fixed): one bounded file reader
  (`read_text`) shared by `file_tokens` and the fixture filter.
- Two older skill-text needles (`test_skill_build.py`,
  `test_skill_review.py`) were updated to the D0056 text; added to the
  plan's Files to change.
- Plan step 8 now takes `<paths>` from the Files to change rows of
  `design.md`, since the brief output has no `design.files`.
- No waivers, no forced moves.

## Follow-ups

- F3 (nit, open): review step 3 opens with "start a fresh reviewer" before
  limiting the second pass to blockers and majors.
