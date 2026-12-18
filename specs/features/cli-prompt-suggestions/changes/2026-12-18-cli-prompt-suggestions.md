# Change note: Native prompt-suggestion guidance for Codex and Copilot (CLI-PROMPT-SUGGESTIONS)

- Type: fix
- Date: 2026-12-18
- Spec: `specs/features/cli-prompt-suggestions/spec.md`
- Commit range: <!-- base..head: the branch equals main (58b327a9); the code shipped in v0.26.0 (39b5a10e) -->

## What changed

- `specone init` now shows native prompt-use guidance for each selected Codex or Copilot tool, as required by CLI-PROMPT-SUGGESTIONS-AC01 (new).
- Codex: use the starter prompts shown on the Codex CLI welcome screen, or type a request; links to `https://developers.openai.com/codex/cli/`.
- Copilot: start Copilot CLI in interactive mode and type a request; links to `https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-cli`.
- The JSON result has a `prompt_guidance` array of `{tool, guidance, docs_url}`, empty when neither tool is selected. It is also filled with `--dry-run`.
- The guidance is information only: init changes no Codex or Copilot setting, runs neither tool and names no prompt-suggestion toggle.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-PROMPT-SUGGESTIONS-AC01 | new | `plugin/cli/tests/test_init.py` |

## Decisions made during the work

- No waivers and no forced moves.
- Shell-completion guidance was not reused: prompt use and Tab completion are different things (design.md).

## Follow-ups

- None.
