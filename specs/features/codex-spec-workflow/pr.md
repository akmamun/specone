feat(CODEX-SPEC-WORKFLOW): support Codex skill discovery

## What changed

Projects can install the specone spec workflow for Codex and other supported skill tools. Codex users can invoke it with `$specone-spec` or choose it from `/skills`. Its skill description covers starting from an idea and resuming by spec ID. Claude Code continues to expose `/specone:spec` through the plugin.

## Acceptance criteria

| AC ID | Title | Test files |
|---|---|---|
| CODEX-SPEC-WORKFLOW-AC01 | Setup installs the spec workflow for selected tools | `plugin/cli/tests/test_tools.py` |
| CODEX-SPEC-WORKFLOW-AC02 | Skill metadata supports native discovery | `plugin/cli/tests/test_codex_spec_workflow.py`, `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC03 | An idea starts the feature workflow | `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC04 | A spec ID resumes its workflow | `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC05 | The Claude plugin exposes the spec workflow | `plugin/cli/tests/test_skill_spec.py` |

## Red and green

- Red: `make -C ../.. test` — exit 2, 2026-12-15 13:03:11 UTC.
- Green: `make -C ../.. test` — exit 0, 2026-12-15 15:14:03 UTC (108 modules, 3,420 tests).
- Final check: `make -C ../.. check` — exit 0, 2026-12-15 15:16:42 UTC.

## Review

Review: no findings. Blocker 0, major 0, minor 0, nit 0; open 0, fixed 0, waived 0.

## Waivers

Waivers: none.

## Change note

[2026-12-15-codex-spec-workflow.md](changes/2026-12-15-codex-spec-workflow.md)
