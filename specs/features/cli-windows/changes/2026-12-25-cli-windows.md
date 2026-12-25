# Change note: specone runs and is tested on Windows and macOS (CLI-WINDOWS)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/cli-windows/spec.md`
- Commit range: 3eca7329..HEAD
- Review: no findings.

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CLI-WINDOWS-AC03. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

Gap audit (2026-12-25): the non-goal now says `review-smoke` stays Linux only, as REVIEW-SMOKE-MAC made it, and the REVIEW-SMOKE-MAC amend line in History names CLI-WINDOWS-AC03. No code change.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes CLI-WINDOWS again on that work, with an end review of this spec at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-WINDOWS-AC01 | unchanged | - |
| CLI-WINDOWS-AC02 | unchanged | plugin/cli/tests/__init__.py, plugin/cli/tests/test_remove_unused.py, review/tests/__init__.py |
| CLI-WINDOWS-AC03 | changed | plugin/cli/tests/support.py, review/tests/support/real_specone.py |
| CLI-WINDOWS-AC04 | unchanged | - |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
