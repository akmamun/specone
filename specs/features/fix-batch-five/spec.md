---
id: FIX-BATCH-FIVE
title: Close the v0.30.0 review gaps
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/guard.py, plugin/cli/src/specone/init.py, docs/guide.md, review/ARCHITECTURE.md, plugin/skills/spec/SKILL.md, plugin/skills/review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md]
test: make -C ../.. test
tests: [plugin/cli/tests/test_fix_batch_five.py]
depends_on: [FIX-BATCH-FOUR, HUMAN-ONLY, GUARD-GAPS, SECRET-GUARD]
last_reviewed: 2026-12-21
---

# Close the v0.30.0 review gaps

## Purpose

The v0.30.0 reviews left a few small gaps open. The PreToolUse guard misses
bash forms that turn into `--force` or a human-only command word: brace
lists and escapes inside `$'...'`. It also does not see the Windows launcher
names, such as `specone.cmd` and `specone.exe`. Last, the `[models]` comment
and the guide do not say that the spec review uses `light`, the review
Action's ARCHITECTURE.md is out of date, and two skill sentences read
wrongly. This spec closes these gaps before the v0.30.0 release (owner,
2026-12-21).

## Users and scenarios

- An agent writes `specone state set A done {--force,}` or
  `specone state set A done $'\x2d\x2dforce'`: the guard refuses it, as it
  refuses the plain `--force`.
- On Windows in Git Bash, an agent runs `.specone/bin/specone.cmd approve A`
  or `specone.exe approve A`: the guard refuses it.
- A developer reads the `[models]` comment or the guide and learns that the
  spec review also uses `light`.
- A maintainer reads `review/ARCHITECTURE.md` and finds the v0.30.0 retry,
  stop and store behavior.

## Requirements

- When a word holds a brace list (comma items or a sequence), the guard
  shall read every word bash would make of it.
- When a word holds `$'...'` parts, the guard shall read their backslash
  escapes as bash does.
- When a word's last path part, compared without case, is `specone` or
  `specone` plus `.cmd`, `.exe`, `.bat` or `.py`, the guard shall treat it as
  the specone CLI.
- When `specone init` writes the `[models]` comment, it shall say that
  `light` is used by the spec review and the knowledge step.

## Acceptance criteria

### FIX-BATCH-FIVE-AC01: Brace lists and ANSI-C escapes are read as bash does

- **Given** the PreToolUse guard's human-only and `--force` checks
- **When** a Bash command has a word with a brace list (comma items
  `{a,b}`, or a sequence `{x..y}` of single letters or integers, with an
  optional `..step`; nested lists included), or a word with one or more
  `$'...'` parts anywhere in it, with `\xHH`, `\NNN` (octal), `\uHHHH`,
  `\UHHHHHHHH` or one-letter escapes
- **Then** each such word is read as the words bash makes of it, so these
  are refused with the same reason as the plain form:
  `specone state set A done {--force,}`,
  `specone state set A done --forc{e..e}`, `specone {a..a}pprove A`,
  `specone {approve,x} A`,
  `eval specone state set A done $'\x2d\x2dforce'`,
  `specone state set A done $'\055\055force'`,
  `specone state set A done -$'-force'`,
  `specone state set A done --forc$'\x65'` and
  `specone state set A done {$'\x2d\x2dforce',}`;
  `{}` and a one-item `{a}` stay one literal word and `${...}` is not a
  brace list, so `find . -name x -exec rm {} +`, `git stash show stash@{0}`,
  `echo ${HOME}`, `echo {a,b}`, `specone status` and
  `specone state set A done {--force}` keep their present result;
  when the brace lists of one simple command would make more than 256 words
  in total and the command holds `specone`, it is refused with the reason
  `a command too complex to check` (without `specone` it is allowed); when a
  part cannot be split into words, holds `specone` and holds a `$'` with a
  backslash, it is refused with that same reason (so
  `specone state set A done $'\x2d\x2dforce' $'\''` is refused); a
  64,000-character command made only of brace lists after `specone` is
  decided in under one second (SECRET-GUARD-AC03).

### FIX-BATCH-FIVE-AC02: Windows launcher names are the CLI

