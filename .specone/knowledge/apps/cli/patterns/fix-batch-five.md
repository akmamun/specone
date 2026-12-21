# Patterns from FIX-BATCH-FIVE

## How the guard reads bash forms of a word

- Use: `human_only` first rewrites each unquoted `$'...'` as single-quoted decoded text (`_ansi_c`), then expands brace lists per simple command (`_expand_words`) with one budget shared by the whole command (256 words, 1024 steps, 2048 marks); past it, or on an error, a specone command is refused as too complex. The CLI word is `_cli_name` (any case, `.cmd`/`.exe`/`.bat`/`.py`). Test new guard forms through the hook with the `denied`/`silent` helpers and keep the 64,000-character timing check (FIX-BATCH-FIVE-AC01, AC02).
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_fix_batch_five.py`

<!-- source: plugin/cli/src/specone/guard.py:229, updated: 2026-12-21 -->
