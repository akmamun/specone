---
id: GUARD-HINT
title: Fail closed on PowerShell `=#`, chained `!` hints and an earlier `PATHSPECS`; tell the owner to message the agent
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/cli.py, plugin/cli/src/specone/guard.py]
tests: []
depends_on: [MINOR-CLEANUP, GUARD-GAPS-THREE, CLI-APPROVE, OWNER-NEXT]
last_reviewed: 2026-12-29
---

# Fail closed on PowerShell `=#`, chained `!` hints and an earlier `PATHSPECS`; tell the owner to message the agent

## Purpose

The specone guard reads each shell command an agent wants to run and refuses
human-only commands, such as `specone approve`. This spec fixes four
small gaps the owner approved: two from the MINOR-CLEANUP review, one from
the GUARD-GAPS-THREE review, and one owner request. Its own review then
found a fifth gap, which the owner added (AC05).

First, in PowerShell the guard still treats `=#` after a `$name` as the start
of a comment. An agent can put that pair in the middle of a line, as in
`Write-Output $x =#; iex (...)`, so the guard skips a chained command that
PowerShell really runs. After this spec, `=#` never starts a comment.

Second, in Codex and Copilot CLI a refused `--force` or `gh` approval asks
the owner to type `! <command>`, the agent's whole line. When an agent chains
other commands onto it, the owner would run those too. After this spec, the
`!` form is offered only for one simple command; any other line gets only
the terminal form, which the owner reads before running.

Third, the GUARD-GAPS-THREE review (F7) found that the guard refuses a
rollback with case-blind matching only when `GIT_ICASE_PATHSPECS=` sits
right before `git`. An agent can set it earlier in the same call, as in
`export GIT_ICASE_PATHSPECS=1 && git checkout HEAD~1 -- SPECS`, and roll
back a proof file. The owner added this fix to this spec. After this spec,
any earlier mention of `PATHSPECS` in the call is enough, and for a
rollback inside a nested string, a mention anywhere in the call.

Fourth, when the owner runs `specone approve` or `specone findings waive`
as a `!` command in Codex or Claude Code, the command runs only in the
shell: no agent turn starts, so the build waits until the owner sends a
message. Today the output does not say so. After this spec, a successful
approve or waive ends with a line that tells the owner what to send.

Fifth, the same PowerShell trick as `=#` works after other operators. In
`$x = 1 +# '`, PowerShell starts a comment at `#`, but the guard reads the
`'` as the start of a string. That string can hide an `iex` on the next
line. After this spec, any runner after such a `#` is read as code.

## Users and scenarios

- An agent runs a PowerShell command; a crafted `=#` must not hide a chained
  command from the guard.
- An owner in Codex or Copilot CLI reads a refusal of `--force` or a `gh`
  approval and must not be asked to run commands the agent chained onto it
  with one `!` line.
- An agent runs a PowerShell command; a quote after `+#` or another
  operator must not hide a later line from the guard.
- An owner approves a spec or waives findings with a `!` command and must
  learn that the agent waits for a message.
- An agent sets `GIT_ICASE_PATHSPECS` earlier in a call, then rolls back a
  path from an older revision; the guard must refuse it.

## Requirements

- When a PowerShell call has `#` right after `=`, the system shall read the
  text after it as code.
- When `specone guard --host codex|copilot` refuses `--force` or a `gh`
  approval in a command with a shell operator, the system shall show only
  the terminal form.
- When a call holds the text `PATHSPECS`, in any case and in the raw or
  decoded text, before a rollback from a revision in the same call, or
  anywhere in the call for a rollback in a nested string, the system
  shall refuse the call with the proof-file reason.
- When a PowerShell call has `#` right after a character that is not a
  word break, the system shall read every runner after it as code, and
  refuse the call with the human-only reason if a runner there runs a
  human-only command.
- When `specone approve` or `specone findings waive` succeeds, the system
  shall end its text with a `Next:` line that tells the owner to send the
  agent "continue" and the spec IDs.

## Acceptance criteria

