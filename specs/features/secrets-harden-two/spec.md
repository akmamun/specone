---
id: SECRETS-HARDEN-TWO
title: Close the secret-masking, Windows path and git config gaps
status: active
owner: TanmoyShome
app: cli
code: [plugin/cli/src/specone/secrets.py, review/src/specone_review/secrets.py]
tests: [plugin/cli/tests/test_secrets_harden_two.py, review/tests/test_review_secrets.py]
depends_on: [CLI-FINDINGS, SECRET-LIST, SECRET-GUARD, REVIEW-HARDEN]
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
the command in a repository's `core.fsmonitor` setting, so a downloaded
repository with a planted `.git/config` runs code on any `specone`
command. This spec closes all four.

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
- When text holds a private key BEGIN line followed by key data and no END
  line, the system shall mask the key data.
- When a path's part ends in dots or spaces or has an NTFS stream suffix,
  the system shall check the part without them.
- When specone runs git, the system shall turn off `core.fsmonitor`.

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
- **When** the text has a private key BEGIN line, then 8 or more key data
  characters (base64, split by whitespace or by a literal `\n` or `\r`
  escape as in a JSON string), and no END line, as in a cut-off log
- **Then** the BEGIN line and the key data become `***`
- **And** a BEGIN line with no key data after it, such as
  `HEAD = "-----BEGIN RSA PRIVATE KEY-----"`, is unchanged
- **And** a full block with an END line is masked as before

### SECRETS-HARDEN-TWO-AC04: Windows path forms of a secret file are caught

- **Given** `is_secret` in the CLI and in the review Action
- **When** a path part ends in dots or spaces, or has a `:` stream suffix
  (`.env::$DATA`, `.env:x`, `server.pem.`, `server.pem `, `.ssh./id_rsa`)
- **Then** the part is checked without them, and the path is secret
- **And** `notes.txt::$DATA` and `README.md.` are not secret
- **And** the CLI and the Action give the same answer for every path in
  the REVIEW-HARDEN-AC08 cross-check

### SECRETS-HARDEN-TWO-AC05: specone's git calls never run fsmonitor

- **Given** a git repository whose `.git/config` sets `core.fsmonitor` to
  a command that creates a file
- **When** specone runs git through its shared git runner (as
  `walk_files`, `git_text` and `specone pr` do)
- **Then** the command does not run: the file is not created
- **And** git still gives the same output as before

## Constraints and non-goals

- No new dependency. No new audit kind and no schema change.
- The cut-off key and Bearer forms are masking only: `specone audit`
  keeps its kinds and its fast `private-key` search unchanged.
- The path forms are checked on every OS, so the CLI and the Action stay
  the same. On Linux and macOS this adds false positives only for names
  that end in a dot or space or hold a `:`, which are rare.
- Not covered: removing the Action's copy of the rules (a separate
  proposal), and other git settings that run commands, because specone
  reads diffs only with `--name-only` or `--raw` and never triggers them.

## Open questions

## History

- 2026-12-28: Created from the 2026-12-28 code review.
- 2026-12-28: Constraints: the cut-off key is masking only (the audit
  search splits each kind's pattern at `.*?`); no AC changed.
- 2026-12-28: SECRETS-HARDEN-TWO-AC03 amended: AC03: literal `\n`/`\r` escapes separate key data too, so a cut-off key inside a JSON string is masked (spec sync). Owner's choice, 2026-12-28.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-secrets-harden-two.md.
