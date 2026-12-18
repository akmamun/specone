# Patterns from CLI-PROMPT-SUGGESTIONS

## init shows per-tool guidance from the effective tool selection

- Use: `_prompt_guidance` in `plugin/cli/src/specone/init.py` builds one `{tool, guidance, docs_url}` entry per selected tool (ordered with `tools.order_tools`); the same list goes into the JSON result and the text report, also with `--dry-run`. It only informs: no tool is run and no tool setting is written.
- Helper: `_prompt_guidance` in `plugin/cli/src/specone/init.py`
- Paths: `plugin/cli/src/specone/init.py`

<!-- source: plugin/cli/src/specone/init.py:1375, updated: 2026-12-18 -->