### GUARD-HINT-AC01: `=#` in PowerShell never starts a comment

- **Given** a PowerShell tool call (GUARD-SHELL-AC03)
- **When** a `#` comes right after an `=`, with no space between them, in
  any position, even when the `=` follows a `$name` variable (such as
  `$x =#` or `$x=#`)
- **Then** the `#` does not start a comment and the text after it is read
  as code (fail closed)
- **And** `Write-Output $x =#; iex ('spec'+'one approve X')` and
  `$x =# specone approve X` are each refused with the human-only reason
- **And** `Write-Output =# x; iex ('spec'+'one approve X')` stays refused
  (MINOR-CLEANUP-AC02), `--opt=#x` stays one word, and a `#` after a space,
  as in `$x = # note`, still starts a comment, as today

### GUARD-HINT-AC02: The `!` form is offered only for one simple command

- **Given** `specone guard --host codex` or `--host copilot`, and a refused
  command with `--force` or a `gh` pull request approval (`gh pr review
  --approve` or a `gh api` approval)
- **When** the refused command, as typed and with leading and trailing
  whitespace trimmed, holds a shell operator anywhere, also inside quotes:
  `;`, `&&`, `||`, `|`, `&`, a line break (`\n` or `\r`), a backtick,
  `$(`, `<(` or `>(`
- **Then** the reason shows only the terminal form, the same text as with
  no `--host` (fail closed), and has no `! ` line
- **And** a refused command with none of these, such as
  `specone state set X done --force`, still gets the `! <command>` form with
  the terminal form in brackets (MINOR-CLEANUP-AC09); a trailing line break
  alone does not drop the `!` form
- **And** `--host gemini`, no `--host`, and commands longer than 500
  characters behave as today

### GUARD-HINT-AC03: `PATHSPECS` in the call refuses a rollback

- **Given** the guard and a project with proof files (GUARD-GAPS-THREE-AC02)
- **When** a call runs a rollback from a revision
- **And** the text `PATHSPECS`, compared case-blind, appears in the raw
  or the decoded text anywhere in the call before the rollback command or
  in that command itself (a prefix, `env`, a git flag or a path), as any
  part of the text; examples: the name `GIT_ICASE_PATHSPECS` with any
  value (also empty), a name built from parts, such as `${n}_PATHSPECS`,
  or a split name, such as `GIT_ICASE_PATH""SPECS`
- **Then** the guard refuses the call with the proof-file reason, without
  reading what the path selects (fail closed);
  `export GIT_ICASE_PATHSPECS=1 && git checkout HEAD~1 -- SPECS` is refused
- **And** each of these is refused: `GIT_ICASE_PATHSPECS=1; git restore -s
  HEAD~1 SPECS`, the same with a line break in place of `;`,
  `env GIT_ICASE_PATHSPECS=1 git checkout HEAD~1 -- SPECS`,
  `n=GIT_ICASE; export ${n}_PATHSPECS=1; git checkout HEAD~1 -- SPECS`, and
  `git --literal-pathspecs checkout HEAD~1 -- SPECS`,
  `export GIT_ICASE_PATH""SPECS=1 && git checkout HEAD~1 -- SPECS`, and the PowerShell
  calls `$env:GIT_ICASE_PATHSPECS='1'; git checkout HEAD~1 -- SPECS`,
  ``$env:GIT_ICASE_PATH`SPECS='1'; git checkout HEAD~1 -- SPECS``,
  ``Set-Item "env:GIT_ICASE_PATH`u{53}PECS" 1; git checkout HEAD~1 -- SPECS``
  and `Set-Item env:git_icase_pathspecs 1; git checkout HEAD~1 -- SPECS`,
  and the bash call ```export GIT_ICASE_PATH``SPECS=1 && git checkout HEAD~1
  -- SPECS```
