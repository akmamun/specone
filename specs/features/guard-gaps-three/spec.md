---
id: GUARD-GAPS-THREE
title: Close the code-name regex and git pathspec guard gaps
status: draft
owner: akmamun
app: cli
code: [plugin/cli/src/specone/guard.py, docs/security.md, specs/features/guard-shell/spec.md, specs/features/guard-self/spec.md]
tests: [plugin/cli/tests/test_guard_gaps_three.py]
depends_on: [GUARD-SHELL, GUARD-SELF, SECRET-MASK]
last_reviewed: 2026-12-28
---

# Close the code-name regex and git pathspec guard gaps

## Purpose

The PreToolUse guard (`specone guard`) checks each command an agent runs.
The v0.34 batch review found two small gaps in it.

The first is a false refusal. The guard refuses
`grep -rn 'process.env\.' src`, because it sees a file name that matches
`*.env`. It is a search for code, and v0.33 allowed it. GUARD-SHELL-AC06
already allows a word that ends in a code name such as `process.env`. This
word ends in an escaped dot (`\.`) after the code name, so the exemption
misses it.

The second is a missed refusal. The guard refuses
`git checkout HEAD~1 -- specs`, which rolls back proof files. It lets the
same rollback through when the path uses git pathspec magic, such as
`':/'` or `':(top)specs'`, or when git is told to match paths in any
letter case (`--icase-pathspecs`).

This spec allows the first and refuses the second, failing closed. It also
removes the pathspec line from the known gaps in `docs/security.md`.

## Users and scenarios

- An agent searches code for `process.env\.` or `import.meta.env\.` with
  `grep` or `rg`, and the guard no longer stops it.
- An agent that tries to roll back proof files with a pathspec such as
  `git checkout HEAD~1 -- ':/'` is refused, as it is for `-- specs`.
- A reader of `docs/security.md` no longer sees pathspec magic listed as
  not caught.

## Requirements

- When a Bash command word ends in a code name followed by one `\.` and no file of that name exists, the system shall allow it as GUARD-SHELL-AC06 allows the code name.
- When a rollback from a revision names a path that starts with `:`, or git is told to match paths in any letter case, the system shall refuse it with the proof-file reason.
- When a person reads `docs/security.md`, the system shall no longer list git pathspec magic as a known gap.

## Acceptance criteria

### GUARD-GAPS-THREE-AC01: A code name with an escaped dot is not a secret file

- **Given** the guard on any OS and the word check (Glossary) of a Bash
  call
- **When** a word, or its part after `=`, has as its last space-separated
  part a code name (Glossary, exact letter case) followed by exactly one
  `\.`, such as `grep -rn 'process.env\.' src` or
  `rg 'import.meta.env\.' src`
- **Then** the word is read as the word without that trailing `\.`, under
  every other condition of GUARD-SHELL-AC06, so both calls are allowed
- **And** the call stays refused with the secret-file reason (fail closed)
  when any condition fails: a file named by the code name, by the
  word, or by the word without the `\.` exists from the call's working
  folder (`grep x 'process.env\.'` with a file `process.env` present);
  a `[secrets] files` entry names it; the letter case differs
  (`grep x 'PROCESS.ENV\.'`); the command changes folder
  (`cd sub && grep -rn 'process.env\.' .`); or the name before `\.` is not
  a code name (`cat prod.env\.`, `cat x.env\.`)
- **And** a word with two or more trailing escapes (`process.env\.\.`) gets
  no exemption and is checked as today

### GUARD-GAPS-THREE-AC02: A rollback path with pathspec magic is refused

- **Given** the guard and a project with proof files
- **When** an agent runs `git checkout <rev> [--] <path>` (with or without
  `--`), or `git restore` with `--source <rev>`, `-s <rev>` or
  `--source=<rev>` in any position, and either a path starts with `:`
  after quote removal (git pathspec magic), such as `':/'`, `':/specs'`,
  `':(top)specs'`, `':!docs'` or `':/docs'`, or the command sets
  case-blind matching with the git flag `--icase-pathspecs` or the
  assignment `GIT_ICASE_PATHSPECS=<any value>` before `git`
- **Then** the guard refuses it with the proof-file reason, without
  reading what the path selects (fail closed), also after `git -C
  <folder>`; `git --icase-pathspecs checkout HEAD~1 -- SPECS` is refused
