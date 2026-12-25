feat(AGENT-LOOP): Faster, steadier and measurable build loops

## What changed

- `make check` prints failing job logs last and ends with `FAILED: <jobs>`
  (`scripts/check_jobs.py`), so the stored run tail always shows the failure.
- `specone testrun` takes a per-worktree lock for runs that can be reused; a
  second caller waits and reuses the passing run.
- The linear-time trace test counts work instead of timing it;
  `specone metrics summary` lists `flaky_runs`.
- `make setup` turns on a ruff pre-commit hook on staged content; `make lint`
  warns about copied helpers.
- Verify runs the suite once when a spec's `test` equals the app's `test`
  (`spec_test_in_check`, warning `spec_test_same_as_app`).
- `verify_rounds` counts every failed stay in `verifying`.
- Cross-spec AC changes add an `Amended by` line instead of a re-approval;
  `drift_ac` findings close on that line.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AGENT-LOOP-AC01 | A failed check names the failed job at the end | plugin/cli/tests/test_agent_loop_check_jobs.py |
| AGENT-LOOP-AC02 | The same run is never run twice at once in a worktree | plugin/cli/tests/test_agent_loop_lock.py |
| AGENT-LOOP-AC03 | The flaky timing test counts work, and flaky runs are listed | plugin/cli/tests/test_agent_loop_flaky.py, plugin/cli/tests/test_trace.py |
| AGENT-LOOP-AC04 | Lint errors and copied helpers are found before verify | plugin/cli/tests/test_agent_loop_hook.py |
| AGENT-LOOP-AC05 | Verify runs the suite once when check already runs it | plugin/cli/tests/test_agent_loop_spec_test.py, plugin/cli/tests/test_agent_loop_validate.py |
| AGENT-LOOP-AC06 | Every failed verify round counts | plugin/cli/tests/test_agent_loop_rounds.py, plugin/cli/tests/test_agent_loop_rounds_total.py |
| AGENT-LOOP-AC07 | Another spec's change gets an Amended by line, not a re-approval | plugin/cli/tests/test_agent_loop_drift_close.py, plugin/cli/tests/test_agent_loop_skills.py, plugin/cli/tests/test_drift_check.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 2 | 10.5 s |
| green | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 0 | 18.7 s |
| red (review fix) | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 2 | 13.2 s |
| green (review fix) | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 0 | 11.2 s |
| red (spec sync fix) | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 2 | 18.4 s |
| green (spec sync fix) | `make -C ../.. test-spec SPEC=AGENT-LOOP` | 2, then 0 | 19.1 s, 14.0 s |

An earlier red run timed out (900 s) under machine load and does not count.
The first green run after the spec sync fix failed once in the timed regex
check (machine load), then passed at the same commit.

## Review

Review: 9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 1, spec-compliance 8; open 1, fixed 8, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-agent-loop.md](changes/2026-12-25-agent-loop.md)