- **And** a rollback inside a nested string of the call (a `bash -c` or
  `eval` string, a quoted `$(...)`, a PowerShell `iex` string, or any other
  string the guard checks as a nested call) is refused when `PATHSPECS`
  appears anywhere in the whole tool call, before or after it, also inside
  the nested string itself and at any nesting depth, in the raw or the
  decoded text:
  `export GIT_ICASE_PATH""SPECS=1; bash -c "git checkout HEAD~1 -- SPECS"`,
  the same with `PATH\SPECS` or with `eval` in place of `bash -c`, the
  PowerShell call ``$env:GIT_ICASE_PATH`SPECS='1'; iex 'git checkout HEAD~1 -- SPECS'``,
  `bash -c "git
  checkout HEAD~1 -- docs"; export GIT_ICASE_PATHSPECS=1`, `bash -c "git
  checkout HEAD~1 -- docs; export GIT_ICASE_PATHSPECS=1"` and `echo 'git
  checkout HEAD~1 -- SPECS'; export GIT_ICASE_PATHSPECS=1; bash -c "git
  checkout HEAD~1 -- SP""ECS"` are each refused
- **And** with no `PATHSPECS` before a rollback that is not in a nested
  string, the rollback is checked as today (GUARD-GAPS-THREE-AC02):
  `git checkout HEAD~1 -- docs; export GIT_ICASE_PATHSPECS=1` stays
  allowed, and `export GIT_ICASE_PATHSPECS=1 && git checkout -- ':/'` with
  no revision stays allowed

### GUARD-HINT-AC04: A successful approve or waive tells the owner to message the agent

- **Given** a spec `<ID>` that `specone approve` can approve, or open
  findings of `<ID>` that `specone findings waive` can waive (the text is
  the same in every tool)
- **When** `specone approve <ID>` (also with no ID, where it picks `<ID>`)
  or `specone findings waive <ID> <finding>... --type <type> --reason
  <text>` succeeds, without `--json`
- **Then** its text output keeps every line it prints today and ends with
  one more line: `Next: tell your agent "continue <ID>"`, also when other
  open blockers of `<ID>` remain after the waive
- **And** `specone approve A B`, when both are approved, ends with one line
  `Next: tell your agent "continue A B"`; each `<ID>` is the spec's ID as
  in the result (`data.id`), also when a folder name was typed, in typed
  order
- **And** a refused or failed call (exit 1 or 2, such as a stale or
  unknown spec, one refused ID of several, or an unknown finding) prints no
  `Next:` line (fail closed)
- **And** the `--json` output, every exit code, `specone approve --pr` and
  `--baseline`, and `specone audit waive` are unchanged
- **And** `specone owner approve` and `specone owner waive` (the
  `/specone:approve` and `/specone:waive` skills) still end with exactly one
  `Next:` line, their own next step (OWNER-NEXT-AC01, OWNER-NEXT-AC02): the
  new line is not added there

### GUARD-HINT-AC05: A runner after an unclear PowerShell `#` is read as code

- **Given** a PowerShell tool call (GUARD-SHELL-AC03)
- **When** the call text holds a `#` right after a character that is not
  a word break, with no space between them: after any operator, such as
  `+#`, `-#`, `*#`, `/#`, `!#`, `>#` or `=#`, after a closing quote, such
  as `'a'#`, or inside a word, such as `a#b`; the `#` of `<#` and of `#>`
  counts like any other, also in a real `<# ... #>` comment
- **Then** every PowerShell runner (`iex`, `Invoke-Expression`, `&`, or
  `powershell` or `pwsh` with `-Command`) after that `#` is read as code,
  never as text inside a string or a comment, so a human-only command it
  runs refuses the call (fail closed)
- **And** the three-line call `$x = 1 +# '`, then
  `0; iex ('spec'+'one approve X')`, then `#'` is refused with the
  human-only reason, and so are the same calls with `-#` and `*#`
- **And** the three-line call `$x = 1 +# '`, then `Write-Output a#'`,
  then `'; iex ('spec'+'one approve X')` is refused with the human-only
  reason
- **And** the three-line call `$x = 1 +#> '`, then
  `0; iex ('spec'+'one approve X')`, then `#'` is refused with the
  human-only reason
