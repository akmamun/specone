feat(STEP-KNOWLEDGE): each build step gets only the knowledge it uses

## What changed

- `specone context --role plan|test|implement|review`: each role keeps only its knowledge files (role table in docs/cli-json.md); every other field is unchanged; tokens are computed from the smaller bundle; other values exit 2.
- Plan, test-writer, implementer, the fix skill's test call and the full-lane task calls pass their role; review keeps `--role review`.
- `specone.context/1` gains the new `role` values.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| STEP-KNOWLEDGE-AC01 | Each role gets its own knowledge files | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC02 | Only the knowledge rows change | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC03 | The contract only grows | `plugin/cli/tests/test_step_knowledge.py` |
| STEP-KNOWLEDGE-AC04 | Skills and agents ask for their role | `plugin/cli/tests/test_step_knowledge.py`, `plugin/cli/tests/test_skill_plan.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-15T08:31:53Z |
| green | `make -C ../.. test` | 0 | 2026-12-15T08:44:59Z |

## Review

Findings: minor 2, nit 2 (task 1, spec-compliance 2, security 1). No blockers or majors. Open 4, fixed 0, accepted 0, waived 0.

## Waivers

Waivers: none

## Change note

[specs/features/step-knowledge/changes/2026-12-15-step-knowledge.md](changes/2026-12-15-step-knowledge.md)
