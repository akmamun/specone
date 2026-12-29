---
id: SECRETS-HARDEN-TWO
title: Close the secret-masking, Windows path and git config gaps
status: active
owner: TanmoyShome
app: cli
code: [plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/branch.py, plugin/cli/src/specone/guard.py, review/src/specone_review/secrets.py]
tests: [plugin/cli/tests/test_secrets_harden_two.py, plugin/cli/tests/test_fix_batch_four.py, plugin/cli/tests/test_guard_shell.py, review/tests/test_review_secrets.py]
depends_on: [CLI-FINDINGS, SECRET-LIST, SECRET-GUARD, REVIEW-HARDEN, SECRET-MASK]
last_reviewed: 2026-12-28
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
- When specone runs git through its shared runner, the system shall start
  no program that the repository's own git config names, as
  SECRETS-HARDEN-TWO-AC05 lists.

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

### SECRETS-HARDEN-TWO-AC05: A repository's own git config starts no program

- **Given** a git repository whose own config (local, worktree, or a file
  one of them includes) names programs, and the user's own config (system,
  global or command line)
- **When** specone runs git through its shared git runner (as
  `walk_files`, `git_text` and `specone branch` do)
- **Then** none of these from the repository starts: the `core.fsmonitor`
  command, a `filter.<name>.clean`, `smudge` or `process` command (whatever
  characters the name has), a hook (`.git/hooks`, `core.hooksPath` or
  `hook.<name>.command`), and the signature program of `log.showSignature`
- **And** a filter command from the user's own config still runs, also when
  the repository's config replaces it; so do, in the repository's own config,
  exactly the commands `git lfs install` writes for the filter `lfs`. But
  when the repository's own config has an `lfs.extension.` key, no `git-lfs`
  filter command runs, the user's own included
- **And** `git status` and `git diff` look inside submodules only when a
  `.gitmodules` file exists, git's top folder is the one that holds `.git`,
  and every checked-out submodule's config can be read, is at most 5 levels
  deep and names no filter, config hook or transport program to turn off;
  else they report a submodule only when its commit changed
- **And** when the repository's own config names a transport program
  (`core.sshCommand`, `core.askPass`, `credential.helper`,
  `remote.<name>.uploadpack` or `vcs`, a `protocol.` key, or a
  `<helper>::` URL), git loads no missing object of a partial clone; with
  Git older than 2.45, which cannot turn this off, no git call starts in
  such a partial clone
- **And** `git switch` to an existing branch and `git worktree add` do not
  start when a `smudge` or `process` filter is turned off with no user
  command in its place, or when a `git-lfs` one is set and the repository's
  own config names a transport program or an LFS transfer program
  (`lfs.customtransfer.`, `standalonetransferagent`), whether or not a file
  uses the filter; `specone branch` then says why and names the command to
  run by hand. `git worktree add` also does not start when that config has
  an `includeIf`
- **And** specone reads the config once per command and folder, and again
  after a `git switch`; when it cannot read it, the git call fails as it
  does without git
- **And** in a repository with none of these settings, and no submodule
  without a `.gitmodules` file, git gives the same output as before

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
  do not start: specone's diffs use `--name-only`, `--raw` or
  `--no-ext-diff --no-textconv`, and `diff.submodule` is always `short`, so
  git writes no patch from inside a submodule. Tests plant them. Merge drivers, editors,
  pagers and aliases never start in these calls either.
- A turned-off filter is not `required` either, so git reads the file as it
  is instead of failing. Such a file looks changed to specone once git reads
  its content again. To keep such a filter (git-crypt, for one), put its
  commands in the user's own config: `git config --global filter.<name>...`.
- Hooks from a hooks folder are off in every shared runner call, the user's
  own too, because `core.hooksPath` is one setting. So `specone branch` runs
  no `post-checkout` hook.
- Git older than 2.26 cannot say which file a setting comes from, so
  specone treats it like a missing git.
- Not covered: removing the Action's copy of the rules (a separate
  proposal); the review Action's git calls, which read commits in a checkout
  whose `.git/config` the pull request cannot write; and the push of
  `specone pr` and the `gh` calls, which use the repository's and the user's
  hooks and transport programs on purpose, after the user's yes.

## Glossary

- **Clean, smudge and process filter**: commands git runs on a file's
  content when it reads the file (clean), writes it (smudge) or both
  (process).
- **Submodule**: a git repository checked out inside another one.
- **Partial clone**: a clone that loads some file contents only when needed.
- **Transport program**: a program git starts to talk to another repository.
- **Shared git runner**: the function `git` in the CLI's secrets module; all
  commands call git through it.

## Open questions

## Spec review

- 2026-12-29 (amend): AC05: LFS transfer programs, conditional includes, a
  moved work tree, `diff.submodule`, the submodule listing and Git older than
  2.45 are covered now, each with a planted test; the fail-closed rules are
  named; the user's LFS filter clause and the Requirement are exact; Glossary
  added. AC03: the line-break case is named.

## History

- 2026-12-28: Created from the 2026-12-28 code review.
- 2026-12-28: Constraints: the cut-off key is masking only (the audit
  search splits each kind's pattern at `.*?`); no AC changed.
- 2026-12-28: SECRETS-HARDEN-TWO-AC03 amended: AC03: literal `\n`/`\r` escapes separate key data too, so a cut-off key inside a JSON string is masked (spec sync). Owner's choice, 2026-12-28.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-secrets-harden-two.md.
- 2026-12-29: SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC05 amended: Owner decisions 2026-12-29 (merge of PR 165): AC03 follows SECRET-MASK-AC01 (the BEGIN line stays, everything after it is masked); AC05 covers every program a repository's own git config names (filters, hooks, signature and transport programs, submodules), not only core.fsmonitor.
