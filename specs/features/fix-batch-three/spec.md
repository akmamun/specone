---
id: FIX-BATCH-THREE
title: Fixes for the open findings of older specs (v0.29.0)
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/findings.py, plugin/cli/src/specone/context.py, plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/state.py, plugin/cli/src/specone/stack/stackmd.py, plugin/cli/src/specone/templates/launcher.tmpl, plugin/cli/src/specone/validate.py, plugin/cli/src/specone/map.py, docs/cli-json.md, specs/features/ci-fast/spec.md, specs/features/cli-windows/spec.md, specs/features/findings-close/spec.md, specs/features/proof-inputs/spec.md, specs/features/release-guard/design.md]
test: make -C ../.. test
tests: [plugin/cli/tests/, review/tests/]
depends_on: [FINDINGS-CLOSE, HARDENING, PROOF-INPUTS, STACK-DRIFT, STEP-KNOWLEDGE, CLI-WINDOWS]
last_reviewed: 2026-12-20
---

# Fixes for the open findings of older specs (v0.29.0)

## Purpose

Older specs carry 62 open minor and nit review findings. A check of each
against today's code (2026-12-20) found 29 still real, 27 already fixed by
later work and 6 that are not defects. Thirteen of the real ones change what
specone does, in ten ACs: a finding that closes when its code could not be
checked, a hash that reads a spec differently from the parser, a crash on
odd input, a slow pattern, a false stack change, extra knowledge in a
trimmed context, and a Windows launcher that could start a batch file. The
other 16 (wording, docs, test names and tests) are fixed in the same batch
with no behavior change.

## Users and scenarios

- A reviewer's finding stays open when specone cannot tell whether its
  code changed, so no finding closes by accident.
- A maintainer approves a spec whose AC section has a fenced example; the
  approval covers exactly the ACs the parser reads.
- A developer runs `specone validate` or a state move on an odd record and
  gets a normal answer, not an internal error.
- A Windows user with an old `specone.bat` on PATH never has it started.

## Requirements

- When specone cannot tell whether a finding's code changed, the system
  shall keep the finding open.
- When specone hashes an AC section, the system shall read fenced blocks the
  same way as the spec parser.
- When git cannot hash the rename candidates in one call, the system shall
  hash each candidate alone.
- When a git argument cannot be passed to git, the system shall treat it as
  a git failure.
- When a heading line is very long, the system shall read it in linear time.
- When stack drift compares runtimes and the package manager, the system
  shall ignore dependencies.
- When a trimmed context role is built, the system shall keep only module
  files from the app's own modules folder.
- When the Windows launcher looks for an installed CLI, the system shall
  never start a batch file.

## Glossary

- **Finding Fnn**: finding number nn in a spec's `review.sarif` (for
  example FINDINGS-CLOSE F30).
- **Lens**: the kind of review that reports a finding, such as
  `spec-compliance` or `security`.
- **Older finding**: an open finding recorded before findings had a
  baseline (FINDINGS-CLOSE-AC06); specone checks it against git history.
- **`baseline unknown`**: the `kept_open` reason specone gives when it cannot
  tell whether a finding's code changed (FINDINGS-CLOSE).
- **AC section hash**: the hash of a spec's Acceptance criteria text that an
  approval records.
- **Fenced block**: lines between two marker lines of three or more
  backticks or tildes.
- **Rename candidate**: a changed file that specone compares with secret
  files by content, so a copy of a secret is left out of the review diff.
- **Stack drift**: a difference between an app's `stack.md` and what specone
  detects now (`stack_changed`).
- **Trimmed role**: `specone context --role plan`, `test` or `implement`
  (STEP-KNOWLEDGE).
- **Batch file**: a Windows `.bat` or `.cmd` file.

## Acceptance criteria

### FIX-BATCH-THREE-AC01: A path outside the project keeps an older finding open

- **Given** an older open finding whose file path leaves the project (such
  as `../x.py`)
- **When** the next review of its lens is recorded without it
- **Then** it stays open with the `kept_open` reason `baseline unknown`, also
  when git has no commit at or before its first report and when the project
  is not in git (FINDINGS-CLOSE F30)

