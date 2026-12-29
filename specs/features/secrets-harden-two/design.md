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
- AC03: SECRET-MASK's `PRIVATE_KEY_OPEN_RE` (the BEGIN line stays, the rest
  goes). PR #165's own `CUT_KEY_RE` went at the merge: it kept key data
  behind header lines, log prefixes and `-` lines. `BEARER_RE` is a row of
  `_MASK_PASSES` in both copies.
- AC04: `windows_name(part)`: the part up to the first `:`, without
  trailing dots and spaces; the part itself when that leaves nothing. It is
  a second check, never a replacement: a path is secret when its parts as
  written or their Windows form match (`_parts_match` in the CLI; both
  forms in the Action's `is_secret`; both names in `_plain_name`).
  specone's own-file exemption reads the parts as written (review finding
  windows-name-replaces-raw-name).
- AC05: `_git` adds `GIT_READ` (file monitor, hooks folder and signature
  check off) to every read. `_git_shield` reads `git config --list -z
  --show-scope` once per command and folder and turns each filter command
  and `hook.<name>` of the repository's own into a `-c` setting: the user's
  value, or empty with `required` off. Git before 2.26 falls back to
  `--local` and `--worktree`. With `GIT_CONFIG` set, or a repository
  `process` next to only a user `clean`, no git runs. With such a setting, `status` and `diff` get
  `--ignore-submodules=dirty`. `switch` and `worktree add` get none of this.

Rejected: OS-specific path rules (the CLI and the Action must agree); a
fixed `-c` list for filters (the names are free text); reading each
submodule's config, stopping partial-clone transport programs and refusing
checkouts (too large; known gaps).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | code names in their Windows form | SECRETS-HARDEN-TWO-AC04 |
| plugin/cli/src/specone/secrets.py | JSON keys, Bearer, cut-off key, Windows names, git shield | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04, SECRETS-HARDEN-TWO-AC05 |
| review/src/specone_review/secrets.py | the same masking and Windows names | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04 |
| plugin/cli/tests/test_secrets_harden_two.py | New: CLI tests | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04, SECRETS-HARDEN-TWO-AC05 |
| review/tests/test_review_secrets.py | Action tests and CLI cross-check | SECRETS-HARDEN-TWO-AC01, SECRETS-HARDEN-TWO-AC02, SECRETS-HARDEN-TWO-AC03, SECRETS-HARDEN-TWO-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `subprocess` | python >=3.11 | stack.md |
| git `-c`, `config --show-scope` | git 2.54 local | each planted command reproduced in a scratch repo, 2026-12-29 |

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
