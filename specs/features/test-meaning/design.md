# Design: Tests check meaning, not layout (agent rule) (TEST-MEANING)

## Host plan

None.

## Approach

- One new Rules bullet in `plugin/agents/test-writer.md` ("facts, not layout", with the layout-AC exception).
- The existing implementer bullet about a test that looks wrong gains one sentence for the "laid out differently" case.
- `make skills` regenerates the 3 portable copies.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/agents/test-writer.md | new Rules bullet | AC01 |
| plugin/agents/implementer.md | extend the test-looks-wrong bullet | AC01 |
| plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md | regenerated | AC01 |
| plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md | regenerated | AC01 |
| plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md | regenerated | AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Claude Code subagent files | current docs | https://code.claude.com/docs/en/sub-agents, read 2026-12-19 |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for both rules and byte-identical copies in plugin/cli/tests/test_test_meaning.py (covers: TEST-MEANING-AC01)
- [ ] 2.1 Add the two rules and run `make skills` (covers: TEST-MEANING-AC01; reuse: Rules section (plugin/agents/test-writer.md:52), test-looks-wrong rule (plugin/agents/implementer.md:44))
