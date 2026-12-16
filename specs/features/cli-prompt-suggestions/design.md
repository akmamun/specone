# Design: Native prompt-suggestion guidance for Codex and Copilot (CLI-PROMPT-SUGGESTIONS)

## Host plan

None.

## Approach

Build guidance entries from init's effective selected tool names and render the same entries in the human report and JSON. Use only verified native CLI usage information; do not imply a prompt-suggestion toggle or change tool settings.

- Reject reusing shell-completion guidance: prompt use and Tab completion are distinct.
- Reject modifying tool settings: no verified Codex or Copilot prompt-suggestion toggle is documented.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/tests/test_init.py` | Test selected guidance in text/JSON, empty selection, and dry-run non-effects | CLI-PROMPT-SUGGESTIONS-AC01 |
| `plugin/cli/src/specone/init.py` | Build guidance from selected tools and include it in report and result | CLI-PROMPT-SUGGESTIONS-AC01 |
| `docs/schemas/init-1.schema.json` | Add required `prompt_guidance` array shape | CLI-PROMPT-SUGGESTIONS-AC01 |
| `docs/cli-json.md` | Document `prompt_guidance` | CLI-PROMPT-SUGGESTIONS-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python standard library (`json`, strings) | Python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for CLI-PROMPT-SUGGESTIONS-AC01 (covers: CLI-PROMPT-SUGGESTIONS-AC01)
- [ ] 1.2 Add selected-tool guidance to text and JSON, schema, and docs (covers: CLI-PROMPT-SUGGESTIONS-AC01; reuse: `_report` (`plugin/cli/src/specone/init.py:1375`))
