# Patterns from NEXT-SUGGEST

## How we test a plugin mod's JavaScript without a JS dependency

- Use: `plugin/cli/tests/test_next_suggest_mod.py:36` (reads `const NEXT_LINE = /.../` and `const KNOWN_FORM = /.../` from the mod, compiles each with Python `re`, then checks inputs it must accept and must refuse)
- Helper: each regex is one `const NAME = /<source>/` line with no flags, and its source is also valid Python `re` syntax (`plugin/hooks/next-suggest.js:6`, `:10`). The mod uses only the mods API (no import, no package). Each hook catches its own errors and passes the event on unchanged. The mod is declared in `plugin/hooks/hooks.json` under `modules`.
- Paths: `plugin/hooks/next-suggest.js`, `plugin/cli/tests/test_next_suggest_mod.py`

<!-- source: plugin/cli/tests/test_next_suggest_mod.py:36, updated: 2026-12-25 -->
