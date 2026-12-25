# Change note: CLI hardening from the v0.21.0 audit (CLI-HARDENING)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/cli-hardening/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: security 1, spec-compliance 3; open 3, fixed 1, waived 0.

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CLI-HARDENING-AC09. CLI-HARDENING-AC09 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes CLI-HARDENING again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-HARDENING-AC01 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC02 | unchanged | plugin/cli/tests/test_cli_hardening.py, plugin/cli/tests/test_hardening.py, plugin/cli/tests/test_skill_review.py |
| CLI-HARDENING-AC03 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC04 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC05 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC06 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC07 | unchanged | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC08 | unchanged | plugin/cli/tests/test_clean_run.py, plugin/cli/tests/test_cli_hardening.py, plugin/cli/tests/test_skill_verify.py, plugin/cli/tests/test_workflow.py |
| CLI-HARDENING-AC09 | changed | plugin/cli/tests/test_ci_hygiene.py |
| CLI-HARDENING-AC10 | unchanged | plugin/cli/tests/git_support.py, plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC11 | unchanged | plugin/cli/tests/test_cli_hardening.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-
