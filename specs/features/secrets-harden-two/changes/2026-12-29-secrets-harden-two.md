# Change note: Close the secret-masking, Windows path and git config gaps (SECRETS-HARDEN-TWO)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/secrets-harden-two/spec.md`
- Commit range: a156a05a..track/v034-pr165 (merge base with main; the branch also holds the rest of v0.34)
- Review: 22 findings; by severity: blocker 0, major 3, minor 13, nit 6; by lens: security 9, spec-compliance 13; open 1, fixed 21, waived 0.

## What changed

This note covers the change after PR #165 was merged. The first note is `2026-12-28-secrets-harden-two.md`.

- SECRETS-HARDEN-TWO-AC03: the BEGIN line of a private key stays and everything after it is masked, also for a cut-off key. The 8-character minimum is gone (SECRET-MASK-AC01).
- SECRETS-HARDEN-TWO-AC04: the guard allows `process.env.` at the end of a sentence, and still refuses a secret file named after a code name and a colon.
- SECRETS-HARDEN-TWO-AC05: when specone reads a repository with git, it starts no file monitor, filter, hook or signature program that the repository's own git config names. Your own filters and the standard Git LFS commands still run. `git switch` and `git worktree add` run as if typed by hand.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECRETS-HARDEN-TWO-AC01 | unchanged | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC02 | unchanged | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC03 | changed | `plugin/cli/tests/test_secrets_harden_two.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC04 | unchanged | `plugin/cli/tests/test_secrets_harden_two.py`, `plugin/cli/tests/test_guard_shell.py`, `review/tests/test_review_secrets.py` |
| SECRETS-HARDEN-TWO-AC05 | changed | `plugin/cli/tests/test_secrets_harden_two.py` |

## Decisions made during the work

- The owner chose the small version of AC05. It covers reads only. Known gaps, listed in `docs/security.md`: a submodule's own config, partial clones, the checkouts the user asks for, push and `gh`.
- The amended code and tests were written before the approval, so the first red run passed and does not count. The move to review was marked no behavior change. The same tests, run once by hand against the old `secrets.py`, gave 26 failures.
- Three review fix rounds, each with a recorded red and green run. They fixed two majors: the guard exempted a file named after a code name and a colon, and before Git 2.26 an `lfs.extension.` program could start through the user's own Git LFS filter.
- No git runs when `GIT_CONFIG` is set, or when the repository sets a filter's `process` next to only a `clean` of the user. Both fall under AC05's "cannot read, or cannot turn a filter off".
- Verify: one full `make check` in a clean checkout. Waivers: none. Forced moves: none.

## Follow-ups

- F22 (minor, open): with an `lfs.extension.` program in the repository, a user filter that is not named `lfs` and runs Git LFS as `git -c ... lfs` or through a wrapper script stays on.
