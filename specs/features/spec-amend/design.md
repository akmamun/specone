# Design: SPEC-AMEND

## Host plan

None.

## Approach

A new internal command `specone amend <ID> --note -` in `amend.py`. It reuses `approve.changed_acs` (the changed and added AC IDs from the approved `ac_hashes`), writes the History line into spec.md, and moves the spec with the existing state machine (`done` -> `draft` -> `spec_review`; other states -> `spec_review`). The spec and fix skills call it in place of the hand steps.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/amend.py | new command | SPEC-AMEND-AC01 |
| plugin/cli/src/specone/cli.py | register `amend` | SPEC-AMEND-AC01 |
| docs/cli-json.md, docs/schemas/amend-1.schema.json | JSON output | SPEC-AMEND-AC01 |
| plugin/skills/spec/reopen.md, plugin/skills/fix/SKILL.md | use `specone amend` | SPEC-AMEND-AC02 |
| plugin/cli/ARCHITECTURE.md | module list names amend.py | SPEC-AMEND-AC01 |
| plugin/cli/tests/test_skill_fix.py, plugin/cli/tests/test_skill_spec_review.py | reopen tests follow amended SKILL-FIX-AC02, SKILL-SPEC-REVIEW-AC03 | SPEC-AMEND-AC02 |
| plugin/cli/tests/test_spec_amend.py | new tests | SPEC-AMEND-AC01, SPEC-AMEND-AC02 |

## Tasks

- [ ] 1. Failing tests for both ACs (SPEC-AMEND-AC01, SPEC-AMEND-AC02). new pattern: amend command tests with a temp project
- [ ] 2. `specone amend` command, schema and docs (SPEC-AMEND-AC01). reuse: plugin/cli/src/specone/approve.py:285 (changed_acs)
- [ ] 3. Spec and fix skills use it; never shown to the user (SPEC-AMEND-AC02). new pattern: skill wording only
