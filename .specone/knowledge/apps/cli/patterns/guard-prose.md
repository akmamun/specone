## How the guard proves a word is text, not a file

<!-- source: plugin/cli/src/specone/guard_text.py:544, updated: 2026-12-29 -->
- Use: `plugin/cli/src/specone/guard_text.py:544` (`without_text`: proves the whole call clear, else None and every word is checked)
- Helper: one `Rules` row per program in `PROGRAMS` (`plugin/cli/src/specone/guard_text.py:480`); add an option only when it means the same in every version; anything the shell may read another way is None
- Paths: `plugin/cli/src/specone/guard_text.py`
