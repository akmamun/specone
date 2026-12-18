fix(CLI-PROMPT-SUGGESTIONS): native prompt-suggestion guidance for Codex and Copilot

## What changed

- `specone init` shows native prompt-use guidance for each selected Codex or Copilot tool, with a link to the tool's own docs.
- The JSON result has a `prompt_guidance` array of `{tool, guidance, docs_url}`, empty when neither tool is selected; it is also filled with `--dry-run`.
- The guidance is information only: init changes no Codex or Copilot setting, runs neither tool and names no prompt-suggestion toggle.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-PROMPT-SUGGESTIONS-AC01 | Show verified guidance for selected tools | `plugin/cli/tests/test_init.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-16T04:47:29Z |
| green | `make -C ../.. test` | 0 | 2026-12-16T17:22:57Z |

Verify: `make -C ../.. check` passed at e8339e96 (2026-12-18, recorded in `state.json`); spec sync has no mismatches.

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[changes/2026-12-18-cli-prompt-suggestions.md](changes/2026-12-18-cli-prompt-suggestions.md)
