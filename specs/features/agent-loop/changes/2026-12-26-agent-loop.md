# Change note: Faster, steadier and measurable build loops (AGENT-LOOP)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/agent-loop/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 11 findings; by severity: blocker 0, major 0, minor 9, nit 2; by lens: security 1, spec-compliance 10; open 0, fixed 11, waived 0.

## What changed

- AGENT-LOOP-AC04 (amended 2026-12-25, review F1 `tracked-hooks-path`):
  `make setup` no longer points `core.hooksPath` at the tracked
  `scripts/hooks` folder. It runs `scripts/install_hook.py`, which copies the
  pre-commit hook into the git hooks folder, so a checked-out change to the
  hook does not run on the next commit by itself (rerun `make setup` after a
  hook change). Another `core.hooksPath` that is already set is kept.
- Spec sync 2026-12-26: the spec's Constraints now describe six details the
  ACs leave open, as built: `check_jobs.py` usage errors and stderr, the
  hook's file filter and lint settings, `install_hook.py` symlink handling
  and exit code, the run lock's wait line and key, `flaky_runs` across specs
  and its counts, and the stay rules of `verify_rounds`. No AC text changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AGENT-LOOP-AC01 | unchanged | plugin/cli/tests/test_agent_loop_check_jobs.py |
| AGENT-LOOP-AC02 | unchanged | plugin/cli/tests/test_agent_loop_lock.py |
| AGENT-LOOP-AC03 | unchanged | plugin/cli/tests/test_agent_loop_flaky.py, plugin/cli/tests/test_trace.py, plugin/cli/tests/timing.py |
| AGENT-LOOP-AC04 | changed | plugin/cli/tests/test_agent_loop_hook.py |
| AGENT-LOOP-AC05 | unchanged | plugin/cli/tests/test_agent_loop_spec_test.py, plugin/cli/tests/test_agent_loop_validate.py |
| AGENT-LOOP-AC06 | unchanged | plugin/cli/tests/test_agent_loop_rounds.py, plugin/cli/tests/test_agent_loop_rounds_total.py |
| AGENT-LOOP-AC07 | unchanged | plugin/cli/tests/test_agent_loop_drift_close.py, plugin/cli/tests/test_agent_loop_skills.py, plugin/cli/tests/test_drift_check.py |

## Decisions made during the work

- Owner choice at the 2026-12-26 spec sync: change the spec (Constraints and
  one History line) to describe the code; no AC line changed.
- No waivers.
- No forced moves.

## Follow-ups

- The first verify `check` run under machine load hit the 900 s testrun
  timeout while waiting for a test slot; the next run (`--timeout 3600`)
  passed at the same commit.
- Under a load near 70 on 10 CPUs, the timed regex check
  (`test_AGENT_LOOP_AC03_word_regexes_linear_time`) failed one verify run of
  the spec's `test` (ratio 9.4 against 8) and passed on the next run at the
  same commit; `flaky_runs` lists such a pair, as AC03 intends.
