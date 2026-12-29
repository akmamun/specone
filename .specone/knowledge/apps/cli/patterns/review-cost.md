## How a fix review narrows and still fails closed

<!-- source: plugin/cli/src/specone/findings.py:2554, updated: 2026-12-29 -->
- Use: `plugin/cli/src/specone/findings.py:2554` (`_fix_commits`: any doubt gives a `FIX_SCOPE_FALLBACKS` code and the whole task); `_fixcheck` (`plugin/cli/src/specone/findings.py:3268`)
- Helper: a failed git call is `git_failed`, never a pass; `_red_command` reuses testrun's `spec_scoped_test`
- Paths: `plugin/cli/src/specone/findings.py`
