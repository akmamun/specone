---
id: SECRETS-HARDEN-TWO
title: Close the secret-masking, Windows path and git config gaps
status: active
owner: TanmoyShome
app: cli
code: [plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/guard.py, review/src/specone_review/secrets.py, CHANGELOG.md, CONTRIBUTING.md, README.md, docs/PROGRESS.md, docs/decisions/0044-node-26-in-ci.md, docs/decisions/0062-node-seeds-name-test-files.md, docs/install.md, docs/security.md, evals/README.md, evals/seeds/node-test-script/package.json, evals/seeds/node-verify-scripts/package.json, evals/seeds/todo-important-host-plan/specs/001-todo-important/plan.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/branch.py]
tests: [plugin/cli/tests/test_secrets_harden_two.py, plugin/cli/tests/test_guard_shell.py, review/tests/test_review_secrets.py]
depends_on: [CLI-FINDINGS, SECRET-LIST, SECRET-GUARD, REVIEW-HARDEN, SECRET-MASK]
last_reviewed: 2026-12-29
---

# Close the secret-masking, Windows path and git config gaps

## Purpose

The 2026-12-28 code review found four gaps in how specone keeps secrets
safe. Secret masking misses values in JSON, `Bearer` tokens and private
keys that have no END line. The review Action uses the same masking before
it sends text to a model, so these values can reach the model provider.
On Windows, `.env::$DATA` and `server.pem.` open the secret file, but the
secret-file check does not catch them. And specone's own git calls run
the commands a repository's own git config names (`core.fsmonitor`, clean
filters, hooks), so a downloaded repository with a planted `.git/config`
runs code on any `specone` command. This spec closes all four.

## Users and scenarios

- A developer's findings, waiver reasons and metrics never show a secret
  value written in JSON, in an `Authorization` header or in a cut-off key.
- A team using the review Action never sends those values to the model.
- An agent on Windows cannot read a secret file through a stream name or a
  trailing dot.
- A developer who runs specone in a downloaded repository does not run
  that repository's git config commands.

## Requirements

- When text holds a secret-named JSON key with a quoted value, the system
  shall mask the value.
- When text holds `Bearer` followed by a token, the system shall mask the
  token.
- When text holds a private key BEGIN line and no END line, the system
  shall mask everything after the BEGIN line.
- When a path's part ends in dots or spaces or has an NTFS stream suffix,
  the system shall check the part without them.
- When specone reads a repository with git, the system shall start no file
  monitor, filter, hook or signature program that the repository's own git
  config names.

## Acceptance criteria

### SECRETS-HARDEN-TWO-AC01: Secret-named JSON keys are masked

- **Given** `mask_secret_values` in the CLI and in the review Action
- **When** the text is `{"api_key": "abcd1234efgh5678"}` or
  `{'auth_token': 'abcd1234efgh5678'}`
- **Then** the value becomes `***` and the key and quotes stay:
  `{"api_key": "***"}`
- **And** `{"name": "abcd1234efgh5678"}` is unchanged, because the name
  has no `key`, `secret`, `token` or `password` in it

### SECRETS-HARDEN-TWO-AC02: Bearer tokens are masked

- **Given** `mask_secret_values` in the CLI and in the review Action
- **When** the text has `Bearer` (any case) and then a token of 16 or
  more token characters, such as
  `Authorization: Bearer abcdefgh12345678xyz`
- **Then** the token becomes `***`: `Authorization: Bearer ***`
- **And** `f"Bearer {token}"` in code is unchanged
- **And** `specone audit` reports the same kinds as before: a Bearer
  token is masked, not a new audit kind

### SECRETS-HARDEN-TWO-AC03: A private key with no END line is masked

- **Given** `mask_secret_values` in the CLI and in the review Action
- **When** the text has a private key BEGIN line and no END line after it,
  as in a cut-off log
- **Then** the BEGIN line stays and everything after it, to the end of the
  text, becomes `***` (SECRET-MASK-AC01): key data of any length, header
  lines (`Proc-Type:`), lines with a log prefix, and removed (`-`) lines
  of a diff
- **And** a BEGIN line with nothing after it, not even a line break, is
  unchanged
- **And** a full block with an END line is masked as before

### SECRETS-HARDEN-TWO-AC04: Windows path forms of a secret file are caught

- **Given** `is_secret` in the CLI and in the review Action
- **When** a path part ends in dots or spaces, or has a `:` stream suffix
  (`.env::$DATA`, `.env:x`, `server.pem.`, `server.pem `, `.ssh./id_rsa`)