### FIX-BATCH-THREE-AC02: A git failure keeps an older finding open

- **Given** an older open finding with a file path, in a git repository with
  at least one commit
- **When** the next review of its lens is recorded without it
- **Then** it stays open with `baseline unknown` when the commit lookup or
  the diff exits non-zero or times out, or when the tracked-file check times
  out or cannot start
- **And** a file that git reports as not tracked and that exists counts as
  changed, as before
- **And** in a repository with no commit yet, it closes as before
  (FINDINGS-CLOSE F31, F34)

### FIX-BATCH-THREE-AC03: An unreadable file keeps a finding open

- **Given** an open finding, with or without a baseline, whose path holds
  something that cannot be read as a file: a folder or other non-regular
  file, a file with a read error, or a path that cannot be resolved (such as
  a symlink loop)
- **When** the next review of its lens is recorded without it
- **Then** it stays open with `baseline unknown`, and `specone findings add`
  exits 0 with no internal error
- **And** when nothing exists at the path (also a dangling symlink), the file
  is gone and the finding closes as before
- **And** when the file could not be read when the finding was reported, no
  valid baseline is stored, so the next run keeps it open with `baseline
  unknown` until a review reports it again (FINDINGS-CLOSE F35, F36)

### FIX-BATCH-THREE-AC04: The AC hash reads fences like the parser

- **Given** a spec whose AC section has a fenced block opened with three
  backticks that holds a line of three tildes and a later `## ` line
- **When** the AC section hash is computed (approve, validate)
- **Then** a fence closes only with the marker that opened it, as in the
  spec parser, so the `## ` line inside the block does not end the AC
  section and changing text after it changes the hash
- **And** an unclosed fence runs to the end of the file, as in the spec
  parser (HARDENING F19)

### FIX-BATCH-THREE-AC05: Rename candidates are hashed one by one when the batch fails

- **Given** a branch that adds a copy of a secret file's content under
  another name, and another changed file that git cannot hash
- **When** `specone findings scope <ID>` runs
- **Then** the copy and the secret file are both listed in `secret_files`
  and the copy's content is not in the diff file (HARDENING-AC01)
- **And** the file that cannot be hashed is matched to no secret file and is
  handled as any other changed file (HARDENING F21)

### FIX-BATCH-THREE-AC06: A NUL byte in a git argument is a git failure

- **Given** a spec whose recorded approval time holds a NUL byte, in a git
  repository
- **When** `specone validate <ID> --json` runs, and when
  `specone state set <ID> <state>` runs
- **Then** the spec is not reported `approval_stale` because of that check,
  as outside git (PROOF-INPUTS-AC02), each command exits with the same code
  as for the same spec outside git, and no output says `internal error`
  (PROOF-INPUTS F32)

### FIX-BATCH-THREE-AC07: A long heading line is read in linear time

- **Given** a spec with the line `## a`, then 100,000 spaces, then `b`
- **When** its AC section hash is computed
- **Then** it takes under 1 second
- **And** for `## Acceptance criteria`, `##  Acceptance Criteria ##` and
  `## acceptance criteria  ` the AC section is found as before (HARDENING
  F22)

### FIX-BATCH-THREE-AC08: Stack drift ignores dependency names

- **Given** an app with a confirmed `stack.md` that has no package-manager
  row, no package manager detected, and a detected dependency named
  `package-manager`
- **When** `specone validate` runs with no spec IDs
- **Then** no `stack_changed` is reported for the app
- **And** given a `stack.md` with a runtime row `python`, no `python` runtime
  detected and a detected dependency named `python`, `stack_changed` names
  `python` with its `stack.md` value and `-` as detected (STACK-DRIFT-AC02,
  STACK-DRIFT F5)

### FIX-BATCH-THREE-AC09: Trimmed roles keep only the app's own module files

- **Given** a `.md` file under the common knowledge `modules/` folder and one
  under a nested `modules/` folder inside the app's knowledge folder, both
  listed by `specone context <ID> --json` without `--role`
