# Patterns from GUARD-GAPS-TWO

## How the guard reads the CLI kept in a shell variable

<!-- source: plugin/cli/src/specone/guard.py:1888, updated: 2026-12-27 -->

- Use: `plugin/cli/src/specone/guard.py:1888` (`_human_only` reads the parts in order once; `_CliNames` keeps the CLI variables set so far, as a view over the outer call, never copied)
- Helper: each quoted substitution is checked at its own part, against the names set by then (a later assignment does not count); a substitution no part held (an unquoted heredoc body) gets all the call's names, failing closed. A human-only word wins over `VARIABLE_CLI`. Keep it linear: test with counted work, not wall time
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_guard_gaps_two.py`