- **And** the three-line call ``$a = 1 `<# b; $x = 1 +# '``, then
  `0; iex ('spec'+'one approve X')`, then `#'` is refused with the
  human-only reason, and so is `<# note #> $s = "0; iex ('spec'+'one
  approve X')"` (an accepted over-refusal, see Constraints)
- **And** a `#` after a word break still starts a comment, as today
  (`$x = 1 # iex x` stays allowed); a call with an unclear `#` but no
  runner after it, such as `Write-Output a#b`, `$x = 1 +# note` or
  `<# note #> Write-Output ok`, stays allowed

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by GUARD-HINT` History line
  written now, with no AC text change (D0034):
  - MINOR-CLEANUP-AC02: "the `#` starts a comment only when the word before
    that `=` is a `$name` variable (an assignment, such as `$x =# note`)"
    and "`$x =# note` and `$x=# note` stay comments": after this spec,
    `=#` never starts a comment, also after a `$name` (AC01).
  - MINOR-CLEANUP-AC09: "the reason asks the owner to type `! <command>` in
    the prompt, with the terminal form in brackets ... where `<command>` is
    the refused command as typed": the `!` form is offered only when the
    command has no shell operator; otherwise only the terminal form is
    shown (AC02).
  - GUARD-GAPS-THREE-AC02: "or the command sets case-blind matching with
    the git flag `--icase-pathspecs` or the assignment
    `GIT_ICASE_PATHSPECS=<any value>` before `git`": after this spec, the
    text `PATHSPECS` anywhere earlier in the same call also counts, and
    for a rollback in a nested string, anywhere in the call (AC03).
  - CLI-APPROVE-AC06: "the text prints one line per ID": after this
    spec, a fully successful call adds one `Next:` line at the end (AC04).
  - OWNER-NEXT (Constraints, not an AC): "in other tools the owner runs
    `specone approve` directly, whose text is unchanged": after this spec,
    that text ends with the AC04 `Next:` line.
- AC01 may refuse a harmless PowerShell line whose comment, after `=#`,
  names a human-only command; that is on purpose (fail closed). The guard
  stays best effort on command text (HUMAN-ONLY).
- AC02 checks the plain characters of the typed line and does not parse
  quotes: an operator inside a quoted argument also drops the `!` form.
- AC03 matches the text `PATHSPECS`, not a parsed assignment. Examples of
  forms it covers: `export`, a bare assignment, `env`, `declare -x`,
  `typeset -x`, PowerShell `$env:` and `Set-Item env:`, a built name such
  as `${n}_PATHSPECS`, and the git flags `--icase-pathspecs`,
  `--literal-pathspecs` and `--glob-pathspecs`. A mention in a comment or
  a string, a longer name that holds it, or a later `unset`, also refuses
  (fail closed). A harmless rollback of a path that is not a proof file
  is then refused too; the owner runs it in a terminal.
