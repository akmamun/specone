# Change note: Faster, steadier and measurable build loops (AGENT-LOOP)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/agent-loop/spec.md`
- Commit range: 0b061d23..HEAD
- Review: 9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 1, spec-compliance 8; open 1, fixed 8, waived 0.

## What changed

- `make check` now runs its four jobs through `scripts/check_jobs.py`. Passing
  job logs print first, failing logs last, then one `FAILED: <jobs>` line, so
  the 4000-character tail that `specone testrun` stores always shows the
  failed job. A missing ruff, mypy or coverage stops it before any job starts
  (`missing <tool>: run make setup`, exit 2).
- `specone testrun --phase verify --skip-proven`, and a green run that reuses
  proof, take a per-worktree OS lock on a clean tree. A second caller of the
  same run waits (`waiting for the same run in another process`), then
  reuses the first caller's passing run instead of running it again.
- The linear-time trace test counts Python line events instead of timing
  them, so machine load cannot fail it. Only a small regex check stays timed.
  `specone metrics summary` lists `flaky_runs`: commands that failed and then
  passed at the same commit, across the summarized specs, plus a
  `flaky: <n> commands` text line.
- `make setup` turns on a pre-commit hook (`scripts/hooks/pre-commit`) that
  runs ruff check and ruff format --check on the staged content of staged
  Python files. Skip it once with `git commit --no-verify`. `make lint` also
  warns about copied helpers (`scripts/dup_check.py`, never a gate).
- When the app sets `check` and a spec's front matter `test` equals the app's
  `test`, `specone context` says `spec_test_in_check: true`, verify runs only
  `check`, and the done gate needs no separate run of that test.
  `specone validate` warns `spec_test_same_as_app` for such a spec before it
  is built.
- `verify_rounds` and `verify_rounds_total` count each stay in `verifying`
  with a failed or timed-out verify run (or a `verify failed:` move) once, so
  the stop rule after 3 failed rounds now sees every failed round.
- When one spec changes how another spec's approved AC works, the skills add
  an `Amended by` History line to the other spec instead of rewriting its AC
  and sending it back for approval. A `drift_ac` review finding also closes
  on that line.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AGENT-LOOP-AC01 | new | plugin/cli/tests/test_agent_loop_check_jobs.py |
| AGENT-LOOP-AC02 | new | plugin/cli/tests/test_agent_loop_lock.py |
| AGENT-LOOP-AC03 | new | plugin/cli/tests/test_agent_loop_flaky.py, plugin/cli/tests/test_trace.py |
| AGENT-LOOP-AC04 | new | plugin/cli/tests/test_agent_loop_hook.py |
| AGENT-LOOP-AC05 | new | plugin/cli/tests/test_agent_loop_spec_test.py, plugin/cli/tests/test_agent_loop_validate.py |
| AGENT-LOOP-AC06 | new | plugin/cli/tests/test_agent_loop_rounds.py, plugin/cli/tests/test_agent_loop_rounds_total.py |
| AGENT-LOOP-AC07 | new | plugin/cli/tests/test_agent_loop_drift_close.py, plugin/cli/tests/test_agent_loop_skills.py, plugin/cli/tests/test_drift_check.py |

Measured during the build:

- AC01: with a failing lint job and every job printing more than 4000
  characters, the last 4000 characters hold the failing log and the `FAILED`
  line (before: 30 of 52 failed `check` runs kept no failing log).
- AC02: two verify calls started at once ran the command once (one line in
  the output file) and both specs got a passing verify run.
- AC03: the counted trace test gives the same ratio on every run and needs no
  retry. The timed regex check failed once under machine load during this
  build (ratio 9.5 against a limit of 8) and passed on the next run at the
  same commit; `flaky_runs` now lists exactly such a pair.
- AC04: `scripts/dup_check.py` finds one pair on this repository
  (`_glob_ends`, CLI and review package), as the spec's trial did.
- AC05: a spec whose `test` equals the app's `test` now needs one full suite
  run at verify instead of two.
- AC06: `verify_rounds_total` for this spec is 0 (no failed verify round).

## Decisions made during the work

- Owner decision 2026-12-25 (v0.33 plan) applied to four review `drift_ac`
  findings (answer "amend"): FINDINGS-CLOSE-AC01, DONE-LEAN-AC02,
  CLI-WORKFLOW-AC03 and METRICS-BASELINE-AC03 got `Amended by AGENT-LOOP`
  History lines, beside the four the spec names (TRACE-TIMING-AC01,
  VERIFY-CHECK-AC02 and AC03, CLI-STATE-AC06, DRIFT-CHECK-AC03). No AC text
  changed.
- Spec sync: `flaky_runs` pairs a failed run with a later passing run across
  the summarized specs (by `started_at`), as AC03's "over the specs it
  summarizes" says, not only inside one spec.
- Three existing test files dropped an AGENT-LOOP AC ID from a comment
  (test_test_fast.py, test_context.py, test_skill_verify.py) so they stay out
  of this spec's own test run. test_test_fast runs `make test-spec`, which
  inherits `SPEC=` through MAKEFLAGS and restarted the whole spec set from
  inside itself.

## Follow-ups

- Open nit F1 (security): `make setup` points `core.hooksPath` at the tracked
  `scripts/hooks` folder, so checked-out hook code runs on commit.
- test_test_fast's `make test-spec` tests should clear MAKEFLAGS and
  MAKELEVEL in the environment they pass to make.
- `specone map --fill` could not run (it looks for branch `feat/agent-loop`;
  this build ran on `build/v033-loop`), so `plugin/cli/src/specone/project.py`
  is not in the spec's `code:` list.
