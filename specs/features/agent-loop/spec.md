---
id: AGENT-LOOP
title: Faster, steadier and measurable build loops
status: active
owner: akmamun
app: cli
code: [Makefile, scripts/check_jobs.py, scripts/hooks/pre-commit, scripts/install_hook.py, scripts/dup_check.py, CONTRIBUTING.md, plugin/cli/src/specone/workflow.py, plugin/cli/src/specone/state.py, plugin/cli/src/specone/metrics.py, plugin/cli/src/specone/context.py, plugin/cli/src/specone/validate.py, plugin/cli/src/specone/findings.py, plugin/cli/tests/timing.py, plugin/skills/verify/SKILL.md, plugin/skills/verify/failures.md, plugin/skills/spec/new-spec.md, plugin/skills/spec/reopen.md, plugin/skills/review/findings.md, plugin/cli/src/specone/templates/skills/, docs/cli-json.md, docs/schemas/context-1.schema.json, docs/schemas/metrics-summary-1.schema.json, docs/schemas/state-1.schema.json, plugin/cli/src/specone/project.py, plugin/cli/src/specone/templates/skill-releases.json, specs/features/cli-state/spec.md, specs/features/cli-workflow/spec.md, specs/features/done-lean/spec.md, specs/features/drift-check/spec.md, specs/features/findings-close/spec.md, specs/features/metrics-baseline/spec.md, specs/features/trace-timing/spec.md, specs/features/verify-check/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=AGENT-LOOP
depends_on: [VERIFY-CHECK, VERIFY-ONCE, TRACE-TIMING, CLI-STATE, CLI-METRICS, AMENDED-BY, DRIFT-CHECK]
last_reviewed: 2026-12-26
---

# Faster, steadier and measurable build loops

## Purpose

A build of one spec loops through test runs, verify, review and approval.
An audit of this repository's own build records (225 `state.json`, their
`metrics.json` and `review.sarif` files, and 200 CI runs) shows where the
loops lose time or repeat work for no gain. Numbers below were re-counted
on 2026-12-25 from the spec state files on branch `docs/v033-proposals`:

- **Hidden failures.** `make check` runs lint, typecheck, coverage and
  validate-specs at once, then prints their logs in a fixed order
  (Makefile `check`). The CLI stores only the last 4000 characters of a run
  (`OUTPUT_TAIL_CHARS`, workflow.py). Of 52 failed `check` verify runs, 30
  keep no line of the lint, typecheck or coverage log: the job that failed
  is cut off, and the agent runs the check again to find it.
- **The same run several times at once.** 74 test runs started while an
  identical run (same commit, command and folder, clean tree) was still
  going: 6.3 hours of machine time. 11 of the 16 runs that hit the 900 s
  timeout ran with 4 or more runs at once.
- **One flaky test.** `test_CLI_TRACE_AC02_long_line_linear_time` measures
  wall-clock time ratios; it failed 17 times in the runs of 12 specs,
  always for a load reason, never for a real slowdown.
- **Lint found late.** Lint or format errors surface only at verify (5
  failed verify runs keep a ruff message in their tail; more are cut off).
- **A test run that adds nothing.** 58 specs set the front matter `test` to
  the app's `test` (`make -C ../.. test`). When the app sets `check`, verify
  runs the whole test suite a second time after `check` already ran it.
- **A loop count that misses loops.** `verify_rounds` counts only
  `verifying -> implementing` moves whose note starts `verify failed:`
  (state.py `is_verify_failure`). 60 specs went back from verifying, 6 are
  counted; 57 verify runs failed. The CLI's stop rule after repeated verify
  rounds almost never fires.
- **Copied helpers.** Up to 9 of 46 major or blocker review findings name a
  duplicated or re-implemented helper. A trial of the AC04 check on
  2026-12-25 finds 1 pair today (`_glob_ends` in the CLI and the review
  package, two separate packages).
