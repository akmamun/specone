fix(CLI-WORKFLOW): testrun timeout counts real time and stops the whole run

## What changed

Fix of CLI-WORKFLOW-AC10: `specone testrun --timeout` now counts real time, including time the computer sleeps (macOS `CLOCK_MONOTONIC`, Linux `CLOCK_BOOTTIME`), and `duration_s` is real elapsed time. At the timeout it stops the whole run: the process group, every process below the run, and every process that carries the run's environment mark even after its parent exited or it moved to its own session (Windows: `taskkill /T`). The kill sweeps share a 4 s budget, so a timed-out run returns within the timeout plus less than 10 s.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-WORKFLOW-AC01 | Create a spec | plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC02 | Choose the lane | plugin/cli/tests/test_plugin_files.py, plugin/cli/tests/test_skill_build.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC03 | Plan and done guards | plugin/cli/tests/test_context.py, plugin/cli/tests/test_findings.py, plugin/cli/tests/test_minors_cleanup.py, plugin/cli/tests/test_review_reuse.py, plugin/cli/tests/test_run_hash.py, plugin/cli/tests/test_skill_done.py, plugin/cli/tests/test_verify_once.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC04 | Record a test run | plugin/cli/tests/test_hardening.py, plugin/cli/tests/test_skill_implement.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC05 | Red before green | plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC06 | Status | plugin/cli/tests/test_validate.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC07 | Size check in the lane result | plugin/cli/tests/test_skill_spec.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC08 | Quick-lane check with the changed files | plugin/cli/tests/test_skill_build.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC09 | The spec's branch | plugin/cli/tests/test_branch.py, plugin/cli/tests/test_fix_batch_four.py, plugin/cli/tests/test_skill_implement.py, plugin/cli/tests/test_workflow.py |
| CLI-WORKFLOW-AC10 | The timeout stops the whole run in real time | plugin/cli/tests/test_testrun_timeout.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CLI-WORKFLOW` | 2 | 2026-12-25T08:57:42Z |
| green | `make -C ../.. test-spec SPEC=CLI-WORKFLOW` | 0 | 2026-12-25T09:02:22Z |

## Review

Review: 5 findings; by severity: blocker 0, major 0, minor 5, nit 0; by lens: security 1, spec-compliance 4; open 3, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-cli-workflow.md](changes/2026-12-25-cli-workflow.md)
