# Patterns (action): REVIEW-HARDEN

## How we resend a GitHub write that must not land twice

- Use: `review/src/specone_review/run.py:1125` (the SARIF upload; also `create` and `reply_once` in `publish.send`)
- Helper: `resend` in `review/src/specone_review/publish.py` (after a server error or no reply it waits 2, 4 or 8 seconds, re-reads the pull request and sends again only when the write is not there; idempotent GET, PUT, PATCH, GraphQL and git object calls are retried inside `HttpGitHub` instead)
- Paths: `review/src/specone_review/publish.py`, `review/src/specone_review/run.py`

<!-- source: review/src/specone_review/publish.py:531, updated: 2026-12-21 -->

## How we end the GitHub phase on a call that keeps failing

- Use: `review/src/specone_review/run.py:1047` (a failed read before publishing; also `review/src/specone_review/run.py:1127`, the SARIF upload)
- Helper: `github_stop` in `review/src/specone_review/publish.py` (a rate limit gives `github_rate_limit`, a server error or no reply gives `github_error` naming the call and status; both fail closed and stop later writes)
- Paths: `review/src/specone_review/publish.py`, `review/src/specone_review/run.py`

<!-- source: review/src/specone_review/publish.py:516, updated: 2026-12-21 -->

## How we keep secrets out of a model request

- Use: `review/src/specone_review/prompts.py:145` (`hunk_ids` drops hunks of secret-named files, also files renamed from one; `review/src/specone_review/prompts.py:79` drops secret-named test files and masks the rest)
- Helper: `is_secret` and `mask_secret_values` in `review/src/specone_review/secrets.py` (the Action's copy of the CLI's denylist and masking rules, since the Action never imports the CLI; `review/tests/test_review_secrets.py` keeps `DENYLIST` and the masking equal to `specone.secrets`; every text that goes to the model provider passes through them)
- Paths: `review/src/specone_review/secrets.py`, `review/src/specone_review/prompts.py`
<!-- source: review/src/specone_review/secrets.py:87, updated: 2026-12-22 -->