- **Re-approval for a line of history.** When one spec changes how another
  spec's approved AC works, the skills edit the other spec's AC text and
  send it back for approval (reopen step 3, the `drift_ac` "amend" choice).
  207 reopens and 219 approvals beyond each spec's first are in the state
  files. docs/spec-format.md ("History") already defines the lighter form:
  the AC text stays and the older spec gets an `Amended by` line, which
  AMENDED-BY reads. Owner decision 2026-12-25 (v0.33 plan): cross-spec
  changes become `Amended by` lines, not AC rewrites.

This spec makes each of these loops shorter or visible, with standard
practice and the standard library only.

## Expected outcome

| Measure | Before (2026-12-25) | After |
|---|---|---|
| Failed `check` runs whose stored tail keeps no lint, typecheck or coverage log | 30 of 52 | 0 (failing logs last, then `FAILED: <jobs>`) |
| Identical clean runs at once in one worktree (same commit, command, folder) | 74 runs, 6.3 h | 0: the second caller waits and reuses the result |
| Failures of the long-line linear-time test | 17 in 12 specs | 0 for the counted test; the regex timing check shows in `flaky_runs` if it ever fails |
| Flaky runs visible in one place | no | `specone metrics summary` lists them |
| Failed verify runs whose `output_tail` has a ruff message | 5 or more | 0 for specs built with the hook on (after `make setup`) |
| Major or blocker review findings that name a copied helper | up to 9 of 46 | measured over the v0.33 batch, no target |
| Extra full test runs at verify for a spec `test` equal to the app `test` | 1 per such spec (58 done specs, historical; no open spec has one) | 0 |
| Specs whose failed verify rounds count in `verify_rounds` | 6 of 60 | every one |
| Approvals caused by another spec's change to an approved AC | each one (a reopen and an approval) | 0: an `Amended by` line, no reopen |

How measured: this spec's tests for each row, and after the v0.33 batch,
the same counts over the batch's state files and `review.sarif` files:
`specone metrics summary --since <v0.32.0 tag>` for verify rounds and flaky
runs; duplicate runs as runs with the same commit, `command_sha256` and
`cwd` whose `[started_at, started_at + duration_s]` ranges overlap; ruff
messages in the `output_tail` of failed verify runs.

## Users and scenarios

- An agent runs verify; `check` fails in lint. The stored tail ends with the
  lint log and `FAILED: lint`; the agent fixes lint without a second run.
- Two agents in two specs verify at the same clean commit with the same
  check in one worktree. The second waits for the first and records the
  first's passing run as its own proof, as VERIFY-ONCE already does after
  the fact.
- A loaded machine runs the trace tests; the linear-time test passes because
  it counts steps, not seconds.
- A maintainer runs `specone metrics summary` and sees which commands
  failed then passed at the same commit.
- A developer commits a badly formatted file; the pre-commit hook stops the
  commit and names the file.
- `make lint` prints a warning for a helper copied into a second module.
- A spec of this repository sets `test: make -C ../.. test`; verify runs
  `check` once, not the suite twice.
- A spec fails verify three times; `verify_rounds` shows 3 and the verify
  skill asks the user as the stop rule says.
- Spec B changes how spec A's approved AC works; the skill adds an
  `Amended by B` line to A's History and A stays approved.

## Requirements

- When `make check` ends, the system shall print the logs of passing jobs
  first, failing jobs last, then one `FAILED: <jobs>` line.
- When a verify run, or a green run that may reuse proof, starts at a clean
  commit while the same command runs in the same folder of the same
  worktree at that commit, the system shall wait for it and reuse its
  passing result.
- When the linear-time trace test runs, the system shall decide on counted
  work for the Python code and keep a timing check for the regular
  expressions alone.
- When a run failed and then passed at the same clean commit with the same
  command, the system shall list it as flaky in `specone metrics summary`.