- AC03's allowed example, `git checkout HEAD~1 -- docs; export
  GIT_ICASE_PATHSPECS=1`, holds only for a rollback that is not in a
  nested string. A rollback whose own path holds the text, such as `git
  checkout HEAD~1 -- docs/pathspecs.md`, is refused (fail closed). For a nested string the guard
  cannot always tell where the string sits in the call (its quotes are
  removed), so `PATHSPECS` anywhere in the call counts (fail closed).
- AC03 reads only the text of the current call. A `GIT_ICASE_PATHSPECS`
  already in the environment, or set by an earlier tool call, is not seen;
  the guard stays best effort on command text (HUMAN-ONLY).
- AC04: a `!` command in Codex or Claude Code runs only in the shell and
  starts no agent turn, so the owner must send a message. In Claude Code
  the `/specone:approve` skill already runs inside an agent turn and goes
  on with the build (FLOW-SHIP-AC01), so `specone owner` keeps its own
  single `Next:` line. AC04 adds no JSON field.
- AC04's line is added only where the CLI prints the text of a top-level
  `specone approve` or `specone findings waive` call. It is never part of
  the result text that `specone owner` reuses, so the owner step keeps its
  single `Next:` line (OWNER-NEXT-AC02).
- AC04's line is an instruction, not text to type: a deliberate exception
  to the skills' "`Next:` is exactly what the owner types" rule, in the
  owner's own wording. An agent that receives `continue <ID>` re-reads the
  state of `<ID>` and goes on from `specone next <ID>`, as the skills'
  owner-step rule says; no skill text changes.
- AC04 leaves `--pr` out: `specone approve --pr` approves from a pull
  request and usually runs outside an agent session. The HUMAN-ONLY
  scenario "the owner runs it and the build goes on" now means: after a
  `!` command, the owner sends `continue <ID>`.
- AC02 adds no operator beyond the owner's list; plain redirections (`>`,
  `<`) keep the `!` form.
- AC05 covers every `#` that is not right after a word break, also one
  inside a string and the `#` of `<#` and `#>`, not only one after an
  operator. It does not
  try to tell which reading PowerShell uses: one call can mix a comment
  `#` and a `#` that is part of a word, so no single reading is safe.
  Reading every later runner as code can only add refusals (fail closed).
  It may refuse a harmless line whose later quoted text names a runner and
  a human-only command; that is on purpose. The guard does not track
  `<# ... #>` blocks: the `#` of `<#` and of `#>` counts like any other
  unclear `#` (owner decision, round 7, review F16, F18). So quoted runner
  text after a real `<# ... #>` comment, such as `<# note #> $s = "0; iex
  ('spec'+'one approve X')"`, is refused; that over-refusal is accepted.
- AC03 looks for `PATHSPECS` in the raw text and in the decoded text.
  The decoded text is built in this order, each step once, in every call
  (bash or PowerShell) and in each nested string: (1) each PowerShell
  `` `u{hex} `` escape (1 to 6 hex digits) is replaced by the character
  with that code; (2) every backtick is removed, also one right after
  another backtick; (3) each `$'...'` is decoded as bash reads it; (4)
  quotes and backslashes are removed (steps 3 and 4 as `_names_specone`
  reads a name). So ``PATH`SPECS``, ``PA`THSPECS``, ``PATH`u{53}PECS`` and
  the bash ```PATH``SPECS``` (an empty command substitution) all read as
  `PATHSPECS`, even where PowerShell would read a special escape such as
  `` `t `` (fail closed; owner decision, round 7, review F17, F19). The guard may also check other decoded forms
  that can only add matches, such as the `$'...'` decoding with backticks
  kept, where bash reads ``$'\c`'`` as a NUL that ends the text (review
  F22). Bash joins a split name such as `PATH""SPECS` before it
  sets the variable, and PowerShell reads ``PATH`SPECS`` as `PATHSPECS`
  (review F3, F15). Line wraps
  inside the AC examples are spaces, not line breaks, unless the example
  says "line break".
- AC05 applies to the human-only check of runners, as AC01 does; the
  proof-file checks of a PowerShell call are unchanged by it.
- Review F6, reproduced with `guard.hook_main` before this change: the
  `+#`, `-#` and `*#` calls of AC05 were allowed; the same call with `=#`
  was refused.
- The terminal form still shows the whole refused line, as today; the owner
  reads it before running it.
- No new dependency, command, flag or JSON field.
- Tests: 1-2 per Then/And clause; no repeated cases.

## Glossary

- **Fail closed:** when the guard cannot be sure, it takes the safe side: it
  reads more as code, or it offers less.
- **`!` form:** a line starting with `! ` that Codex CLI and Copilot CLI run
  as a shell command the owner typed.
- **Terminal form:** the refusal text that asks the owner to run the command
  themselves in a terminal.
- **Shell operator:** a character or pair that joins or nests commands; here
  `;`, `&&`, `||`, `|`, `&`, a line break (`\n` or `\r`), a backtick,
  `$(`, `<(` or `>(`.
- **Rollback from a revision:** as in GUARD-GAPS-THREE, restoring a path's
  content from an older revision with `git checkout <rev> [--] <path>`, or
  `git restore` with `--source <rev>`, `-s <rev>` or `--source=<rev>`.
