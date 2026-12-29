feat(SECRETS-HARDEN-TWO): close the secret-masking, Windows path and git config gaps

## What changed

- SECRETS-HARDEN-TWO-AC01: secret-named JSON keys have their values masked (CLI and Action).
- SECRETS-HARDEN-TWO-AC02: `Bearer` tokens are masked; audit kinds unchanged.
- SECRETS-HARDEN-TWO-AC03: everything after a private key's BEGIN line is masked, also for a cut-off key.
- SECRETS-HARDEN-TWO-AC04: NTFS stream and trailing-dot or trailing-space names of secret files are caught (CLI and Action), as a second check.
- SECRETS-HARDEN-TWO-AC05: git reads start no file monitor, filter, hook or signature program that the repository's own config names.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECRETS-HARDEN-TWO-AC01 | Secret-named JSON keys are masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC02 | Bearer tokens are masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC03 | A private key with no END line is masked | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC04 | Windows path forms of a secret file are caught | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC05 | Reading a repository starts no program its git config names | `plugin/cli/tests/test_secrets_harden_two.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SECRETS-HARDEN-TWO` | 2 | 2026-12-29T06:56:54Z (9.7 s) |
| green | `make -C ../.. test-spec SPEC=SECRETS-HARDEN-TWO` | 0 | 2026-12-29T06:57:09Z (11.0 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-29T06:58:56Z (1385 s) |

The red run is the last review fix's. The amended AC03 and AC05 were coded before their approval and have no failing red run of their own.

## Review

Review: 22 findings; by severity: blocker 0, major 3, minor 13, nit 6; by lens: security 9, spec-compliance 13; open 1, fixed 21, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-secrets-harden-two.md](changes/2026-12-29-secrets-harden-two.md)