- When a developer commits staged Python files with the repository hook on,
  the system shall run ruff check and ruff format --check on the staged
  content.
- When `make lint` runs, the system shall warn about function pairs with
  the same body of 6 or more statements.
- When an app sets `check` and a spec's front matter `test` equals the app's
  `test`, the system shall not need a separate verify run of that test.
- When a verify round fails, the system shall count it in `verify_rounds`.
- When one spec changes how another spec's approved AC works, the system
  shall add an `Amended by` line to the other spec and leave its AC text
  and approval as they are.

## Acceptance criteria

### AGENT-LOOP-AC01: A failed check names the failed job at the end

- **Given** the Makefile `check` target, which calls
  `scripts/check_jobs.py` (standard library) with its four jobs (lint,
  typecheck, coverage, validate-specs) as `name=command` arguments and the
  tools to look for in `BIN`
- **When** it runs and one or more jobs fail
- **Then** it runs the jobs at once and prints each job's log under
  `== <job> ==`, the passing jobs first and the failing jobs last, in the
  given order within each group, and its last line is
  `FAILED: <job>[ <job>...]`; it exits 1
- **And** when every job passes, the output is the four logs in the given
  order, no `FAILED` line, exit 0
- **And** before any job starts, when `ruff`, `mypy` or `coverage` is missing
  (`<BIN><tool>` not executable, or not on `PATH` when `BIN` is empty), it
  prints `missing <tool>: run make setup` and exits 2 without starting a job
- **And** the test calls `scripts/check_jobs.py` directly with fake jobs (a
  failing lint, a passing rest, each printing more than 4000 characters)
  and a `BIN` folder of fake tools, and checks that the last 4000
  characters of the output, the part `specone testrun` stores, contain the
  failing log and the `FAILED` line

### AGENT-LOOP-AC02: The same run is never run twice at once in a worktree

- **Given** a `specone testrun` call that may reuse a run: `--phase verify
  --skip-proven`, or a green run that reuses proof (GREEN-ONCE), on a clean
  tree
- **When** it is about to execute its command
- **Then** it first takes an exclusive OS file lock (the existing
  `state.locked`, `fcntl` or `msvcrt`, standard library) on
  `<git dir>/specone/runs/<sha256 of commit, command_sha256 and cwd
  relative to the repository root>.lock`; `<git dir>` is the worktree's own
  folder (`git rev-parse --git-dir`), so the lock covers one worktree
- **And** after taking the lock, busy or not, it checks again through the
  reuse path of VERIFY-ONCE (`_shared_proof`) before it executes: a passing
  run of another process is reused (`"skipped": "proven"` with
  `proven_by`); a failed one is not reused, and this call runs the command
  itself, as today; when it had to wait it prints one line to stderr,
  `waiting for the same run in another process`
- **And** the lock is held until the run record is appended to the spec's
  `state.json`, and released when the run ends or the process dies (an OS
  lock, no stale file to clean); a run on a dirty tree, a red run and a
  verify run without `--skip-proven` take no lock and behave as today
- **And** the test starts two such calls at once on a command that appends
  one line to a file: the file has one line, and both specs have a passing
  verify run at that commit; a second test lets caller B make its first
  reuse check before caller A writes its record and take the lock after A
  released it: B reuses A's run and the file has one line

### AGENT-LOOP-AC03: The flaky timing test counts work, and flaky runs are listed

- **Given** `test_CLI_TRACE_AC02_long_line_linear_time`
- **When** it runs
- **Then** it calls `size_ratios` with a counting timer: the number of
  Python line events in `specone/trace.py` while `find_ac_refs` runs
  (`sys.settrace`, standard library), at a fixed size `n = 2_000` and
  the cap equal to it, so the ratio for `4 * n` is the same on every machine
  and needs no retry; a ratio below 8 passes