- **Then** the part is checked without them, and the path is secret
- **And** `notes.txt::$DATA` and `README.md.` are not secret
- **And** the CLI and the Action give the same answer for every path in
  the REVIEW-HARDEN-AC08 cross-check

### SECRETS-HARDEN-TWO-AC05: Reading a repository starts no program its git config names

- **Given** a git repository whose own config (local, worktree, or a file
  one of them includes) names programs
- **When** specone reads it through its shared git runner (`status`, `diff`,
  `ls-files`, `log` and every other call but `switch` and `worktree add`)
- **Then** no `core.fsmonitor` command, `filter.<name>` command (`clean`,
  `smudge`, `process`), hook or `log.showSignature` program from the
  repository starts, and git gives the same output as before when the
  repository names no filter or `hook.<name>` command
- **And** the user's own filters (system, global or command line) still run,
  and so do exactly the commands `git lfs install` writes for the filter
  `lfs` in the repository's config, unless that config names an
  `lfs.extension.` program
- **And** when a filter or `hook.<name>` command is turned off, `status` and
  `diff` report a submodule only when its commit changed
- **And** specone reads the config once per command and folder; when it
  cannot, or cannot turn a filter off (a name with `=`), the call fails as
  it does without git
- **And** `git switch` and `git worktree add` run as if typed by hand

## Constraints and non-goals

- No new dependency. No new audit kind and no schema change.
- The cut-off key and Bearer forms are masking only: `specone audit`
  keeps its kinds and its fast `private-key` search unchanged.
- Amends GUARD-SHELL-AC06 (a History line there, no AC rewrite): the guard
  compares a code name in its Windows form, so a sentence that ends in
  `process.env.` stays allowed.
- The path forms are checked on every OS, so the CLI and the Action stay
  the same. On Linux and macOS this adds false positives only for names
  that end in a dot or space or hold a `:`, which are rare.
- Diff programs (`diff.external`, `diff.<driver>.command` and `textconv`)
  need no setting: specone's diffs use `--name-only`, `--raw` or
  `--no-ext-diff --no-textconv`. A test plants them.
- A turned-off filter is not `required` either, so git reads the file as it
  is. Such a file looks changed to specone once git reads its content again.
  To keep the filter (git-crypt, for one), put it in the user's own config.
- Hooks from a hooks folder are off in every read, the user's own too,
  because `core.hooksPath` is one setting.
- Git before 2.26 cannot say which file a setting comes from. There specone
  reads only the repository's own config, so a user filter that the
  repository replaces is off instead of restored.
- Known gaps, listed in `docs/security.md`: a submodule's own config, the
  transport programs of a partial clone, the checkouts the user asks for
  (`specone branch`, `clean_run`), the push of `specone pr`, and `gh`.
- Not covered: removing the Action's copy of the rules (a separate
  proposal), and the review Action's git calls, which read commits in a
  checkout whose `.git/config` the pull request cannot write.

## Glossary

- **Clean, smudge and process filter**: commands git runs on a file's
  content when it reads the file (clean), writes it (smudge) or both
  (process).
- **Submodule**: a git repository checked out inside another one.
- **Partial clone**: a clone that loads some file contents only when needed.
- **Transport program**: a program git starts to talk to another repository.
- **Shared git runner**: the function `git` in the CLI's secrets module.

## Open questions

## Spec review

- 2026-12-29 (amend): AC05 covers reads only (owner's choice): submodule
  configs, partial clones and checkouts the user asks for are known gaps.
  Glossary added. AC03: the line-break case is named.

## History

- 2026-12-28: Created from the 2026-12-28 code review.
- 2026-12-28: Constraints: the cut-off key is masking only (the audit
  search splits each kind's pattern at `.*?`); no AC changed.
- 2026-12-28: SECRETS-HARDEN-TWO-AC03 amended: AC03: literal `\n`/`\r` escapes separate key data too, so a cut-off key inside a JSON string is masked (spec sync). Owner's choice, 2026-12-28.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-secrets-harden-two.md.
- 2026-12-29: SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC05 amended: Owner decisions 2026-12-29 (merge of PR 165): AC03 follows SECRET-MASK-AC01 (the BEGIN line stays, everything after it is masked); AC05 covers every program a repository's own git config names (filters, hooks, signature and transport programs, submodules), not only core.fsmonitor.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-secrets-harden-two.md.
