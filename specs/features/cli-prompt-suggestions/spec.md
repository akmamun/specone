---
id: CLI-PROMPT-SUGGESTIONS
title: Native prompt-suggestion guidance for Codex and Copilot
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/init.py
  - plugin/cli/tests/test_init.py
  - docs/schemas/init-1.schema.json
  - docs/cli-json.md
test: make -C ../.. test
tests: [plugin/cli/tests/test_init.py]
depends_on: []
last_reviewed: 2026-12-18
---

# Native prompt-suggestion guidance for Codex and Copilot

## Purpose

Developers setting up Codex or Copilot want verified native guidance for starting a prompt, without Specone changing either tool's settings.

## Users and scenarios

- A maintainer initializes a project for Codex or Copilot and wants to know how its native CLI handles starter prompts.

## Requirements

- When Codex or Copilot is selected for initialization, the system shall show verified native prompt-use guidance without modifying tool settings or executing a tool.

## Acceptance criteria

### CLI-PROMPT-SUGGESTIONS-AC01: Show verified guidance for selected tools

- **Given** Codex, Copilot, both, or neither are selected explicitly or already recorded for `specone init`
- **When** `specone init` completes, including with `--json` or `--dry-run`
- **Then** the human-readable report shows guidance only for selected tools: Codex guidance describes its CLI welcome-screen starter prompts and links to `https://developers.openai.com/codex/cli/`; Copilot guidance describes its interactive prompting and links to `https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-cli`
- **And** the JSON result contains a `prompt_guidance` array with one `{tool, guidance, docs_url}` entry for each selected Codex or Copilot tool, or an empty array when neither is selected
- **And** the guidance claims no undocumented prompt-suggestion toggle, and `specone init` does not modify Codex or Copilot settings, execute either tool, or change Claude setup

## Constraints and non-goals

- Guidance is informational; Specone does not install tools, execute commands, or modify tool settings.
- The guidance covers prompt use in the native Codex and Copilot CLIs, not terminal Tab completion.
- No new dependency.

## Glossary

- **Prompt guidance:** information about starting a prompt in a tool's native CLI.

## Open questions

## History

- 2026-12-16: Created.
- 2026-12-18: Done (full lane); change note changes/2026-12-18-cli-prompt-suggestions.md.
- 2026-12-25: Amended by E2E-FIXES: CLI-PROMPT-SUGGESTIONS-AC01: the text guidance shows only on the run that places the tool's skills; the JSON is unchanged (owner decision 2026-12-25). AC text unchanged.
- 2026-12-27: Amended by OWNER-INPUT-AC06: CLI-PROMPT-SUGGESTIONS-AC01: `specone init` now writes the specone guard hook into the Codex, Copilot CLI and Gemini CLI hook files; it still changes no other tool setting. AC text unchanged.
