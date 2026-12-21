feat(CONTEXT-TRIM): Leaner context with a short main-session output and role bundles

## What changed

- `specone context <ID> --brief --json` (`specone.context-brief/1`) gives the
  main session only state, lane, question, `verify_rounds`, `step` and
  design totals; with `--task`, also the task and its token estimate.
- Task bundles list only the data fixtures the task's tests, task line,
  plan rows or listed conftest and helper modules name.
- Role bundles drop the last run's output (all roles but implement), the
  plan role's trace line numbers and, with `--task`, the other tasks.
- The main-session skill steps read `--brief`; the review's second pass
  runs only for blocker and major findings, in both lanes.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CONTEXT-TRIM-AC01 | A short context output for the main session | plugin/cli/tests/test_context_trim.py |
| CONTEXT-TRIM-AC02 | Task bundles list only the data fixtures their task uses | plugin/cli/tests/test_context_trim.py |
| CONTEXT-TRIM-AC03 | Role bundles leave out what the role does not read | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_step_knowledge.py |
| CONTEXT-TRIM-AC04 | Skills read the short output in the main session | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_step_knowledge.py, plugin/cli/tests/test_skill_build.py |
| CONTEXT-TRIM-AC05 | The second review pass runs only for blockers and majors | plugin/cli/tests/test_context_trim.py, plugin/cli/tests/test_skill_review.py, plugin/cli/tests/test_skill_review16.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 498 s |
| green | `make -C ../.. test` | 0 | 303 s |
| red (review fix F1) | `make -C ../.. test` | 2 | 569 s |
| green (review fix) | `make -C ../.. test` | 0 | 438 s |
| verify | `make -C ../.. check` | 0 | 250 s |

## Review

- By severity: blocker 0, major 2, minor 0, nit 1.
- By lens: task 2, spec-compliance 1, security 0.
- Open 1 (F3, nit), fixed 2 (F1, F2), waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-context-trim.md](changes/2026-12-21-context-trim.md)
