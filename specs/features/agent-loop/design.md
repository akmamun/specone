# Design: Faster, steadier and measurable build loops (AGENT-LOOP)

## Host plan

None.

## Approach

Each change goes into an existing seam, with the standard library only.
AC01: the Makefile `check` target calls a new `scripts/check_jobs.py`, which
runs the jobs at once and prints passing logs first, failing logs last, then
`FAILED:`. AC02: `run_testrun` gets one self-contained helper that takes
`state.locked` on `<git dir>/specone/runs/<sha>` (a non-blocking try first;
when busy it prints the stderr line and waits), runs the reuse check again,
and holds the lock through the `update_state` append; E2E-FIXES' input
checks are not touched. AC03: a counting timer in tests/timing.py, a
regex-only timed test and `flaky_runs` in `project_summary`. AC04:
`scripts/hooks/pre-commit`, the `setup` and `lint` lines and
`scripts/dup_check.py`. AC05: one `spec_test_in_check` helper in project.py
(validate.py cannot import workflow.py), used by context, validate and
`_check_problems`. AC06: per-stay counting in state.py, shared by
`verify_rounds` and `verify_rounds_total`. AC07: skill text, plus one close
rule in `findings._keep_open` that reads `spec.amend_lines`.

Rejected: a longer OUTPUT_TAIL_CHARS (tokens on every read); lock files with
PIDs (stale files); a retry for the flaky test; the pre-commit framework (a
new dependency). Risk: `ruff format --check -` reading stdin; the AC04 test
proves it.

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/check_jobs.py | New: parallel jobs, ordered logs, FAILED line, tool check (exit 2) | AGENT-LOOP-AC01 |
| Makefile | `check` calls check_jobs.py; `setup` runs install_hook.py (fix: was core.hooksPath); `lint` runs dup_check.py | AGENT-LOOP-AC01, AGENT-LOOP-AC04 |
| scripts/hooks/pre-commit | New: ruff check and ruff format --check on staged .py content | AGENT-LOOP-AC04 |
| scripts/install_hook.py | New (fix F1): copy the hook into `git rev-parse --git-path hooks`, unset an old `core.hooksPath=scripts/hooks`, keep another hooksPath or a foreign hook | AGENT-LOOP-AC04 |
| scripts/dup_check.py | New: ast duplicate-body warning, always exit 0 | AGENT-LOOP-AC04 |
| CONTRIBUTING.md | Setup section: the hook, `make setup` again after a hook change, and `--no-verify` | AGENT-LOOP-AC04 |
| plugin/cli/src/specone/workflow.py | Run lock and re-check in run_testrun; `_check_problems` skips the spec test when it is in check | AGENT-LOOP-AC02, AGENT-LOOP-AC05 |
| plugin/cli/src/specone/project.py | `spec_test_in_check(project, spec)` | AGENT-LOOP-AC05 |
| plugin/cli/src/specone/context.py | app object adds `spec_test_in_check` | AGENT-LOOP-AC05 |
| plugin/cli/src/specone/validate.py | `spec_test_same_as_app` warning | AGENT-LOOP-AC05 |
| plugin/cli/src/specone/state.py | Per-stay failed verify rounds; `verify_rounds` uses them | AGENT-LOOP-AC06 |
| plugin/cli/src/specone/metrics.py | `verify_rounds_total` per stay; `flaky_runs` and its text line | AGENT-LOOP-AC03, AGENT-LOOP-AC06 |
| plugin/cli/src/specone/findings.py | drift_ac closes on an `Amended by <this spec>` line naming the AC | AGENT-LOOP-AC07 |
| plugin/cli/tests/timing.py | Counting timer for settrace line events | AGENT-LOOP-AC03 |
| plugin/skills/verify/SKILL.md | Step 1: no spec test run when `app.spec_test_in_check` | AGENT-LOOP-AC05 |
| plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md | Copy | AGENT-LOOP-AC05 |
| plugin/skills/verify/failures.md | Step 2: per-stay round rule | AGENT-LOOP-AC06 |
| plugin/cli/src/specone/templates/skills/specone-verify/failures.md | Copy | AGENT-LOOP-AC06 |
| plugin/skills/spec/new-spec.md | Amended by step for another spec's AC | AGENT-LOOP-AC07 |
| plugin/cli/src/specone/templates/skills/specone-spec/new-spec.md | Copy | AGENT-LOOP-AC07 |
| plugin/skills/spec/reopen.md | Step 3: Amended by line, no rewrite of another spec | AGENT-LOOP-AC07 |
| plugin/cli/src/specone/templates/skills/specone-spec/reopen.md | Copy | AGENT-LOOP-AC07 |
| plugin/skills/review/findings.md | drift_ac "amend" answer writes an Amended by line | AGENT-LOOP-AC07 |
| plugin/cli/src/specone/templates/skills/specone-review/findings.md | Copy | AGENT-LOOP-AC07 |
| docs/cli-json.md | `app.spec_test_in_check`, `spec_test_same_as_app`, verify_rounds rule, `flaky_runs` | AGENT-LOOP-AC03, AGENT-LOOP-AC05, AGENT-LOOP-AC06 |
| docs/schemas/context-1.schema.json | `app.spec_test_in_check` | AGENT-LOOP-AC05 |
| docs/schemas/metrics-summary-1.schema.json | `flaky_runs` | AGENT-LOOP-AC03 |
| docs/schemas/state-1.schema.json | `verify_rounds` description | AGENT-LOOP-AC06 |
| specs/features/trace-timing/spec.md | Amended by AGENT-LOOP History line | AGENT-LOOP-AC03 |
| specs/features/verify-check/spec.md | Amended by AGENT-LOOP History line | AGENT-LOOP-AC05 |
| specs/features/cli-state/spec.md | Amended by AGENT-LOOP History line | AGENT-LOOP-AC06 |
| specs/features/drift-check/spec.md | Amended by AGENT-LOOP History line | AGENT-LOOP-AC07 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| fcntl / msvcrt via state.locked | Python >=3.11 | code in plugin/cli/src/specone/state.py:705 |
| sys.settrace line events | Python >=3.11 | stack.md (standard library) |
| ast.parse / ast.dump | Python >=3.11 | https://docs.python.org/3.11/library/ast.html#ast.dump |
| subprocess, threading | Python >=3.11 | stack.md (standard library) |
| ruff `--stdin-filename`, `-` | 0.17.6 | requirements-dev.txt:10; the AC04 test runs it |
| git rev-parse --git-dir, git show :<file>, git config core.hooksPath | system git | plugin/cli/src/specone/secrets.py (git_text) |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for check_jobs.py with fake jobs and a fake BIN (covers: AGENT-LOOP-AC01)
- [x] 1.2 Write failing tests for the run lock: two concurrent testruns, late reuse after release (covers: AGENT-LOOP-AC02)
- [x] 1.3.1 Write failing tests for the counted linear-time test and the regex timed test (covers: AGENT-LOOP-AC03)
- [x] 1.3.2 Write failing tests for flaky_runs in metrics summary (covers: AGENT-LOOP-AC03)
- [x] 1.4 Write failing tests for the hook in a temp repo and dup_check (covers: AGENT-LOOP-AC04)
- [x] 1.5.1 Write failing tests for spec_test_in_check in context and the done gate (covers: AGENT-LOOP-AC05)
- [x] 1.5.2 Write failing tests for the spec_test_same_as_app validate warning (covers: AGENT-LOOP-AC05)
- [x] 1.6.1 Write failing tests for per-stay verify_rounds (covers: AGENT-LOOP-AC06)
- [x] 1.6.2 Write failing tests for per-stay verify_rounds_total and the docs (covers: AGENT-LOOP-AC06)
- [x] 1.7.1 Write failing tests for the skill texts (covers: AGENT-LOOP-AC07)
- [x] 1.7.2 Write failing tests for the drift_ac Amended by close rule (covers: AGENT-LOOP-AC07)
- [x] 1.8 Write failing tests for install_hook.py on a temp repo: copy, later edit not picked up, old hooksPath unset, other hooksPath and foreign hook kept, CONTRIBUTING line (covers: AGENT-LOOP-AC04)
- [x] 2.1 scripts/check_jobs.py and the Makefile `check` line (covers: AGENT-LOOP-AC01; new pattern: make shell cannot order logs by result)
- [x] 2.2 Run lock and re-check in run_testrun, held until the record is appended (covers: AGENT-LOOP-AC02; reuse: locked (plugin/cli/src/specone/state.py:705), _shared_proof (plugin/cli/src/specone/workflow.py:2735))
- [x] 2.3 Counting timer, trace test rewrite, regex timed test; flaky_runs in project_summary, schema and docs (covers: AGENT-LOOP-AC03; reuse: size_ratios (plugin/cli/tests/timing.py:72), project_summary (plugin/cli/src/specone/metrics.py:600))
- [x] 2.4 Pre-commit hook, Makefile setup and lint lines, dup_check.py, CONTRIBUTING (covers: AGENT-LOOP-AC04; new pattern: no hook or AST check exists)
- [x] 2.5 spec_test_in_check in project.py; context, _check_problems, validate warning, verify skill, cli-json, context schema (covers: AGENT-LOOP-AC05; reuse: spec_test (plugin/cli/src/specone/project.py:206), _check_problems (plugin/cli/src/specone/workflow.py:931))
- [x] 2.6 Per-stay verify rounds in state.py and metrics.py; failures.md, cli-json, state schema (covers: AGENT-LOOP-AC06; reuse: asked_at (plugin/cli/src/specone/state.py:1025), is_verify_failure (plugin/cli/src/specone/state.py:1009))
- [x] 2.7 Amended by close rule in _keep_open; new-spec.md, reopen.md, review findings.md and copies; Amended by lines in four specs (covers: AGENT-LOOP-AC03, AGENT-LOOP-AC05, AGENT-LOOP-AC06, AGENT-LOOP-AC07; reuse: _keep_open (plugin/cli/src/specone/findings.py:1660), amend_lines (plugin/cli/src/specone/spec.py:434))
- [ ] 2.8 scripts/install_hook.py, Makefile `setup` line, hook docstring, CONTRIBUTING (covers: AGENT-LOOP-AC04; fix F1 tracked-hooks-path; new pattern: none, replaces the hooksPath step)