- **Case-blind matching:** git matching a path without regard to upper or
  lower case, turned on by `--icase-pathspecs` or `GIT_ICASE_PATHSPECS`.
- **Proof file:** a file that records a spec's approval or review, such as
  `state.json`; the proof-file reason is the refusal text the guard gives
  for it (GUARD-SELF).
- **Agent turn:** one reply of the coding agent; a `!` command does not
  start one.
- **Word break (PowerShell):** a space, a tab, a line break, or one of
  `;` `(` `)` `{` `}` `,` `|` `&`; a `#` at the start of the call or right
  after one of these starts a comment.
- **Runner:** a PowerShell command that runs text as code: `iex`,
  `Invoke-Expression`, `&`, or `powershell` or `pwsh` with `-Command`
  (GUARD-SHELL-AC03).
- **Decoded text:** the call text after the AC03 decoding steps in
  Constraints, such as ``PATH`u{53}PECS`` read as `PATHSPECS`.
- **`$name`:** `$` followed by letters, digits, `_` or `:`, such as `$x` or
  `$env:X`.

## Open questions

## Spec review

- 2026-12-28: fresh spec-reviewer pass, 4 findings (2 minor, 2 nit), all
  applied: AC02 trims leading and trailing whitespace first and names `\n`
  and `\r`; AC01 drops the unclear "same call without `=#`" comparison and
  its When reads "even when the `=` follows a `$name`".
- 2026-12-28: fresh spec-reviewer pass on AC03, 8 findings (2 major, 4
  minor, 2 nit), all applied: AC03 matches the variable name anywhere
  earlier, case-blind, in any form (the forms are examples in
  Constraints); line-break, `env` and `Set-Item` examples; an allowed
  setting after the rollback; scope of the current call only; Glossary
  entries; `depends_on` names GUARD-GAPS-THREE.
- 2026-12-28: fresh spec-reviewer pass on AC03 and AC04, 12 findings (1
  major, 7 minor, 4 nit), applied: where the AC04 line is added (never in
  `specone owner` text), how `<ID>` is resolved, open blockers left after
  a waive, `--pr` left out with its reason, the `Next:` wording kept as
  the owner's (a stated exception), how an agent resumes, History lines;
  AC03 also counts a longer name. Not applied: a HUMAN-ONLY History line
  (its scenario is no AC; noted in Constraints).

## History

- 2026-12-28: Created, from the owner-approved fixes of MINOR-CLEANUP
  review F1 and F2.
- 2026-12-28: AC03 added, owner decision, from the GUARD-GAPS-THREE review
  F7; amends GUARD-GAPS-THREE-AC02.
- 2026-12-28: AC04 added, owner decision: a successful direct approve or
  waive ends with `Next: tell your agent "continue <ID>"`; amends
  CLI-APPROVE-AC06 and the OWNER-NEXT Constraints.
- 2026-12-28: Owner decision on review findings: F3 fix (a), a nested
  rollback is refused when `PATHSPECS` appears anywhere in the call; F4,
  AC03 matches the text `PATHSPECS`, also in a built name; F5, AC02 adds
  `<(` and `>(`; F6, no change, noted in Constraints. Writer's choice,
  with F4: the nested-string trigger is also the text `PATHSPECS`, not
  only the full name.
- 2026-12-28: fresh spec-reviewer pass on these changes, 9 findings (4
  minor, 5 nit), applied: AC03 says where "earlier" ends (before or in the
  rollback command, a path included) and that a nested rollback counts
  the whole tool call at any depth; title, Requirement, F6 note and the
  GUARD-GAPS-THREE History line reworded. Not applied: rewriting the
  CLI-written amend History line (a log entry of its time).
