feat(SECRETS-HARDEN-TWO): close the secret-masking and path gaps from the 2026-12-28 review

## What changed

- SECRETS-HARDEN-TWO-AC01: secret-named JSON keys have their values masked (CLI and Action).
- SECRETS-HARDEN-TWO-AC02: `Bearer` tokens are masked; audit kinds unchanged.
- SECRETS-HARDEN-TWO-AC03: a cut-off private key (8 or more key characters, also JSON-escaped) is masked.
- SECRETS-HARDEN-TWO-AC04: NTFS stream and trailing-dot or trailing-space names of secret files are caught (CLI and Action), as a second check.
- SECRETS-HARDEN-TWO-AC05: git calls run with `core.fsmonitor=false`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECRETS-HARDEN-TWO-AC01 | Secret-named JSON keys are masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC02 | Bearer tokens are masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC03 | A private key with no END line is masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC04 | Windows path forms of a secret file are caught | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC05 | specone's git calls never run fsmonitor | `plugin/cli/tests/test_secrets_harden_two.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SECRETS-HARDEN-TWO` | 2 | 2026-12-28T07:03:08Z (1.8 s) |
| green | `make -C ../.. test-spec SPEC=SECRETS-HARDEN-TWO` | 0 | 2026-12-28T08:28:13Z (2.0 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-28T08:28:57Z (226 s, proven by FIX-BATCH-SIX at the same commit) |

## Review

Review: 8 findings; by severity: blocker 0, major 1, minor 4, nit 3; by lens: security 3, spec-compliance 5; open 0, fixed 8, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-secrets-harden-two.md](changes/2026-12-28-secrets-harden-two.md)