- **And** a second test, the only timed one, runs `_WORD_CHAIN_RE.finditer`
  and `_WORD_RE.finditer` alone on `"A_" * 4n` and `"A-" * 4n + "x"` with
  the existing timed `size_ratios` (fastest of 3, retry as in
  TRACE-TIMING-AC01) and a ratio limit of 8, so a regular expression that
  backtracks still fails
- **And** the result assertions of TRACE-TIMING-AC01 stay, and the
  TRACE-TIMING-AC03 tests (quadratic and slow-machine stand-ins) still pass
  unchanged
- **And** `specone metrics summary` (with or without `--since`) adds
  `flaky_runs`: one item per command (masked, as stored) and commit where a
  `green` or `verify` run with `matched: false` and `timed_out: false` is
  followed by a `green` or `verify` run with `matched: true`, both
  not `dirty: true` and with the same `cwd`, over the specs it summarizes;
  `proven_by` copies are left out; each item has `{command, commit, specs,
  failed, passed}` and the list is sorted by commit then command; the text
  adds one line `flaky: <n> commands` when `n` is above 0
- **And** the test feeds two specs' state files with such a pair, one
  failed-then-failed pair and one `red` run followed by a passing `green`
  run at the same commit, and gets one item

### AGENT-LOOP-AC04: Lint errors and copied helpers are found before verify

- **Given** `scripts/hooks/pre-commit` (standard library Python) and
  `make setup`
- **When** `make setup` runs, and later a developer commits
- **Then** `make setup` runs `scripts/install_hook.py` (standard library),
  which copies `scripts/hooks/pre-commit` to `pre-commit` in the folder
  `git rev-parse --git-path hooks` prints and makes it executable, so a
  later change to the tracked hook runs only after the developer runs
  `make setup` again; when `core.hooksPath` is `scripts/hooks` (an older
  setup) it first unsets it; when `core.hooksPath` is set to another value
  it leaves it, copies nothing and prints
  `core.hooksPath is <value>; not changed`; when that folder already has a
  `pre-commit` without `AGENT-LOOP-AC04` in its first two lines (not a copy
  of this hook) it keeps it, copies nothing and prints
  `<path> exists; not changed`
- **And** the hook runs `.venv/bin/ruff` (`.venv\Scripts\ruff.exe` on
  Windows) on the staged content of each staged `.py` file
  (`git show :<file>` piped to `ruff check --stdin-filename <file> -` and
  `ruff format --check --stdin-filename <file> -`) with the repository's
  settings, and stops the commit with ruff's message when either fails;
  with no staged `.py` file, or no ruff in `.venv`, it exits 0 and says why
  in one line
- **And** CONTRIBUTING's setup section says what the hook does, that a
  changed hook needs `make setup` again, and how to skip it once
  (`git commit --no-verify`)
- **And** `make lint` runs `scripts/dup_check.py` (standard library `ast`)
  over `plugin/cli/src`, `review/src` and `scripts`: it prints
  `duplicate: <file>:<line> <name> = <file>:<line> <name>` for each pair of
  functions whose bodies have 6 or more statements (a docstring not
  counted) and the same `ast.dump` with names of locals and arguments left
  out, and always exits 0 (a warning, no gate); on this repository it
  prints the one known pair (`_glob_ends`, CLI and review package)
- **And** the test checks the hook on a temporary repository (a bad staged
  file stops the commit; a good staged version of a file whose working copy
  is bad passes; an unstaged bad file does not stop it) and the setup on
  a temporary repository (the copy is made and executable and a later edit
  of `scripts/hooks/pre-commit` leaves it as it was; `core.hooksPath` =
  `scripts/hooks` is unset; another set `core.hooksPath` and another
  `pre-commit` are kept), and `dup_check.py` on two copied functions and
  one 5-statement copy (one warning)

### AGENT-LOOP-AC05: Verify runs the suite once when check already runs it

- **Given** a spec whose app sets `check`, and whose front matter `test`
  equals the app's `test` (after trimming spaces)
