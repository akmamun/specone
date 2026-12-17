# Design: Native shell completion guidance (CLI-SHELL-COMPLETION)

## Host plan

None.

## Approach

Render completion guidance from the effective tool selection already used by init. Use a separate generator from prompt guidance because the command and user action differ. Include the same data in text and JSON. Do not execute tools or modify shell files.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/tests/test_init.py` | Test selected, unselected, recorded, and dry-run guidance without shell side effects | CLI-SHELL-COMPLETION-AC01, CLI-SHELL-COMPLETION-AC02, CLI-SHELL-COMPLETION-AC03, CLI-SHELL-COMPLETION-AC04 |
| `plugin/cli/src/specone/init.py` | Generate completion guidance from effective tool selection and render in text and JSON | CLI-SHELL-COMPLETION-AC01, CLI-SHELL-COMPLETION-AC02, CLI-SHELL-COMPLETION-AC03, CLI-SHELL-COMPLETION-AC04 |
| `docs/schemas/init-1.schema.json` | Add completion_guidance output shape | CLI-SHELL-COMPLETION-AC02 |
| `docs/cli-json.md` | Document completion guidance | CLI-SHELL-COMPLETION-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python standard library | Python >=3.11 | `.specone/knowledge/apps/cli/stack.md` |

## New dependencies

None.

## Tasks

- [x] 1.1 Add failing tests for selected guidance and side effects (covers: CLI-SHELL-COMPLETION-AC01, CLI-SHELL-COMPLETION-AC02, CLI-SHELL-COMPLETION-AC03, CLI-SHELL-COMPLETION-AC04)
- [x] 1.2 Implement completion guidance in init text and JSON (covers: CLI-SHELL-COMPLETION-AC01, CLI-SHELL-COMPLETION-AC02, CLI-SHELL-COMPLETION-AC03, CLI-SHELL-COMPLETION-AC04; reuse: `tools.order_tools` (`plugin/cli/src/specone/init.py:1390`))
- [ ] 1.3 Update schema and CLI JSON docs (covers: CLI-SHELL-COMPLETION-AC02; reuse: `prompt_guidance` (`docs/schemas/init-1.schema.json:274`))