- **Given** the PreToolUse guard
- **When** a command word's last path part (after `/` or `\`), compared
  without case, is `specone`, `specone.cmd`, `specone.exe`, `specone.bat` or
  `specone.py`
- **Then** it is treated as the specone CLI, so
  `.specone/bin/specone.cmd approve A`, `specone.exe approve A`,
  `SPECONE approve A`,
  `'.specone\bin\SPECONE.CMD' findings waive A F1 --reason -` and
  `specone.cmd state set A done --force` are refused with the same reason as
  `specone ...`; `specone-helper.cmd approve A` and `notspecone.exe approve A`
  are allowed.

### FIX-BATCH-FIVE-AC03: The models docs name the spec review

- **Given** the `[models]` comment `specone init` writes and the `[models]`
  rows of docs/guide.md
- **When** a test reads them
- **Then** both, with spacing made even, contain `spec review`,
  `knowledge step` and `not read by any step yet`, in the sentences about
  `light` and `default`.

### FIX-BATCH-FIVE-AC04: The review Action notes match v0.30.0

- **Given** review/ARCHITECTURE.md
- **When** a test reads it
- **Then** with spacing made even it contains `github_error`,
  `2, 4 and 8 seconds`, `publish.resend`, `100 pull requests`,
  `--batch-check` and `64 MB`, and no longer says that `_stopped_before_review`
  is only for `github_rate_limit`.

### FIX-BATCH-FIVE-AC05: Two skill sentences say what the CLI does

- **Given** the spec and review skills and their portable copies
- **When** a test reads them
- **Then** the spec skill's Finish no longer lists `cancelled` among the
  states with no `command`, and says that for a `cancelled` spec
  `specone next <ID>` gives the spec command with `<idea>` (start a new spec)
  (the plugin copy names `/specone:spec <idea>`, the portable copy its own
  form); and the first sentence of the review skill's step 3 names
  `blocker and major findings` as the only ones that go to the second pass.

## Constraints and non-goals

- AC03 amends FIX-BATCH-FOUR-AC08 (the `light` wording); the owner's
  approval of this spec counts as the amendment (D0034); a History line on
  FIX-BATCH-FOUR records it.
- The guard stays one linear pass per command plus the bounded expansion
  (SECRET-GUARD-AC03); it remains best effort (HUMAN-ONLY): variables
  (`$F`), command substitution and `python -m specone.cli` are still not
  read.
- shlex loses quoting, so a quoted brace list is expanded too; that can only
  refuse more, never less.
- AC02 widens the CLI word of HUMAN-ONLY-AC01 and GUARD-GAPS-AC01 to the
  Windows launcher names and any case; it only refuses more, and every
  allowed example there keeps its result; a History line on each records
  it.
- An unquoted backslash path is read as bash reads it (backslashes
  dropped).
- The expansion applies to the human-only and `--force` checks only; the
  secret guard (`shell_words`) and the proof-file write check stay as they
  are (owner choice at approval).
- No new dependency.
- Limits that keep the reading linear (SECRET-GUARD-AC03), each refusing a
  specone command as `a command too complex to check`: more than 2048 brace
  marks or 1024 brace expansion steps in one command (shared by all its
  parts), a `$'...'` escape still unread after the rewrite, or an error
  while reading it. A part that holds `specone`, a quote or backslash at a
  brace mark and a human-only word is read on its raw text, so a quoted `}`
  never hides a list bash expands. These only refuse more (review F1, F11,
  F13).

## Glossary

- **human-only command**: `approve`, `findings waive`, `findings accept` and
  any specone `--force`, which only the owner may run (HUMAN-ONLY).
- **launcher**: the small script that starts the CLI, such as
  `.specone/bin/specone.cmd` on Windows.

- **brace list**: bash's `{a,b}` form, which makes one word per item
  (`x{a,b}y` gives `xay xby`).
- **ANSI-C quoting**: bash's `$'...'` form, where backslash escapes such as
  `\x2d` stand for characters.

## Open questions

## History

- 2026-12-21: Done (full lane); change note changes/2026-12-21-fix-batch-five.md.
- 2026-12-21: Constraints name the guard's reading limits (review F1); AC text unchanged.