- **When** `specone context <ID> --json` runs, verify runs, and the spec
  moves to `done`
- **Then** the context `app` object has `spec_test_in_check: true` (false in
  every other case), the verify skill then runs only the `check` testrun and
  `validate`, and the done gate needs no verify run of that `test`
- **And** a spec `test` that differs from the app's `test` is still run and
  needed, as VERIFY-CHECK-AC02 and AC03 say
- **And** `specone validate` gives the warning `spec_test_same_as_app` for
  such a spec in `draft`, `spec_review` or `approved` ("the front matter
  `test` equals the app's test, which `check` already runs; remove it or
  narrow it"), never an error, and the `specone.validate/1` row of
  docs/cli-json.md names `spec_test_same_as_app`

### AGENT-LOOP-AC06: Every failed verify round counts

- **Given** a spec with history after its last move into `approved` and
  after the latest metrics `question` entry with step `verify`
- **When** `specone state get <ID> --json` runs
- **Then** `verify_rounds` counts the stays in `verifying` that hold a
  failed or timed-out `verify` run (not a `proven_by` copy), or that ended
  with a move to `implementing` whose note starts `verify failed:`; one
  stay counts once, however many runs failed in it
- **And** a stay that ended with any other move (a spec sync fix, a review
  fix, a move to `blocked`) and holds no failed run counts 0, as the verify
  skill says (spec sync questions are not rounds); a stay still open with
  no failed run counts 0
- **And** `verify_rounds_total` in `metrics record` and `metrics summary`
  uses the same per-stay rule over the whole history (no approval or
  question cut-off); docs/cli-json.md, the state schema and step 2 of
  plugin/skills/verify/failures.md (and its template copy) describe it
- **And** the test feeds a history with three stays: one with two failed
  runs and a move back, one with a move back noted `spec sync: ...` and no
  failed run, one open with a failed run; `verify_rounds` is 2

### AGENT-LOOP-AC07: Another spec's change gets an Amended by line, not a re-approval

- **Given** spec B whose change makes an approved AC of spec A work
  differently (named in B's Constraints, or a `drift_ac` finding the owner
  answers with "amend")
- **When** the spec skill writes B (new-spec.md), reopens for a change
  (reopen.md step 3), or handles the `drift_ac` answer (review findings.md)
- **Then** the skill adds one History line to A in the docs/spec-format.md
  form, `- <today>: Amended by B[-ACnn]: <A-ACnn>: <what changed>. AC text
  unchanged.`, does not edit A's AC text, does not run `specone amend A`,
  and does not move A; `specone context A` then lists B under that AC
  (AMENDED-BY-AC02)
- **And** a `drift_ac` finding also closes when a later spec-compliance run
  of B does not report it and A has an `Amended by B` line naming that AC
  (findings.py, next to the AC-text-changed rule of DRIFT-CHECK-AC03)
- **And** a change to A's own ACs for A's own work still goes through
  `specone amend A` and a new approval (SPEC-AMEND-AC01, AC02); the CLI's
  `--source` (AMEND-PROOF) is unchanged and stays for the owner when A's AC
  text itself must change; the skills no longer use it for B's changes
- **And** the placed skill copies under `templates/skills/` match; the test
  checks the three skill texts for the Amended by step and for no
  `specone amend <other ID>` in the drift answer, and feeds a findings file
  with an open `drift_ac` finding on A-AC02 and an A spec with
  `- <date>: Amended by B: A-AC02: ... AC text unchanged.`: a
  spec-compliance run of B with no such finding closes it, and the same run
  without the line keeps it open

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by AGENT-LOOP` History
  line in each spec, written by the build (AC07 and the owner decision of
  2026-12-25), with no `specone amend` and no re-approval:
  - TRACE-TIMING-AC01: the Python work of the trace test is counted at a
    fixed size; only the regex check keeps the timed runs (AC03).
  - VERIFY-CHECK-AC02 and VERIFY-CHECK-AC03: the spec's front matter `test`
    is not run or needed when it equals the app's `test` and `check` is set
    (AC05).
  - CLI-STATE-AC06: the count of `verify_rounds` (AC06).
  - DRIFT-CHECK-AC03: the "amend" answer writes an `Amended by` line on the
    other spec instead of editing its AC and running `specone amend`, and
    the finding also closes on that line (AC07).
- Checked, not amended: SPEC-AMEND-AC01 and AC02 (they cover a spec's own AC
  changes, which still use `specone amend`); AMEND-PROOF-AC01 to AC04 (CLI
  behavior unchanged; `--source` stays for the owner when an AC text must
  change, only the skills stop calling it for cross-spec changes);
  AMENDED-BY-AC01 to AC04 (the line form they read is the one written);
  REVIEW-LOOP-AC02 (`review_fix_rounds` keeps its own count); VERIFY-ONCE
  (AC02 reuses its path unchanged).
- Overlap kept disjoint: CHECK-SPEED-BACK owns `scripts/par_tests.py` and
  the Makefile `coverage` target; this spec changes only the `check`,
  `setup` and `lint` targets. E2E-FIXES-AC07 changes `testrun` input checks
  for red and green; this spec adds the lock around execution only.
  EVAL-FLAKY owns flaky eval scenarios in `scripts/release_eval.py`; AC03
  covers unit test runs recorded in state files.
- `OUTPUT_TAIL_CHARS` stays 4000: putting the failed job last is enough,
  and a longer tail costs tokens on every read.
- The lock never times out on its own: the run it waits for ends within its
  own `--timeout`. No lock across worktrees (a waiter could not read the
  other worktree's state files), commits or commands.
- The duplicate check is a warning, not a gate: copies are sometimes
  intended (tests, small adapters, two separate packages). The pre-commit
  hook is on after `make setup` (owner decision); `git commit --no-verify`
  skips it once; CI stays the gate.
- No new dependency; standard library and the approved ruff, mypy and
  coverage only. Not chosen: the `pre-commit` framework (a new dependency),
  pytest-xdist style run sharing, a retry for flaky tests.
- Tests: 1-2 per Then/And clause; no layout checks.
- Details the ACs leave open, as built (spec sync 2026-12-26):
  - `scripts/check_jobs.py` prints `missing <tool>: run make setup` on
    stderr; an argument that is not `name=command` is a usage error
    (exit 2) before any job starts.
  - The pre-commit hook checks only added, copied, modified and renamed
    staged `.py` files and uses the settings `make lint` uses for each path:
    it skips `evals/seeds/` and `evals/mass/fixtures/`, checks `evals/` for
    `E,F` errors only, and outside `plugin/` and `review/` passes
    `--config plugin/cli/pyproject.toml`.
  - `scripts/install_hook.py` replaces a symlinked `pre-commit` (a copy of
    this hook) with a plain copy, prints `pre-commit hook installed at
    <path>`, and exits 1 outside a git repository.
  - The run lock is tried without waiting first; when it is busy, the
    `waiting for the same run in another process` line is printed and the
    call then waits. The lock file is `<that sha256>.lock`, the key being
    the commit, `command_sha256` and the relative `cwd`, one per line.
    The reuse check after the lock is the full verify reuse path, so the
    spec's own passing run at that commit (VERIFY-ONCE's `test_proven`) is
    reused too.
  - `flaky_runs` covers the `done` specs `metrics summary` reads. Their
    counted runs are put in one `started_at` order, so a failed run in one
    spec followed by a passing run in another (same command, commit and
    `cwd`) also makes a pair; `specs` names the specs of the paired runs;
    `failed` and `passed` count every counted failed and passing run of
    that command and commit.
  - `verify_rounds` places a run in a stay by its `move_index`; a failed
    run is one with a non-zero `exit_code` or `timed_out: true`. A stay
    counts when its move out (or now) comes after the last move into
    `approved` and its latest counted event (a failed run's `started_at`
    or the `verify failed:` move) is after the latest `verify` question.
    The `spec_test_same_as_app` warning is not given when the spec has no
    readable state file.

## Glossary

- **Clean tree:** no uncommitted file of the spec's feature (D0051 A2); a
  run on it does not have `dirty: true`.
- **Stay in verifying:** the history from a move into `verifying` to the
  next move out of it (or now).
- **Flaky run:** a failed `green` or `verify` run followed by a passing one
  with the same command, commit and folder, both on a clean tree.
- **`proven_by`:** the field of a run copied from another spec's run
  instead of run again (GREEN-ONCE, VERIFY-ONCE).
- **GREEN-ONCE:** the spec whose green runs reuse a passing run of the same
  command at the same commit.
- **`drift_ac`:** a review finding naming another spec's approved AC that
  the change makes untrue (DRIFT-CHECK).
- **Spec-compliance run:** the spec reviewer's pass that checks the change
  against the spec and records findings.
- **Stop rule:** the verify skill's rule to stop and ask the user after 3
  failed verify rounds (failures.md step 4).
- **Open specs:** specs in `draft`, `spec_review`, `approved`, `planned`,
  `implementing`, `verifying` or `blocked`.
- **Amended by line:** the History line form of docs/spec-format.md that
  records a later spec's change to an AC without changing the AC text.
- **Git dir:** the folder `git rev-parse --git-dir` prints, one per
  worktree.

## Open questions

None.

## History

- 2026-12-25: Created from the build loop audit; numbers re-counted from
  this repository's state files.
- 2026-12-25: Spec review applied: own cross-spec amends use Amended by
  lines (AC07 and Constraints agree); per-worktree run lock, re-check after
  every lock, lock held until the record is written; regex timing check
  kept beside the counted test; flaky runs defined by phase and fields;
  verify rounds count failed runs only, whole-history totals, failures.md
  in scope; drift close rule in findings.py; dup_check requirement,
  outcome and baseline; hook keeps an existing hooksPath and checks staged
  content; `scripts/check_jobs.py` as the check seam; measures from state
  files; glossary terms.
- 2026-12-25: Consistency review applied: AC05's no-op removal of `test:`
  lines dropped (all 58 such specs are done or cancelled); AC05 names
  `spec_test_same_as_app` in the cli-json validate/1 row; the hook
  Constraint matches AC04 (on after `make setup`); targets for the ruff and
  copied-helper rows.
- 2026-12-25: Build review: the drift answer "amend" (owner decision 2026-12-25) also gave FINDINGS-CLOSE-AC01 (AC07 close rule), DONE-LEAN-AC02 and CLI-WORKFLOW-AC03 (AC05) and METRICS-BASELINE-AC03 (AC03 text line) an `Amended by AGENT-LOOP` History line, beside the four named in Constraints. No AC text changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-agent-loop.md.
- 2026-12-25: AGENT-LOOP-AC04 amended: fix: make setup points core.hooksPath at the tracked scripts/hooks folder, so a checked-out change to the hook runs on the next commit (review F1, tracked-hooks-path); copy the hook into the git hooks folder instead
- 2026-12-26: Spec sync: Constraints describe six details the ACs leave open, as built (check_jobs usage and stderr, hook paths and settings, install_hook symlink and exit, run lock wait and key, flaky_runs across specs and counts, verify_rounds stay rules). No AC text changed.
- 2026-12-26: Done (full lane); change note changes/2026-12-26-agent-loop.md.
- 2026-12-28: Amended by TEST-SPEC-EVALS: AGENT-LOOP-AC01: `make check` passes five jobs, `evals` last (the `evals/agent` and `evals/ab` tests). AC text unchanged.
