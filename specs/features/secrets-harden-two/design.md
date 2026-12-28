# Design: Close the secret-masking, Windows path and git config gaps (SECRETS-HARDEN-TWO)

## Host plan

None.

## Approach

The same change goes into the CLI's `secrets.py` and the Action's copy, so
the two keep matching.

- AC01: `SECRET_ASSIGN_RE`'s separator group takes an optional closing
  quote before `:` or `=` (`(["']?\s*[:=]\s*)`), so `"api_key": "v"` keeps
  the key and its quotes and masks the value. `_mask_assign` is unchanged.
- AC02: a masking-only `BEARER_RE` (`(?i)\b(bearer[ \t]+)[A-Za-z0-9._~+/-]{16,}=*`),
  applied in `mask_secret_values` after the value patterns. It is not in
  `SECRET_VALUE_KINDS`, so `specone audit` kinds and schema stay the same.
- AC03: a masking-only `CUT_KEY_RE`: the BEGIN line, then key data runs
  split by whitespace or a `\n`/`\r` escape (a key inside a JSON string),
  applied after the value patterns (a full block is already masked). A
  lookahead asks for at least 8 key data characters in total. The
  separators share no character with the runs, so matching stays linear.
  The `private-key` audit kind is unchanged: `audit_checks` splits it at
  `.*?` for its fast search.
- AC04: `_windows_name(part)`: the part up to the first `:`, without
  trailing dots and spaces; the part itself when that leaves nothing. It is
  a second check, never a replacement: a path is secret when its parts as
  written or their Windows form match (`_parts_match` in the CLI; both
  forms in the Action's `is_secret`; both names in `_plain_name`).
  specone's own-file exemption reads the parts as written (review finding
  windows-name-replaces-raw-name).
- AC05: `_git` adds `-c core.fsmonitor=false`. `specone pr`'s other git
  calls go through `_git`; its `git push` reads no work tree, so it never
  runs fsmonitor and stays as it is (FLOW-SHIP-AC02 checks its argv).

Rejected: OS-specific path rules (the CLI and the Action must agree);
turning off `core.hooksPath` (read commands run no hooks; `git push` runs
the user's own hooks on purpose).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/secrets.py | JSON keys, Bearer, cut-off key, Windows names, fsmonitor | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04, SECRETS-HARDEN-TWO-AC05 |
| review/src/specone_review/secrets.py | the same masking and Windows names | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04 |
| plugin/cli/tests/test_secrets_harden_two.py | New: CLI tests | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04, SECRETS-HARDEN-TWO-AC05 |
| review/tests/test_review_secrets.py | Action tests and CLI cross-check | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `subprocess` | python >=3.11 | stack.md |
| git `-c core.fsmonitor=false` | git 2.54 local | reproduced in a scratch repo, 2026-12-28 |

## New dependencies

None.

## Tasks

### 1. Failing tests

- [x] 1.1 Write failing CLI tests for AC01 to AC05 (covers: SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04, SECRETS-HARDEN-TWO-AC05; reuse: mask_secret_values (plugin/cli/src/specone/secrets.py:204))
- [x] 1.2 Write failing Action tests for AC01 to AC04 (covers: SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04; reuse: _load_cli_secrets (review/tests/test_review_secrets.py:118))

### 2. Code

- [x] 2.1 Masking in both copies (covers: SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03; reuse: SECRET_ASSIGN_RE (plugin/cli/src/specone/secrets.py:180))
- [x] 2.2 Windows names in both copies (covers: SECRETS-HARDEN-TWO-AC04; reuse: _secret_match (plugin/cli/src/specone/secrets.py:850))
- [x] 2.3 fsmonitor off (covers: SECRETS-HARDEN-TWO-AC05; reuse: _git (plugin/cli/src/specone/secrets.py:1107))
