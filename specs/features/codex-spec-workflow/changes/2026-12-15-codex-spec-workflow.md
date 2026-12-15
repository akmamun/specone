# Change note: Supported AI tools can discover and run the specone spec workflow (CODEX-SPEC-WORKFLOW)

- Type: feature
- Date: 2026-12-15
- Spec: `specs/features/codex-spec-workflow/spec.md`
- Commit range: `1d6f4af6b49fa9410b29add212457423961a1444..7314071cf01683210e8242dc2ea283f9468a4186`

## What changed

Projects can install the specone spec workflow for Codex and other supported skill tools. Codex users can invoke it with `$specone-spec` or choose it from `/skills`. Its skill description covers starting from an idea and resuming by spec ID. Claude Code continues to expose `/specone:spec` through the plugin.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CODEX-SPEC-WORKFLOW-AC01 | new | `plugin/cli/tests/test_tools.py` |
| CODEX-SPEC-WORKFLOW-AC02 | new | `plugin/cli/tests/test_codex_spec_workflow.py`, `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC03 | new | `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC04 | new | `plugin/cli/tests/test_skill_spec.py` |
| CODEX-SPEC-WORKFLOW-AC05 | new | `plugin/cli/tests/test_skill_spec.py` |

## Decisions made during the work

- The user chose native skill discovery over an in-chat ghost-text prompt hint.
- The user included the Claude plugin entry alongside Codex and other skill-based tools.
- No dependencies were added. No review findings were waived, and no forced moves were used.

## Follow-ups

- None.
