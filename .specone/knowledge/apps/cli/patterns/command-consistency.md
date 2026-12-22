## COMMAND-CONSISTENCY: human_step

`human_step`: a `re-approve` step is the human's alone only when its `command` equals `cli_command` (a done spec's move to draft); a stale approval of an active spec names the spec skill, which moves it back to spec_review, so it prints `run:` (COMMAND-CONSISTENCY-AC03).

- Paths: `plugin/cli/src/specone/context.py`
<!-- source: plugin/cli/src/specone/context.py:1790, updated: 2026-12-22 -->

## COMMAND-CONSISTENCY: specone next` keeps one `command

`specone next` keeps one `command` (the `skill_ref` form); each portable copy swaps the rename sentence for `PORTABLE_RULE`, which turns `/specone:<name>`, `/specone-<name>` and the skill `specone-<name>` into its own tool's form (`$specone-<name>` in Codex) and never prefixes CLI commands (COMMAND-CONSISTENCY-AC02).

- Paths: `plugin/cli/src/specone/tools.py`
<!-- source: plugin/cli/src/specone/tools.py:384, updated: 2026-12-22 -->
