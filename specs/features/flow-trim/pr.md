feat(FLOW-TRIM): Fewer steps from setup to a shipped PR

## What changed

- Refused owner commands show the error, `refused (exit <N>)` and one `Next:` line (`specone owner --exit-zero`; JSON adds `exit_code`).
- `specone init` gives the `git add ...` line for its files (`commit` in `--json`); the init skill shows it and commits nothing.
- The owner approves once: no separate "Approve?" question on the self route.
- Verify skips a test command already proven at HEAD (`--skip-proven`, now also without `check`) and skips the spec sync when the end review is current, from the merge base and has no open spec-compliance finding.
- Done commits while the spec is `verifying`, then moves it to `done` and amends the state files in; a failed commit keeps it in `verifying`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FLOW-TRIM-AC01 | A refused owner command is shown cleanly | `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_owner_commands_skills.py` |
| FLOW-TRIM-AC02 | Setup gives the commit command | `plugin/cli/tests/test_flow_trim.py` |
| FLOW-TRIM-AC03 | The owner approves once | `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_spec.py`, `plugin/cli/tests/test_skill_spec_review.py` |
| FLOW-TRIM-AC04 | Verify reuses a proven test run | `plugin/cli/tests/test_flow_trim.py` |
| FLOW-TRIM-AC05 | Verify reuses the end review | `plugin/cli/tests/test_flow_trim.py` |
| FLOW-TRIM-AC06 | Done commits before it moves | `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_skill_done.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T08:22:31Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T08:32:18Z |

## Review

- By severity: major 1
- By lens: spec-compliance 1
- Open 0, fixed 1, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-flow-trim.md](changes/2026-12-22-flow-trim.md)
