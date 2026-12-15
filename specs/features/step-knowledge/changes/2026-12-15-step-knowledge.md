# Change note: Each build step gets only the knowledge it uses (STEP-KNOWLEDGE)

- Type: feature
- Date: 2026-12-15
- Spec: `specs/features/step-knowledge/spec.md`
- Commit range: 065d164..HEAD

## What changed

- `specone context --role` accepts `plan`, `test` and `implement` besides `review`. Each role keeps only its knowledge files: `plan` stack.md, architecture.md, every conventions.md and matching module files; `test` stack.md, every conventions.md and matching module files; `implement` the same plus the app's lessons.md. Every other field (warnings, patterns, task) is as without `--role`; `estimated_tokens` and `over_budget` are computed from the smaller bundle. Any other role value exits 2.
- The plan skill and architect pass `--role plan`; the test-writer and the fix skill's test call pass `--role test`; the implementer passes `--role implement`; the full-lane task calls pass the started agent's role. The review skill and reviewer agents keep `--role review`.
- `specone.context/1` gains the new `role` values; docs/cli-json.md has the role table.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| STEP-KNOWLEDGE-AC01 | changed | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC02 | changed | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC03 | changed | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC04 | changed | `plugin/cli/tests/test_step_knowledge.py`, `plugin/cli/tests/test_skill_plan.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-14: amended after the consistency review (role table, no `verify` role, no SPEC-CLAIM dependency), re-approved.
- Owner, 2026-12-15: build speed rules applied (one review round; no majors found).
- Owner, 2026-12-15, spec sync: AC04 names the two reviewer agents that keep `--role review`; re-approved.
- Open, non-blocking: `modules`-part match keeps module files under any `modules` folder (same as the old review filter); a docs test checks only lessons.md for `implement`; a doc wording nit (estimated_tokens also change). No waivers and no forced moves.

## Follow-ups

- Narrow the module match to `<app knowledge folder>/modules/`.