- **When** `--role plan`, `--role test` or `--role implement` runs
- **Then** neither file is in `knowledge` or `files`, and `estimated_tokens`
  does not count them; a matching file directly in the app's own `modules/`
  folder is still listed
- **And** `--role review` and the output without `--role` are the same as
  before (STEP-KNOWLEDGE F1, F2; owner, 2026-12-20)

### FIX-BATCH-THREE-AC10: The Windows launcher never starts a batch file

- **Given** Windows and a `specone.bat` or `specone.cmd` (in any letter case)
  in an absolute PATH folder
- **When** the launcher looks for an installed CLI
- **Then** it skips the batch file; a `specone.exe` in the same or a later
  PATH folder is still used, then `python -m specone`; with neither, it
  reports the CLI as missing, as today (CLI-WINDOWS F1)

## Constraints and non-goals

- No new dependency.
- AC01 applies the FINDINGS-CLOSE Constraints rule "a stored path that
  leaves the project keeps a finding open" before the FINDINGS-CLOSE-AC06
  rule "outside git, or with no such commit, it is marked fixed as before";
  AC03 says that a folder at the path is not "gone" (FINDINGS-CLOSE-AC02).
  FINDINGS-CLOSE gets a History line for both. No other approved AC
  changes.
- Defaults kept as today: inside a git repository with no `git` program on
  PATH, an older finding closes as outside git (FINDINGS-CLOSE-AC06); an
  older finding with no usable first-report time closes as today.
- Fence rules are exactly those of the spec parser (`spec.py`); this spec
  adds none. The spec parser's own heading reader is out of scope (it is
  already linear).
- Non-goal: the `changed` list of `specone stack detect --write`; only the
  `stack_changed` comparison changes.
- The AC10 tests that start the launcher run on Windows only and are skipped
  elsewhere with a reason that names FIX-BATCH-THREE-AC10; a test that fakes
  Windows `shutil.which` may run on every OS.
- Also in this batch, with no behavior change (16 findings): CI-FAST F1
  (rename the `test_step` test helper) and F2 (its Constraints line says a
  wheel built from an sdist is reused from the pip cache without a new hash
  check); FINDINGS-CLOSE F32 and F33 (two tests: an outside path checked
  only by the outside rule, and an AC-only finding outside git);
  PROOF-INPUTS F30 (its Constraints name `test_field_hashes`); RELEASE-GUARD
  F1 (design.md names the right CONTRIBUTING section); CODEX-SIMPLE F1,
  LEGACY-SPECS F7, STEP-KNOWLEDGE F3 and NO-BEHAVIOR-CHANGE F19 (stronger or
  cleaner tests); REQ-WORDING F3 (the state path is resolved once per spec in
  `validate`); CLI-WINDOWS F4 (tests start the CLI as
  `python <path>/bin/specone` on every OS; owner, 2026-12-20), F5 (the
  `run_quietly` docstring names the pipe-held case), F6 (a comment cites
  AC03) and F7 (its `code:` list); NO-BEHAVIOR-CHANGE F25 (`docs/cli-json.md`
  names the green-run conditions).
- The change note holds a script of `specone findings accept` commands (the
  29 fixed here and the 27 fixed earlier) and `specone findings waive`
  commands (the 6 that are not defects); the owner runs it after the merge.
  The script is not shipped in the CLI.
- Non-goal: changing `--role review` (STEP-KNOWLEDGE-AC01 stays as is).
- Non-goal: REVIEW-BASE F1 (squash-merged reviews) is by design under
  REVIEW-BASE-AC01; it is waived, not changed.

## History

- 2026-12-20: Created from the triage of 62 open findings (owner: "do all
  and make 29"); owner choices: trimmed roles only, tests changed for
  CLI-WINDOWS F4, a repository with no commit closes as before, a close-out
  script for the owner.
- 2026-12-20: Spec review applied (17 findings): counts fixed, AC02 split by
  outcome, AC03 boundary with "gone", observable Thens for AC05, AC06 and
  AC08, AC07 input fixed, AC09 `files` and tokens, AC10 cases, Glossary.
- 2026-12-20: Done (full lane); change note changes/2026-12-20-fix-batch-three.md.
