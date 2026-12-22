# Change note: Review Action with a safe install, retries and cheaper prompts (REVIEW-HARDEN)

- Type: fix
- Date: 2026-12-22
- Spec: `specs/features/review-harden/spec.md`
- Commit range: ed168da3c32ddb10376c7846316854f0225dcba8..HEAD

## What changed

- REVIEW-HARDEN-AC08 (new): no secret goes to the model provider. Hunks and linked test files of a file whose name matches the CLI's secret denylist (such as `.env` or `*.pem`, also a file renamed from such a name) are left out of every request. Secret values in the spec text, the AC text, the hunks and the test files are replaced by `***` with the CLI's masking rules. The Action keeps its own copy of the denylist and masking rules (it never imports the CLI), and a test keeps both equal. `review/README.md` says what a request holds: one AC's text, its spec's changed hunks, the linked test files and the stack summary.
- REVIEW-HARDEN-AC02 (changed, no behavior change): the AC now says what the code already did. A SARIF upload is retried without re-reading the pull request first, because a new upload for the same commit and category replaces the old analysis. Creating a review and replying are still retried only after a re-read.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REVIEW-HARDEN-AC01 | unchanged | review/tests/test_review_harden.py, review/tests/test_review_secrets.py |
| REVIEW-HARDEN-AC02 | changed | review/tests/test_clients.py, review/tests/test_findings_store.py, review/tests/test_partial_runs.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC03 | unchanged | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC04 | unchanged | review/tests/support/eval_llm.py, review/tests/test_cost_noise.py, review/tests/test_review_checks.py, review/tests/test_review_harden.py, review/tests/test_review_map.py |
| REVIEW-HARDEN-AC05 | unchanged | review/tests/test_cost_noise.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC06 | unchanged | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC07 | unchanged | review/tests/test_clients.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC08 | new | review/tests/test_review_secrets.py |

## Decisions made during the work

- The owner approved AC08 as a fix after a privacy check found that the Action filtered no secret files or values before calling the model provider (2026-12-22).
- The review of the fix also masked the spec and AC text and left out files renamed from a secret name (commit b9046025).
- The owner amended AC02 in the v0.31 verify spec sync so that the AC names the SARIF retry the code already had. The AC text changed and the code did not (2026-12-22).
- No waivers and no forced moves.
- The 2026-12-21 note (`changes/2026-12-21-review-harden.md`) stays as written by the first done.

## Follow-ups

- None.
