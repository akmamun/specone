---
id: GUARD-SHELL
title: The guard reads commands run through a shell string
status: active
owner: akmamun
app: cli
code: [docs/cli-json.md, docs/security.md, plugin/cli/src/specone/guard.py, plugin/skills/approve/SKILL.md, plugin/skills/waive/SKILL.md]
tests: []
depends_on: [HUMAN-ONLY, GUARD-GAPS, GUARD-GAPS-TWO, SECURITY-HARDEN, APPROVE-PR, OWNER-COMMANDS, E2E-FIXES]
last_reviewed: 2026-12-28
---

# The guard reads commands run through a shell string

## Purpose

The specone guard refuses an agent's human-only commands (`specone
approve`, waivers, `--force`) and its writes to proof files. The v0.34
security audit (AT-02, AT-08, AT-09, AT-12, SC-12) found forms it does not
read. The most common is a command inside a shell string: `bash -lc
"specone approve X"`. Codex-style agents wrap many commands this way, so
the guard can miss even an approval made by mistake. Others are `eval`
with quoted words, a string piped into `sh`, PowerShell's
`Invoke-Expression` and `[IO.File]::WriteAllText`, and a pull request
approval sent with `curl`. The owner's own approve and waive skills also
end their words with a fixed marker that pasted text could match. And a
`\|` in a grep pattern is read as a Windows path. This spec closes these
gaps and fixes that false refusal.

## Users and scenarios

- A Codex agent runs `bash -lc "specone approve DEMO"`; the guard refuses
  it, as it refuses the plain command.
- An agent pipes `echo 'specone approve X'` into `bash`; it is refused.
- An agent in PowerShell runs `Invoke-Expression ('spec'+'one approve X')`;
  it is refused.
- An agent sends `curl -X POST .../pulls/1/reviews -d '{"event":"APPROVE"}'`;
  it is refused.
- The owner pastes a reason that holds the old end marker into
  `/specone:waive`; the words reach the CLI and nothing else runs.
- An agent runs `grep "secrets\|protected" src/app.py`; it is allowed.

## Requirements

- When a known shell runs a literal command string, the system shall check
  that string as a command.
- When `eval`, a pipe or a here-string feeds literal text to a shell, the
  system shall check that text as a command.
- When PowerShell runs a literal string as code or writes a proof file
  through .NET, the system shall refuse it like the plain form.
- When any command sends a pull request review with the event `APPROVE`,
  the system shall refuse it.
- When the owner's words hold the old end marker, the system shall still
  pass them to the CLI as text only.
- When a command word is matched only by the `*.env` secret pattern and
  is a code name (AC06) that names no existing file, the
  system shall not treat it as a secret file.
- When a shell that reads stdin appears before a heredoc's `<<` on the
  same command line, the system shall check the heredoc text as a command.
- If the guard cannot split the command before a heredoc's `<<`, then the
  system shall treat the heredoc as fed to a shell.
- If the guard cannot split a part of a command, or the command is over
  `MAX_COMMAND`, then the system shall refuse a pull request approval in
  its raw text whatever the program.

## Acceptance criteria

### GUARD-SHELL-AC01: Shell `-c` strings are checked as commands

- **Given** the guard, in Claude Code and with `--host codex|copilot|gemini`
- **When** a command word whose last path part is `sh`, `bash`, `zsh`,
  `dash` or `ksh` (also after a wrapper the guard already reads, such as
  `env`, `exec`, `sudo` or `nohup`) has `-c`, or a joined flag group that
  holds `c` (`-lc`, `-ic`, `-ec`), followed by a literal string
- **Then** the guard runs all its checks on that string as a command
  (human-only, proof-file write, secret file, `[secrets]` write), nested
  up to the existing `MAX_NESTING` limit, and refuses with the same reason
- **And** for example `bash -c "specone approve DEMO"`, `bash -lc 'specone
  approve DEMO'`, `zsh -c 'cat .env'` and `sh -c 'specone state set A done
  --force'` are refused, and so are `bash --login -c '...'`, `bash -o
  pipefail -c '...'` and `bash -c -- '...'` (the first non-option word after
  `-c` is the string); `bash -lc 'ls'` and `echo "specone approve"` are
  allowed
- **And** a shell string nested deeper than `MAX_NESTING` (3) is refused
  with the too-complex reason when it holds `specone` after quote and
  backslash removal (`$'...'` and `$"..."` included, so `spec$'o'ne`
  counts), and allowed otherwise
- **And** past `MAX_INNER` (32) inner command strings in one call, the
  call is refused with the too-complex reason when any further string is
  not blank, instead of reading on
- **And** a command over `MAX_COMMAND` (64,000) characters is not read for
  inner strings; it is refused, as before, when it holds `specone` in any
  letter case

### GUARD-SHELL-AC02: `eval` words, shell pipes and here-strings are checked

- **Given** the same guard
- **When** `eval` is followed by literal words, or literal text reaches a
  known shell (AC01's names) through a pipe from `echo` or `printf`, a
  here-string (`<<<`) or a heredoc
- **Then** the guard joins the words or takes the text after shell quote
  removal, and checks it as AC01 does
- **And** for example `eval 'spec''one approve DEMO'`, `echo 'specone approve
  X' | bash`, `printf 'specone approve X' | sh -s` and `bash <<< 'specone
  approve X'` are refused; `echo hello | bash` is allowed
