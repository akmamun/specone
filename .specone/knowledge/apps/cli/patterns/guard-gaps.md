# Patterns from GUARD-GAPS

## How the guard reads a specone command

- Use: The `--force` guard refuses `specone <command> ... --force` after any prefix and any number of global flags (help before the force lets it through), plus the FIX-BATCH-FOUR-AC07 command-word rule; command names come from `_command_names()` (source search, no imports); `$'...'` words are read without the `$` (GUARD-GAPS-AC01, AC02).
- Paths: `plugin/cli/src/specone/guard.py`

<!-- source: plugin/cli/src/specone/guard.py:495, updated: 2026-12-21 -->
