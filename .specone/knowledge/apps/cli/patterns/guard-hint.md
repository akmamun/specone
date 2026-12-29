## How the guard fails closed on unclear text

<!-- source: plugin/cli/src/specone/guard.py:5254, updated: 2026-12-29 -->
- Use: `plugin/cli/src/specone/guard.py:5254` (`_ps_unclear_hash`; `_powershell_inner` reads every runner after it as code) and `plugin/cli/src/specone/guard.py:5398` (`_names_pathspecs`: raw and decoded forms)
- Helper: add decoded forms, never fewer; `_bash_writes` checks a part before its own rollback
- Paths: `plugin/cli/src/specone/guard.py`
