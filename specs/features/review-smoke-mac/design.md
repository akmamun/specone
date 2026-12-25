# Design: The review smoke job runs on Linux only (REVIEW-SMOKE-MAC)

## Host plan

None.

## Approach

Drop the `strategy`/`matrix` of `review-smoke` in `ci.yml` and set `runs-on: ubuntu-latest`. Keep `if:`, steps and `timeout-minutes: 15` as they are. Rewrite the comment above the job and the README paragraph (AC02). Tests read ci.yml as plain text with the existing helpers, with no YAML library.
- Rejected: move the macOS leg to push/dispatch (the Action refuses events with no pull request, per the spec).
- Rejected: add `review-smoke` asserts to an existing CI test file (one file per spec, as for CI-QUEUE-LINUX).
- Risk: the composite action is no longer run end to end on macOS (the spec accepts this).

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | review-smoke: Linux only; new comment | AC01, AC02 |
| review/README.md | review-smoke paragraph (line 247) | AC02 |
| plugin/cli/tests/test_review_smoke_mac.py | New: tests | AC01, AC02 |
| plugin/cli/tests/test_smoke_docs.py | rename test at :306 to `..._on_linux`, fix comment | AC01 |
| specs/features/smoke-docs/spec.md | History: Amended by REVIEW-SMOKE-MAC | AC01 |
| specs/features/cli-windows/spec.md | History: Amended by REVIEW-SMOKE-MAC (line 106 text) | AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (unittest, re, pathlib) | >=3.11 | stack.md |
| GitHub Actions `runs-on`, `if:` syntax | n/a (no change in the syntax used) | code in .github/workflows/ci.yml |

## New dependencies

None.

## Tasks

### Phase 1: tests
- [x] 1.1 Write failing tests for AC01: runs-on ubuntu-latest, no strategy/matrix, no `macos` (any case) outside comments, `if:` exact, checkout fetch-depth 0, ./review with mode analyze + fail-on never, output-check step present, timeout 15 (covers: REVIEW-SMOKE-MAC-AC01; reuse: job_block/steps (plugin/cli/tests/test_ci_tool_check.py:17, :37), field (plugin/cli/tests/test_ci_speed.py:80), ci_text (plugin/cli/tests/test_ci_fast.py:24))
- [x] 1.2 Write failing tests for AC02: comment block right above `review-smoke:` and the README paragraph each say Linux, pull requests, SPECONE_REVIEW_SMOKE true, macOS in os-tests on push to main and the manual run; the comment names REVIEW-SMOKE-MAC and ACTION-IO-AC01 and says why there is no macOS leg; banned phrases absent (covers: REVIEW-SMOKE-MAC-AC02; reuse: norm (plugin/cli/tests/test_ci_queue_linux.py:39); new pattern: small `job_comment` helper, since no helper reads the comment above a job)
- [x] 1.3 Write failing tests for AC01 by renaming `test_SMOKE_DOCS_AC01_check_fails_the_job_on_both_systems` (plugin/cli/tests/test_smoke_docs.py:306) to say Linux; same checks (covers: REVIEW-SMOKE-MAC-AC01; reuse: same test body)

### Phase 2: change
- [x] 2.1 Edit `review-smoke` in ci.yml (lines 174-181): remove strategy/matrix, set runs-on ubuntu-latest (covers: REVIEW-SMOKE-MAC-AC01; reuse: Linux-only job shape of `mass` (.github/workflows/ci.yml:150))
- [x] 2.2 Rewrite ci.yml comment (lines 170-173) and review/README.md:247-249 (covers: REVIEW-SMOKE-MAC-AC02; reuse: existing comment wording)
- [x] 2.3 Add `Amended by REVIEW-SMOKE-MAC` History lines to smoke-docs and cli-windows specs, with no AC text change (covers: REVIEW-SMOKE-MAC-AC01; reuse: History line form at specs/features/cli-windows/spec.md:135)
