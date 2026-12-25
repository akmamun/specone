# Change note: Workflow commands: new, lane, testrun, guards, status (CLI-WORKFLOW)

- Type: fix
- Date: 2026-12-25
- Spec: `specs/features/cli-workflow/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 5 findings; by severity: blocker 0, major 0, minor 5, nit 0; by lens: security 1, spec-compliance 4; open 3, fixed 2, waived 0.

## What changed

Fix of CLI-WORKFLOW-AC10: `specone testrun --timeout` now counts real time, including time the computer sleeps (macOS `CLOCK_MONOTONIC`, Linux `CLOCK_BOOTTIME`), and `duration_s` is real elapsed time. At the timeout it stops the whole run: the process group, every process below the run, and every process that carries the run's environment mark even after its parent exited or it moved to its own session (Windows: `taskkill /T`). The kill sweeps share a 4 s budget, so a timed-out run returns within the timeout plus less than 10 s.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-WORKFLOW-AC01 | unchanged | plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC02 | unchanged | plugin/cli/tests/test_plugin_files.py, plugin/cli/tests/test_skill_build.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC03 | unchanged | plugin/cli/tests/test_context.py, plugin/cli/tests/test_findings.py, plugin/cli/tests/test_minors_cleanup.py, plugin/cli/tests/test_review_reuse.py, plugin/cli/tests/test_run_hash.py, plugin/cli/tests/test_skill_done.py, plugin/cli/tests/test_verify_once.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC04 | unchanged | plugin/cli/tests/test_hardening.py, plugin/cli/tests/test_skill_implement.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC05 | unchanged | plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC06 | unchanged | plugin/cli/tests/test_validate.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC07 | unchanged | plugin/cli/tests/test_skill_spec.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC08 | unchanged | plugin/cli/tests/test_skill_build.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC09 | unchanged | plugin/cli/tests/test_branch.py, plugin/cli/tests/test_fix_batch_four.py, plugin/cli/tests/test_skill_implement.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC10 | changed | plugin/cli/tests/test_testrun_timeout.py |

## Decisions made during the work

- Owner approval of the AC10 amendment (2026-12-25).
- Open minor findings F3 (env mark not named by an AC), F4 (PID reuse between `ps` and kill) and F5 (kill budget may end sweeps under heavy load) stay open; minors do not block done.
- Waivers: none. Forced moves: none for this change.

## Follow-ups

- None.