- **And** `git checkout -- ':/'` and `git restore ':/'` with no revision
  (dropping local changes) stay allowed
- **And** `git checkout HEAD~1 -- docs` (a plain path that holds no
  guarded file) stays allowed

### GUARD-GAPS-THREE-AC03: The docs no longer list pathspec magic as a gap

- **Given** `docs/security.md`
- **When** a person reads its notes on the guard
- **Then** the sentence part "nor is a rollback path written with git
  pathspec magic (`:/` or `:(top)`)" is gone, compared with line breaks
  and runs of spaces read as one space
- **And** the doc has the sentence "A rollback from a revision whose path
  starts with `:` (git pathspec magic), or with `--icase-pathspecs` or
  `GIT_ICASE_PATHSPECS` set, is refused, whatever it selects."

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by GUARD-GAPS-THREE`
  History line, with no AC text change (D0034):
  - GUARD-SHELL-AC06: "a word matched only by the `*.env` pattern
    (SECRET-MASK-AC03) is not a secret file when the word, or its part
    after `=`, has as its last space-separated part a code name (Glossary)
    in exactly that letter case, and no file of that name exists from the
    call's working folder" now also covers a code name followed by exactly
    one `\.` (AC01).
  - GUARD-SELF-AC03: "on a `<path>` where a path is a guarded file, a glob
    that matches one, or a folder that holds one (such as `specs/` or `.`)"
    now also covers any path that starts with `:`, and any path when
    `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` is set (AC02).
- Fail-closed cost of AC02: a rollback of a path that is not a proof file,
  written with pathspec magic or with case-blind matching (such as
  `git checkout HEAD~1 -- ':/docs'`), is refused too. The owner runs it in
  a terminal.
- PowerShell is not changed by AC01: there a backslash is a path
  separator, never an escape (GUARD-WINDOWS), so `rg 'process.env\.' src`
  in a PowerShell call stays refused (the safer reading).
- `--glob-pathspecs`, `--noglob-pathspecs` and `--literal-pathspecs` only
  narrow what a path matches, so they need no rule; the guard already
  reads `*` as matching across folders.
- Not changed, refused before and after: `rg "process\.env"` and
  `grep '\.env' README.md` (the escape sits inside the name, not after
  it). v0.33 refused them too. The Grep tool is not affected.
- Not in scope: other regex endings after a code name (`\b`, `[.]`, `\..*`),
  `--pathspec-from-file`, and the two-step rollback (`git reset <rev> --
  <file>`, then `git checkout -- <file>`), which stays a known gap.
- The guard stays best effort on command text (HUMAN-ONLY); the pull
  request diff of the proof files is the control.
- No new dependency.

## Glossary

- **Code name:** as in GUARD-SHELL: `process.env`, `import.meta.env`,
  `Deno.env` or `Bun.env`.
- **Word check:** the guard's check of each word of a shell command
  against the secret-file patterns (GUARD-SHELL-AC06).
- **Proof file:** a file that records a spec's approval or review, such as
  `state.json` or `review.sarif`; the proof-file reason is the refusal
  text the guard gives for it (GUARD-SELF).
- **Rollback:** restoring a file's content from an older revision, as
  `git checkout <rev> -- <path>` does.
- **Fail closed:** when the guard cannot tell what a command touches, it
  refuses.
- **Pathspec magic:** a git path that starts with `:`, such as `:/` (the
  repository top), `:(top)`, `:!` or `:(exclude)`; git reads it as a rule,
  not as a file name.

## Open questions

## Spec review

- 2026-12-28: 4 findings applied: AC01 limited to Bash (PowerShell keeps a backslash as a separator, in Constraints); AC02 also refuses `--icase-pathspecs` and `GIT_ICASE_PATHSPECS` (verified: git restores `specs` from `SPECS` with it); Purpose split into short sentences and Glossary terms added; AC03 names the exact doc sentence and normalizes line breaks.

## History

- 2026-12-28: Created, from proposal
  `docs/proposals/2026-12-28-env-regex-and-pathspec.md` items 1 and 2 and
  the v0.34 delta batch review minors 7 and 8. Both reproduced against the
  v0.34 release candidate with `guard.hook_main`.
