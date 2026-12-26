fix(AGENT-LOOP): make setup copies the pre-commit hook; Constraints describe the build

## What changed

- AGENT-LOOP-AC04 (amended 2026-12-25, review F1 `tracked-hooks-path`):
  `make setup` runs `scripts/install_hook.py`, which copies the pre-commit
  hook into the git hooks folder instead of pointing `core.hooksPath` at the
  tracked `scripts/hooks` folder. Another `core.hooksPath` already set is
  kept.
- Spec sync 2026-12-26: the Constraints describe six details the ACs leave
  open, as built (check_jobs usage and stderr, hook paths and settings,
  install_hook symlink and exit, run lock wait and key, flaky_runs across
  specs and counts, verify_rounds stay rules). No AC text changed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AGENT-LOOP-AC01 | A failed check names the failed job at the end | `plugin/cli/tests/test_agent_loop_check_jobs.py` |
| AGENT-LOOP-AC02 | The same run is never run twice at once in a worktree | `plugin/cli/tests/test_agent_loop_lock.py` |
| AGENT-LOOP-AC03 | The flaky timing test counts work, and flaky runs are listed | `plugin/cli/tests/test_agent_loop_flaky.py`, `plugin/cli/tests/test_trace.py`, `plugin/cli/tests/timing.py` |
| AGENT-LOOP-AC04 | Lint errors and copied helpers are found before verify | `plugin/cli/tests/test_agent_loop_hook.py` |
| AGENT-LOOP-AC05 | Verify runs the suite once when check already runs it | `plugin/cli/tests/test_agent_loop_spec_test.py`, `plugin/cli/tests/test_agent_loop_validate.py` |
| AGENT-LOOP-AC06 | Every failed verify round counts | `plugin/cli/tests/test_agent_loop_rounds.py`, `plugin/cli/tests/test_agent_loop_rounds_total.py` |
| AGENT-LOOP-AC07 | Another spec's change gets an Amended by line, not a re-approval | `plugin/cli/tests/test_agent_loop_drift_close.py`, `plugin/cli/tests/test_agent_loop_skills.py`, `plugin/cli/tests/test_drift_check.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 2 | 2026-12-25T08:53:17Z |
| green | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 0 | 2026-12-26T06:49:17Z |

## Review

Review: 11 findings; by severity: blocker 0, major 0, minor 9, nit 2; by lens: security 1, spec-compliance 10; open 0, fixed 11, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-agent-loop.md](changes/2026-12-26-agent-loop.md)
