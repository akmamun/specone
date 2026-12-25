## How the guard tells prose heredocs from commands

- Use: `plugin/cli/src/specone/guard.py:449` (`_text_heredocs` drops a heredoc body only when every simple command in the call is a text reader by `_text_reader` at `guard.py:394`; a secret name in a dropped body counts only when written as a path, via `PATH_NAME`)
- Rule: a text reader is bare `cat`, `tee`, `specone`, or `git`/`gh` with a subcommand from `TEXT_SUBCOMMANDS` (`guard.py:349`); any `$`, `!`, quoted program name, `-c`/`--config`, path flag (`--stdin-paths`, `--pathspec-from-file` or a prefix) or non-plain write target makes the body checked word by word again
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_e2e_fixes_guard.py`
- Why: E2E-FIXES-AC01 lets prose like "Never commit credentials" through while a body fed to a shell or another program stays checked; each limit closes a bypass found in review (F1 alias, F2 write-then-run, F12 path flags, F16 prefixes, F17/F18 quoting). Add a new reader only with a test that a body it could run is still refused.
<!-- source: plugin/cli/src/specone/guard.py:345, updated: 2026-12-25 -->