- **And** a shell reads stdin when it has no operand, `-s`, the operand
  `-`, `/dev/stdin`, `/dev/fd/0` or `/proc/self/fd/0`, or a first operand
  that holds `$` or a backtick (a variable or command substitution, which
  may be empty; strict on purpose); a pipe is `|` or `|&`, also across a
  line break; `;`, `&&` and `||` are not pipes; a shell inside a
  `{ ...; }` group or `( ... )` subshell that a pipe feeds counts too:
  `echo 'specone approve X' | { bash; }` and
  `echo 'specone approve X' | bash $EMPTY` are refused
- **And** a heredoc's text counts as given to a known shell when any
  simple command on its command line, before its `<<`, is a shell that
  reads stdin, also one inside `$(...)`, a `{ ...; }` group or a
  `( ... )` subshell (review F21): `bash $(true) <<B`, `bash "$(true)" <<B`,
  ``bash `true` <<B``, `bash $EMPTY <<B`, `{ bash; } <<B` and
  `( bash ) <<B` with `specone approve X` in the text are refused; the
  rule is strict, so `echo x | bash; cat <<B` with that text is refused
  too; `cat <<B` with the same text alone stays allowed
- **And** a heredoc whose command, up to its `<<`, the guard cannot split
  into words counts as given to a shell
- **And** text the guard cannot see stays allowed, as today: `eval "$cmd"`,
  a script file, a command substitution, and `printf` text with a `%`
  directive or escape, or `echo -e` text (named in AC07)

### GUARD-SHELL-AC03: PowerShell string code and .NET writes are refused

- **Given** a PowerShell tool call (SECURITY-HARDEN-AC01)
- **When** `iex`, `Invoke-Expression`, the call operator `&`, or
  `powershell`/`pwsh` with `-Command` or `-c` gets literal strings, joined
  with `+` or not, with backtick escapes
- **Then** the guard joins the pieces and checks the result as a
  PowerShell command; `Invoke-Expression ('spec'+'one approve X')`,
  ``iex "spec`one approve X"`` and `& ('spec'+'one') approve X` are refused
- **And** `[IO.File]::WriteAllText`, `WriteAllLines`, `WriteAllBytes`,
  `AppendAllText`, `AppendAllLines`, `Copy`, `Move` and `Delete` (also
  with `System.`) on a
  proof file are refused with the proof-file reason, as
  SECURITY-HARDEN-AC02's write words are; for `Copy` and `Move` only the
  second argument (the target) counts, so
  `[IO.File]::Copy('specs/features/x/state.json','backup.json')` is allowed
  and `[IO.File]::Copy('a.json','specs/features/x/state.json')` is refused;
  `[IO.File]::ReadAllText` is allowed

### GUARD-SHELL-AC04: Pull request approvals through raw HTTP are refused

