# Change note: Close the secret-masking and path gaps from the 2026-12-28 review (SECRETS-HARDEN-TWO)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/secrets-harden-two/spec.md`
- Commit range: a156a05a..feat/secrets-harden-two (merge base with main; the branch also holds the rest of v0.34)
- Review: 10 findings; by severity: blocker 0, major 1, minor 5, nit 4; by lens: security 3, spec-compliance 7; open 0, fixed 10, waived 0.

## What changed

- SECRETS-HARDEN-TWO-AC01: a quoted JSON key with a secret-like name (`"api_key": "..."`) has its value masked, in the CLI and in the review Action.
- SECRETS-HARDEN-TWO-AC02: a `Bearer` token is masked and the word `Bearer` stays; the audit's secret kinds are unchanged.
- SECRETS-HARDEN-TWO-AC03: a private key cut off before its END line is masked once 8 or more key characters follow the BEGIN line, also when a literal `\n` or `\r` escape splits it (a key inside a JSON string). A BEGIN line alone is kept.
- SECRETS-HARDEN-TWO-AC04: a secret file named with an NTFS stream (`server.pem::$DATA`) or trailing dots or spaces is caught, in the CLI and in the Action. The Windows form is a second check; the plain name still matches as before.
- SECRETS-HARDEN-TWO-AC05: specone's git calls run with `core.fsmonitor=false`, so a repository's config never runs a command.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECRETS-HARDEN-TWO-AC01 | new | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC02 | new | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC03 | new (amended once) | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC04 | new | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC05 | new | `plugin/cli/tests/test_secrets_harden_two.py` |

## Decisions made during the work

- The cut-off key and Bearer forms are masking only (`CUT_KEY_RE`, `BEARER_RE`): the audit splits each kind's pattern at `.*?`, so adding them as kinds would have broken it. Recorded in the spec's Constraints.
- `git push` does not run fsmonitor, so `pr.py`'s push argv is unchanged (FLOW-SHIP-AC02 checks it exactly).
- Review round 1 found a major regression (the Windows name replaced the raw name) and five smaller gaps; round 2 found the missing 8-character minimum and a stale regex in design.md; round 3 was clean.
- The review of the amended AC03 asked for an Action test of the JSON-escaped key and a 7-character case; both were added (tests only, no behavior change).
- Spec sync found the JSON-escape separators had no AC. The owner chose to change the spec: AC03 was amended and approved again; the move back to reviewing was marked no behavior change.
- Verify ran `make check` from a clone whose path has no space. Waivers: none. Forced moves: none.

## Follow-ups

- Proposals still to write: the secret guard failing open when a check crashes (SECRET-GUARD-AC03), and dropping the Action's copy of the secret rules (REVIEW-HARDEN-AC01).
