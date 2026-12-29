# Design: The guard reads commands run through a shell string (GUARD-SHELL)

## Host plan

None.

## Approach

All guard changes stay in `guard.py`; the end word changes in the two owner skills.

- AC01, AC02: a new `inner_commands(command)` returns the literal text a call hands to a known shell (`sh`, `bash`, `zsh`, `dash`, `ksh`, after the wrappers `_command_index` already skips): the first non-option word after `-c` or a flag group holding `c` (`--login`, `-o <x>` and `--` read as bash does), the joined words after `eval`, the text of `echo`/`printf` in the part before a bare shell that reads stdin, a here-string (`<<<`) and a heredoc body given to such a shell. `printf` text with `%` or `\`, and `echo -e`, are skipped. `hook_main` checks each inner string with every check, as a Bash call, breadth first up to `MAX_NESTING` (3); a string found deeper that holds `specone` is refused with the too-complex reason. Each level reads at most `MAX_COMMAND` characters, so the pass stays bounded.
- AC03: for a PowerShell call, `inner_commands` also joins the literal pieces (`'a'+'b'`, backtick escapes read by `ps_unescape`) given to `iex`, `Invoke-Expression`, `&` (with the rest of its statement) and `powershell`/`pwsh -Command`/`-c`, checked as a PowerShell call. `proof_file_write` reads `[IO.File]::` (also `System.`) `WriteAllText`, `WriteAllLines`, `WriteAllBytes`, `AppendAllText`, `Delete` (first argument) and `Copy`, `Move` (second argument) with literal string arguments.
- AC04: `_part_human_only` refuses a simple command whose program is not `grep`, `rg`, `echo`, `printf`, a text reader with a heredoc, or `git commit`/`git tag`, when its words hold a pull request review path with an `APPROVE` event, or a GraphQL `addPullRequestReview`/`submitPullRequestReview` with `APPROVE` (reason `GH_API`).
- AC05: the end word `SPECONE_OWNER_WORDS_END_<32 hex>` (one value from `secrets.token_hex(16)`, fixed) in both skills; `make skills` regenerates the copies.
- AC06: `shell_words` does not add the `\`-as-`/` form of a quoted word holding `\|` when the call runs `grep`, `egrep`, `rg`, `sed` or `awk` (not on Windows).
- AC07: docs.

Rejected: reading interpreter code (`python -c`), `-EncodedCommand` (non-goals). A pipe is matched by neighbouring parts (an `echo` part right before a bare shell part), which also refuses `echo 'specone approve X'; bash`: rare and fail-closed.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | inner shell strings, PowerShell string code and .NET writes, raw HTTP approvals, grep `\|` | GUARD-SHELL-AC01, GUARD-SHELL-AC02, GUARD-SHELL-AC03, GUARD-SHELL-AC04, GUARD-SHELL-AC06 |
| plugin/skills/approve/SKILL.md | new end word | GUARD-SHELL-AC05 |
| plugin/skills/waive/SKILL.md | new end word | GUARD-SHELL-AC05 |
| plugin/cli/tests/test_guard_shell.py | New: AC tests | GUARD-SHELL-AC01, GUARD-SHELL-AC02, GUARD-SHELL-AC03, GUARD-SHELL-AC04, GUARD-SHELL-AC05, GUARD-SHELL-AC06, GUARD-SHELL-AC07 |
| plugin/cli/tests/test_guard_gaps.py | pinned `sh -c` case moves to refused (Amended by GUARD-SHELL-AC01) | GUARD-SHELL-AC01 |
| plugin/cli/tests/test_owner_commands_skills.py | pinned end word (Amended by GUARD-SHELL-AC05) | GUARD-SHELL-AC05 |
| plugin/cli/tests/test_waiver_human.py | pinned end word (Amended by GUARD-SHELL-AC05) | GUARD-SHELL-AC05 |
| plugin/cli/tests/test_flow_trim.py | pinned end word (Amended by GUARD-SHELL-AC05) | GUARD-SHELL-AC05 |
| docs/security.md | what is read and what is not | GUARD-SHELL-AC07 |
| docs/cli-json.md | guard row | GUARD-SHELL-AC07 |
| specs/features/guard-gaps/spec.md | History line (`sh -c` constraint) | GUARD-SHELL-AC01 |
| specs/features/human-only/spec.md | History line (`eval` constraint) | GUARD-SHELL-AC02 |
| specs/features/approve-pr/spec.md | History line (AC06) | GUARD-SHELL-AC04 |
| specs/features/security-harden/spec.md | History line (AC02) | GUARD-SHELL-AC03 |
| specs/features/owner-commands/spec.md | History line (AC02) | GUARD-SHELL-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `shlex` | python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

### 1. Failing tests (plugin/cli/tests/test_guard_shell.py)

- [x] 1.1 Write failing tests for AC01 to AC04 and AC06 (covers: GUARD-SHELL-AC01, GUARD-SHELL-AC02, GUARD-SHELL-AC03, GUARD-SHELL-AC04, GUARD-SHELL-AC06; reuse: hook_main (plugin/cli/src/specone/guard.py:3400))
- [x] 1.2 Write failing tests for AC05 and AC07 (covers: GUARD-SHELL-AC05, GUARD-SHELL-AC07; reuse: test_owner_commands_skills.py)

### 2. Code

- [x] 2.1 Inner shell strings, eval, pipes, here-strings and heredocs checked in `hook_main` (covers: GUARD-SHELL-AC01, GUARD-SHELL-AC02; reuse: _command_index (plugin/cli/src/specone/guard.py:1597))
- [x] 2.2 PowerShell string code and .NET writes (covers: GUARD-SHELL-AC03; reuse: ps_unescape (plugin/cli/src/specone/guard.py:2423))
- [x] 2.3 Raw HTTP approvals (covers: GUARD-SHELL-AC04; reuse: _gh_api_approves (plugin/cli/src/specone/guard.py:1040))
- [x] 2.4 Skill end word, grep `\|`, docs and History lines (covers: GUARD-SHELL-AC05, GUARD-SHELL-AC06, GUARD-SHELL-AC07; reuse: shell_words (plugin/cli/src/specone/guard.py:285))