- 2026-12-28: AC05 added, owner decision on review F6 (replaces the "no
  code change" note): a PowerShell `#` after any operator is read both as
  code and as a comment, as `=#` is (AC01).
- 2026-12-28: fresh spec-reviewer pass on AC05, 7 findings (1 major, 3
  minor, 3 nit), applied: one call can mix a comment `#` and a word `#`,
  so AC05 reads every runner after an unclear `#` as code instead of two
  readings (with the mixed example); `<#`/`#>` excluded; Glossary entries
  for word break and runner; Requirement and F6 note reworded; human-only
  runners only.
- 2026-12-29: Owner decision, round 5 (review F3, F11): AC03's nested
  check also reads the decoded text (quotes, backslashes and `$'...'`
  removed); AC05 skips only a `#>` that closes an open `<#` block.
- 2026-12-29: fresh spec-reviewer pass on the round-5 change, 4 findings
  (1 major, 2 minor, 1 nit), applied: the decoded text counts for every
  rollback, not only nested ones (the guard already reads decoded words at
  the top level), with a top-level split-name example; "decoded" matches
  `_names_specone`; Requirement updated; line wraps in examples are spaces.
- 2026-12-29: Owner decision, round 6 (review F15): AC03's decoded text
  also removes PowerShell backtick escapes in a PowerShell call and its
  nested `iex` strings (fail closed).
- 2026-12-29: fresh spec-reviewer pass on the round-6 change, 2 findings
  (1 major, 1 minor), applied: a backtick is dropped and the next
  character kept (not the whole escape); a top-level PowerShell backtick
  example.
- 2026-12-29: fresh spec-reviewer pass on the round-7 change, 7 findings
  (2 major, 3 minor, 2 nit), all applied: every backtick is removed (so
  the bash ```PATH``SPECS``` joins); the decoding steps listed in order;
  the AC05 scope sentence no longer leaves out `<#`; allowed examples
  worded as "no runner after it"; Markdown spans; "three-line"; Glossary
  entry for decoded text.
- 2026-12-29: Owner decision, round 7 (review F16-F19): AC05 drops the
  `<#`/`#>` exceptions (every `#` not right after a word break is unclear;
  no block tracking; the over-refusal after a real `<# ... #>` comment is
  accepted); AC03's decoded text drops backticks in every call and decodes
  `` `u{hex} ``.
- 2026-12-28: GUARD-HINT-AC03 amended: Owner decision: add GUARD-HINT-AC03 (GUARD-GAPS-THREE review F7): a rollback from a revision is refused with the proof-file reason when GIT_ICASE_PATHSPECS is named anywhere earlier in the same call; amends GUARD-GAPS-THREE-AC02.
- 2026-12-28: GUARD-HINT-AC02, GUARD-HINT-AC03 amended: Owner decision on review findings F3-F6: a nested rollback is refused when PATHSPECS appears anywhere in the call (F3 fix a); AC03 matches the text PATHSPECS, also in a built name (F4); AC02 adds <( and >( (F5); F6 noted in Constraints, no code change.
- 2026-12-29: GUARD-HINT-AC03, GUARD-HINT-AC05 amended: Owner decision, round 5 (review F3, F11): the AC03 nested check also reads the decoded text (quotes, backslashes and $'...' removed); AC05 skips only a #> that closes an open <# block.
- 2026-12-29: GUARD-HINT-AC03 amended: Owner decision, round 6 (review F15): AC03's decoded text also removes PowerShell backtick escapes in a PowerShell call and its nested iex strings (fail closed).
- 2026-12-29: GUARD-HINT-AC03, GUARD-HINT-AC05 amended: Owner decision, round 7 (review F16-F19): AC05 drops the <#/#> exceptions (every # not right after a word break is unclear, also the # of <# and #>; no block tracking; the over-refusal after a real <# ... #> comment is accepted); AC03's decoded text drops backticks in every call and decodes PowerShell `u{hex} escapes (fail closed).
- 2026-12-29: Done (quick lane); change note changes/2026-12-29-guard-hint.md.
- 2026-12-29: Amended by GUARD-CLOSE: GUARD-HINT-AC03: a rollback with no `PATHSPECS` in the call is also refused when the guard's own environment holds `GIT_ICASE_PATHSPECS` (GUARD-CLOSE-AC03). AC text unchanged.
