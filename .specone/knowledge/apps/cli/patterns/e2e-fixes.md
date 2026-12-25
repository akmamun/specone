## How the guard tells prose heredocs from commands

- Use: `plugin/cli/src/specone/guard.py:478` (`_text_heredocs` drops a heredoc body only when every simple command in the call is a text reader by `_text_reader` at `plugin/cli/src/specone/guard.py:416`; a secret name in a dropped body counts only when written as a path, via `PATH_NAME`)
- Rule: a text reader is bare `cat`, `tee`, `specone`, or `git`/`gh` with a subcommand from `TEXT_SUBCOMMANDS` (`plugin/cli/src/specone/guard.py:349`); any `$`, `!`, quoted program name, `-c`/`--config`, path flag (`--stdin-paths`, `--pathspec-from-file` or a prefix) or non-plain write target makes the body checked word by word again, and so does a CR anywhere in the call, a delimiter that is not a plain word (`[A-Za-z0-9_]+`) or a body not closed by a line exactly equal to it (`_heredoc_scan` `exact`), since bash compares the delimiter line exactly
- Rule: before the subcommand only `git -C <dir>`, git's no-value flags (`GIT_PLAIN_FLAGS`, `plugin/cli/src/specone/guard.py:371`) and `--name=value` flags other than `--config*` and `--exec-path` may come; a flag with a separate value (`git --namespace commit x`) hides the real subcommand, so the body stays checked
- Paths: `plugin/cli/src/specone/guard.py`, `plugin/cli/tests/test_e2e_fixes_guard.py`
- Why: E2E-FIXES-AC01 lets prose like "Never commit credentials" through while a body fed to a shell or another program stays checked; each limit closes a bypass found in review (F1 alias, F2 write-then-run, F12 path flags, F16 prefixes, F17/F18 quoting, the gap audit's CR and trailing-space delimiters, F20 flags that hide the subcommand). Add a new reader only with a test that a body it could run is still refused.
<!-- source: plugin/cli/src/specone/guard.py:345, updated: 2026-12-25 -->

## A refusal prints the step `specone next` text prints

- Use: `plugin/cli/src/specone/state.py:1424` (`refusal_step`)
- Rule: for a human-only step print `you run: <owner_command>` only when it starts with `/` (the plugin's slash command); the `! <cli_command>` prompt form of copied Claude Code skills is not a terminal command, so print the plain `cli_command`
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/tests/test_e2e_fixes_refusal.py`
- Why: E2E-FIXES-AC05 (amended by NEXT-SUGGEST-AC04); a refusal is read in a terminal, like `specone next` text, which prints `you run: <cli_command>`.
<!-- source: plugin/cli/src/specone/state.py:1424, updated: 2026-12-25 -->
