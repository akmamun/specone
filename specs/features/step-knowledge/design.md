# Design: Each build step gets only the knowledge it uses (STEP-KNOWLEDGE)

## Host plan

None.

## Approach

Turn the single `role == "review"` filter in `build_context` into a role table: one constant maps each role to the file names it keeps, plus the app's `lessons.md` for `implement`; matching module files stay as today. The argparse `choices` come from the table's keys, so `verify` and any other value exit 2. Warnings are built before the filter and tokens after it, so AC02 needs no other change. Skills and agents only gain `--role <role>` in the commands the spec names; copies come from `make skills`.

- Rejected: a filter per role (three more `if` blocks): four ways to do one thing.
- Rejected: filtering inside `knowledge_files`: it would drop `warnings` for left-out files and touch more of context.py.
- Rejected: a config option for the table: no AC needs it.
- Risks: a skill grows past the `test_skill_trim.py` ceiling; a code span must stay on one line (`test_fix_batch_two.py`); existing tests may pin the old command text.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/src/specone/context.py` | Role table constant; one filter for all roles; `--role` choices and help | STEP-KNOWLEDGE-AC01, STEP-KNOWLEDGE-AC02 |
| `docs/schemas/context-1.schema.json` | `role` enum: `plan`, `test`, `implement`, `review`, null; description | STEP-KNOWLEDGE-AC03 |
| `docs/cli-json.md` | Role table under `specone.context/1` | STEP-KNOWLEDGE-AC03 |
| `plugin/skills/plan/SKILL.md` | `--role plan` at the step 1 call, the step 3 mention and the handoff restart | STEP-KNOWLEDGE-AC04 |
| `plugin/skills/fix/SKILL.md` | `--role test` at the test-writer call | STEP-KNOWLEDGE-AC04 |
| `plugin/skills/implement/full-lane.md` | `--role <role>` at both `--task` calls, plus the `<role>` sentence | STEP-KNOWLEDGE-AC04 |
| `plugin/agents/architect.md` | `--role plan` at the caller-input line | STEP-KNOWLEDGE-AC04 |
| `plugin/agents/test-writer.md` | `--role test` in both calls | STEP-KNOWLEDGE-AC04 |
| `plugin/agents/implementer.md` | `--role implement` in both calls | STEP-KNOWLEDGE-AC04 |
| `plugin/cli/src/specone/templates/skills/` | Regenerated with `make skills`, never by hand | STEP-KNOWLEDGE-AC04 |
| `plugin/cli/tests/test_step_knowledge.py` | New: tests for all four ACs | STEP-KNOWLEDGE-AC01, STEP-KNOWLEDGE-AC02, STEP-KNOWLEDGE-AC03, STEP-KNOWLEDGE-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python (stdlib only) | >=3.11 | stack.md |
| `argparse` `add_argument(choices=...)` | stdlib of Python >=3.11 | code in `plugin/cli/src/specone/context.py` |
| `pathlib.PurePosixPath.name`, `.parts` | stdlib of Python >=3.11 | code in `plugin/cli/src/specone/context.py` |

## New dependencies

None.

## Tasks

### Phase 1: tests

- [ ] 1.1 Write failing tests for the role bundles, the unchanged other fields, the usage error, the schema enum and the `docs/cli-json.md` role table in `plugin/cli/tests/test_step_knowledge.py`; reuse: the `--role review` case (plugin/cli/tests/test_context.py:570) and `check` in `plugin/cli/tests/schema_check.py` (covers: STEP-KNOWLEDGE-AC01, STEP-KNOWLEDGE-AC02, STEP-KNOWLEDGE-AC03)
- [ ] 1.2 Write failing tests that read every `specone context` command in `plugin/skills/`, `plugin/agents/` and the generated copies, and update existing expectations that pin the old command text (search the tests first); reuse: one subTest per copy (plugin/cli/tests/test_skill_review.py:1294) (covers: STEP-KNOWLEDGE-AC04)

### Phase 2: code

- [ ] 2.1 Role table and one filter in `plugin/cli/src/specone/context.py`, `--role` choices from the table; reuse: the review filter (plugin/cli/src/specone/context.py:553) (covers: STEP-KNOWLEDGE-AC01, STEP-KNOWLEDGE-AC02)
- [ ] 2.2 Widen the `role` enum in `docs/schemas/context-1.schema.json` and add the role table to `docs/cli-json.md`; reuse: the existing enum (docs/schemas/context-1.schema.json:21) (covers: STEP-KNOWLEDGE-AC03)
- [ ] 2.3 Add `--role` to the named commands in `plugin/skills/plan/SKILL.md`, `plugin/skills/fix/SKILL.md`, `plugin/skills/implement/full-lane.md`, `plugin/agents/architect.md`, `plugin/agents/test-writer.md`, `plugin/agents/implementer.md`, then run `make skills`; reuse: `render_portable` (plugin/cli/src/specone/tools.py:390) (covers: STEP-KNOWLEDGE-AC04)