- **Given** the guard
- **When** the words of a program that sends a request (any program other
  than `grep`, `rg`, `echo`, `printf`, a heredoc text reader of
  E2E-FIXES-AC01, and `git commit` or `git tag` messages) hold a pull
  request review path
  (`pulls/<n>/reviews` or `pulls/<n>/reviews/<id>/events`) together with
  the event `APPROVE` (as `"event":"APPROVE"`, `event=APPROVE` or
  `-f event=APPROVE`, any quote style), or a GraphQL
  `addPullRequestReview` or `submitPullRequestReview` call with `APPROVE`
- **Then** the guard refuses it as APPROVE-PR-AC06 refuses `gh pr review
  --approve`, for `curl`, `wget`, `http`, `gh api` and any other program
- **And** a review with `COMMENT` or `REQUEST_CHANGES`, a `GET` of the
  reviews, `git commit -m "pulls/1/reviews event=APPROVE"` and
  `grep -r event=APPROVE tests/` stay allowed
- **And** a command over `MAX_COMMAND` (64,000) characters, and a part of a
  command the guard cannot split into words, is refused when its raw text
  holds such a review path with the event `APPROVE`, or such a GraphQL
  call with the event `APPROVE` (`event: APPROVE`), whatever the program: the exemptions above do not apply there
- **And** a body read from a file (`-d @review.json`) is not read, and the
  docs say so

### GUARD-SHELL-AC05: The owner's words end at a marker pasted text cannot hold

- **Given** `plugin/skills/approve/SKILL.md` and `plugin/skills/waive/SKILL.md`
- **When** the owner's words go into the heredoc
- **Then** the heredoc's end word is `SPECONE_OWNER_WORDS_END_` followed
  by 32 lowercase hex characters, picked at random once by the build and
  fixed in both skill files
- **And** a test checks the end word appears exactly twice in each skill
  (start and end), has that form, and differs from the old fixed word
- **And** a test feeds the owner command words that hold a line
  `SPECONE_OWNER_WORDS_END` and checks the CLI gets that line as words
  and no other command runs

### GUARD-SHELL-AC06: A `\|` in a search pattern is not a path

- **Given** the guard on macOS or Linux
- **When** a `grep`, `egrep`, `rg`, `sed` or `awk` command has a quoted
  pattern with `\|` (such as `grep "secrets\|is_protected" src/a.py`)
- **Then** the guard does not read the backslash as a Windows path
  separator in that pattern, so the call is allowed
- **And** `grep "x" secrets\.env` and `cat .\secrets\db.txt` stay refused
  with the secret-file reason
- **And** on any OS, in the word check of a Bash or PowerShell call, a
  word matched only by the `*.env` pattern (SECRET-MASK-AC03) is not a
  secret file when the word, or its part after `=`, has as its last
  space-separated part a code name (Glossary) in exactly that letter case,
  and no file of that name exists from the call's working folder:
  `git grep -n process.env`, `git log --grep=process.env`,
  `echo 'uses process.env' >> NOTES.md` and
  `npx vitest run -t 'reads import.meta.env'` are allowed; `cat prod.env`,
  `cat PROCESS.ENV`, and `cat process.env` when a file `process.env`
  exists stay refused with the secret-file reason; the exemption does not
  apply when the command changes folder (as SECURITY-HARDEN's folder rule
  reads `cd`, `pushd` and `Set-Location`), so `cd sub && cat process.env`
  stays refused

### GUARD-SHELL-AC07: The docs list what is read and what is not

- **Given** `docs/security.md` "What the hook does not stop" and
  `docs/cli-json.md`
- **When** a person reads them
- **Then** they say shell `-c` strings, `eval` with literal words, text
  piped into a shell, PowerShell string code, .NET file writes and raw
  HTTP approvals are refused
- **And** they name what is still not caught: `eval` of a variable, a
  script file, `python -c` and other interpreters, `tmux` or `screen`
  command strings, PowerShell `-EncodedCommand`, an HTTP body read from
  a file, `printf` formats, and other shells (`fish`, `tcsh`)

## Constraints and non-goals

- Amends these approved ACs and constraints, each by an `Amended by
  GUARD-SHELL` History line written by the build, with no AC text change
  (D0034):
  - GUARD-GAPS constraint "Text inside one quoted word is not read as a
    command: `sh -c 'specone state set A done --force'` and `echo "specone
    state set A done --force"` are let through": the `sh -c` case is now
    refused (AC01); the `echo` case stays allowed. The `sh -c` entry moves
    from `QUOTED_ALLOWED` in `plugin/cli/tests/test_guard_gaps.py` to a
    refused list; the GUARD-GAPS Spec review line "`sh -c` stays best
    effort" no longer holds.
  - HUMAN-ONLY constraint "a command that hides the CLI (a script that
    calls it, a renamed copy, `eval`) is not caught", already narrowed by
    GUARD-GAPS to `eval` of a variable or built text: `eval` of literal
    words is now caught (AC02).
  - APPROVE-PR-AC06: "When it runs `gh pr review` with `--approve` (or
    `-a`), or `gh api` with a request ..." now covers any program (AC04).
  - SECURITY-HARDEN-AC02: the PowerShell write words ("`Set-Content`, ...
    `del`, `rm`") now also include the .NET file methods (AC03).
  - OWNER-COMMANDS-AC02: "`$ARGUMENTS` inside a heredoc quoted with the
    fixed end word `SPECONE_OWNER_WORDS_END`" now uses AC05's end word.
- The guard stays best effort on command text (HUMAN-ONLY); the pull
  request diff of the proof files is the control.
- AC05's marker is public in the skill file. It stops an accidental or
  copied match, not an owner who types it on purpose. Before the build,
  re-read the Claude Code skills docs; if they offer a way to pass
  `$ARGUMENTS` outside shell text, the build raises it as a proposal.
- A heredoc body given to a text reader keeps E2E-FIXES-AC01's limits; this
  spec does not widen them.
- AC01 to AC04 keep the guard one bounded pass: a test feeds a
  64,000-character command of nested `bash -c` strings and `+`-joined
  PowerShell pieces, and the guard decides it in under 1 second.
- Not in scope: `eval` of a variable, script files, `python -c`, `node -e`
  and other interpreters, `tmux` or `screen` command strings, PowerShell
  `-EncodedCommand`, an HTTP body read from a file, `printf` formats, and
  shells other than the five named (such as `fish`, `tcsh`, `busybox sh`);
  AC07 lists them.
- Tests that assert the old end word (`test_owner_commands_skills.py`,
  `test_waiver_human.py`, `test_flow_trim.py`) change with AC05.
- No new dependency.

## Glossary

- **Known shell:** a command word whose last path part is `sh`, `bash`,
  `zsh`, `dash` or `ksh`.
- **Literal text:** text written in the command itself, with no variable,
  command substitution or file read.
- **Command line:** the text from the last unquoted line break before a
  heredoc's `<<` up to it, with backslash line breaks joined.
- **Code name:** a name for environment variables in program code, not a
  file: `process.env`, `import.meta.env`, `Deno.env` or `Bun.env`.

## Open questions

## Spec review

- 2026-12-27: Findings applied: AC04 limited to programs that send a request (commit messages and grep allowed); AC03 counts only the `Copy`/`Move` target; a 1-second bound for the 64,000-character test; AC01 deeper-than-MAX_NESTING rule and `--login`/`-o`/`--` flag forms; `printf` formats named as not caught; AC05 marker fixed once; AC06 result named; a Not in scope line. Owner accepted 2026-12-27 that a script printing such a command inside `bash -c` is refused. Minor left: Glossary terms.
- 2026-12-27 (amend): 5 findings applied: a shell whose first operand holds `$` or a backtick reads stdin (`bash $EMPTY`, ``bash `true` ``), also for pipes; a piped `{ bash; }` counts; the F21 rule is strict on the whole command line (`echo x | bash; cat <<B` refused) and Requirements match the ACs; Command line defined; AC04 names the `event` key; AC01 names the existing over-size `specone` refusal.
- 2026-12-28 (amend, AC06 code names): 5 findings applied: where the code name sits in a word (last space-separated part, also after `=`); a folder change keeps the refusal; any OS and both Bash and PowerShell calls, since they share the word check; exact letter case, `.NAME` dropped (a `process.env.X` word never matches `*.env`); Code name in the Glossary and the Requirement points to AC06.

## History

- 2026-12-27: Created, from the v0.34 security audit (AT-02, AT-08, AT-09,
  AT-12, SC-12); owner choice "address all valid issues in v0.34".
- 2026-12-27: Independent re-verification said the grep-pattern false refusal (SC-12) did not reproduce; a direct test of the v0.34 guard refused it (grep pattern and heredoc forms), so AC06 stays.
- 2026-12-27: Review (security): AC03's .NET writes also cover `[IO.File]::AppendAllLines`, the same kind of write as `AppendAllText`. AC01: past 32 inner command strings in one call the guard refuses the call as too complex instead of reading on, and past `MAX_NESTING` it reads `specone` after quote removal (`$'...'` included). AC text unchanged.
- 2026-12-27: GUARD-SHELL-AC01, GUARD-SHELL-AC02, GUARD-SHELL-AC03, GUARD-SHELL-AC04 amended: Owner answer 2026-12-27: name the fail-closed rules spec sync found (over MAX_COMMAND or an unsplittable part, a raw HTTP approval is refused whatever the program; an unsplittable heredoc segment counts as fed to a shell) and fix F21: a shell that reads stdin anywhere on a heredoc's command line (inside $(...), a { ...; } group, a subshell, or with a $ or backtick first operand) gets the heredoc checked. Also names MAX_INNER, quote removal, AppendAllLines and the stdin and pipe rules.
- 2026-12-28: GUARD-SHELL-AC06 amended: Owner decision 2026-12-28: GUARD-SHELL carries the fix for a false refusal since SECRET-MASK added `*.env`: in the Bash word check, a word matched only by `*.env` is not a secret file when it is the code name process.env, import.meta.env, Deno.env or Bun.env (optionally .NAME) and no file of that name exists from the working folder; real `.env`/`x.env` files stay refused.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-guard-shell.md.
- 2026-12-28: Amended by MINOR-CLEANUP: GUARD-SHELL-AC06: the code-name exemption also does not apply when a file named by the whole word or its part after `=` exists (review F33); GUARD-SHELL-AC01: a shell word right after any option word that follows a wrapper is read as a shell, also after the wrapped program's words (review F43). Both fail closed and are already in the code (MINOR-CLEANUP-AC01). AC text unchanged.
- 2026-12-28: Amended by GUARD-GAPS-THREE: GUARD-SHELL-AC06: a code name followed by exactly one `\.` (such as `grep -rn 'process.env\.' src`) is exempt under the same conditions; real files, other letter cases, folder changes and `[secrets] files` entries stay refused. AC text unchanged.
- 2026-12-28: Amended by GUARD-GAPS-THREE: GUARD-SHELL-AC04: a body that curl or wget reads from a readable file inside the project of at most 1 MB (`-d @review.json`, `--post-file`) is now read and checked as a body in the command; a body from standard input, a file outside the project, over 1 MB or unreadable stays unread (fail open); a curl or wget call that names a body file or `@-` with a review path is also refused when the call's whole raw text holds the approving event, as `gh api` already is. AC text unchanged.
- 2026-12-29: Amended by GUARD-PROSE-AC01/AC02/AC03/AC04: GUARD-SHELL-AC06: its conditions for a code name no longer matter for a word that GUARD-PROSE reads as text; they hold for every other word. AC text unchanged.
- 2026-12-29: Amended by SECRETS-HARDEN-TWO: GUARD-SHELL-AC06: the code name is compared in its Windows form (SECRETS-HARDEN-TWO-AC04), so a sentence that ends in one (`git commit -m "docs: use process.env."`) stays allowed; a file of either form keeps the refusal. AC text unchanged.
- 2026-12-29: Constraints: "in under 1 second" is now tested as growth, not as a fixed time: `plugin/cli/tests/speed.py` compares a command with one 4 times as long, because a fixed limit measured the CI machine. The guard also refuses a run of folder changes past `MAX_FOLDER_STEPS` as too complex (security audit SEC-07). Constraints and AC text unchanged.
