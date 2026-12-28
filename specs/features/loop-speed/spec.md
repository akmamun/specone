---
id: LOOP-SPEED
title: Faster agent loop without dropping checks
status: active
owner: akmamun
app: cli
code: [CHANGELOG.md, CONTRIBUTING.md, docs/cli-json.md, docs/guide.md, plugin/cli/src/specone/knowledge.py, plugin/cli/src/specone/project.py, plugin/cli/src/specone/templates/skills/specone-done/knowledge.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-review/findings.md, plugin/cli/src/specone/templates/skills/specone-spec/reopen.md, plugin/cli/src/specone/templates/skills/specone-verify/failures.md, plugin/cli/src/specone/workflow.py, plugin/skills/done/knowledge.md, plugin/skills/implement/SKILL.md, plugin/skills/implement/when-stuck.md, plugin/skills/review/findings.md, plugin/skills/spec/reopen.md, plugin/skills/verify/failures.md]
tests: [plugin/cli/tests/test_loop_speed.py, plugin/cli/tests/test_knowledge_fresh_repo.py, plugin/cli/tests/test_green_once.py, plugin/cli/tests/test_skill_verify.py]
depends_on: [KNOWLEDGE-FRESH, PATTERNS-PER-SPEC, CLI-KNOWLEDGE, SKILL-DONE, SKILL-IMPLEMENT, SKILL-REVIEW, GREEN-ONCE, NO-BEHAVIOR-CHANGE, RUN-SCOPE, CLI-WORKFLOW, AGENT-LOOP, SYNC-AMEND]
last_reviewed: 2026-12-28
---

# Faster agent loop without dropping checks

## Purpose

An agent build runs one full check (`make check` here) in verify. On
2026-12-27, 6 verify checks failed, each costing 5 to 12 minutes, and each
failure then cost a fix, another full test run and another verify. Five of
the six failed on the knowledge pattern budget, one on a type error. Other
specs were blocked by the spec sync because a review fix had added a
behavior no AC names, or were stopped by the 900-second test timeout while
the machine was busy. This spec catches each of these problems earlier,
where it costs seconds, and runs the full suite less often. Every check
that runs today still runs, and verify's one full check stays the gate.

## Users and scenarios

- A done step writes a new pattern entry that would push the app's pattern
  files over the budget. It sees `patterns_over_budget` right after
  writing, merges and shortens entries, and the next spec's verify passes.
- An implementer leaves a type error in a test helper. The implement step
  runs the app's typecheck before the green run, the error is fixed in
  seconds, and verify's full check passes the first time.
- A security review finds that a command can be too long, and the fix adds
  a refusal no AC names. The review asks the owner once, "fix F3 and name
  it in AC02?". After a yes, the AC and the fix land together, so verify's
  spec sync has nothing to block on.
- A lint fix after a failed verify runs only the spec's own tests (seconds),
  then verify's one full check runs.
- On a busy machine the full check takes 20 minutes. The repo sets
  `timeout_s = 1800` for its app, so the run is not stopped at 15 minutes.

## Requirements

- When `specone knowledge record` runs while the spec's app's pattern files are over their token budget, the system shall refuse the record and say how to fix it.
- When the done step has written its knowledge entries, the system shall check the pattern budget again and merge or shorten entries until it holds.
- When the implement step has finished its code or made a fix, the system shall run the app's configured lint and typecheck commands before the green run.
- When a review finding's fix would add a behavior that no AC names, the system shall ask the owner once whether to fix it and name it in an AC.
- When a fix changes no behavior, the system shall record a spec-scoped green run, not a full-suite run, before verify's full check.
- When `specone testrun` runs without `--timeout`, the system shall use the app's `timeout_s`, else 900 seconds.

## Acceptance criteria

### LOOP-SPEED-AC01: The knowledge record is refused while the patterns are over budget

- **Given** a spec whose app's pattern files (`patterns.md` and
  `patterns/*.md` in `.specone/knowledge/apps/<app>/`) hold more tokens
  than `[knowledge] patterns_token_budget`, counted as KNOWLEDGE-FRESH-AC04
  counts them (characters / 4, all files together, default 8,000)
- **When** `specone knowledge record <ID> --summary -` or
  `specone knowledge record <ID> --nothing-new --reason -` runs
- **Then** it exits 1 and writes nothing, in the same way as the
  `knowledge_source_missing` refusal (CLI-KNOWLEDGE-AC02); the message
  names `patterns_over_budget`, the app folder, the tokens and the budget,
  and says to merge the per-spec files into `patterns.md`, shorten or drop
  entries, and record again
- **And** with the tokens at or under the budget, or no pattern files in
  the spec's app folder, the record is written as today; the common
  folder's `patterns.md` is never counted; the `specone.knowledge/1` row
  of docs/cli-json.md names the refusal

### LOOP-SPEED-AC02: The done step checks the pattern budget after writing

- **Given** the done skill's `plugin/skills/done/knowledge.md` and its
  portable copy
- **When** the knowledge part is read
- **Then** it says: after writing the knowledge files (new entries and the
  `replace` and `drop` items), run `specone validate --json` again; when it
  has `patterns_over_budget` for the spec's app, merge that app's per-spec
  files into `patterns.md` (under `# Patterns (<app>)`), merge and shorten
  entries, drop repeated and superseded entries and entries that only
  restate an approved AC, remove each merged per-spec file, and run
  `specone validate --json` again, at most 3 rounds, before
  `specone knowledge record`
- **And** it says: when the warning is still there after 3 rounds, return
  `blocked` with the question "Patterns for <app> are <tokens> tokens, over
  the <budget> budget. Drop the entries I name, or raise
  `[knowledge] patterns_token_budget`? Recommended: <one, with a reason>";
  without the warning, new pattern entries still go only into
  `patterns/<spec-id-lower>.md`, as today

### LOOP-SPEED-AC03: The repo pattern test matches KNOWLEDGE-FRESH-AC03

- **Given** `plugin/cli/tests/test_knowledge_fresh_repo.py` and
  KNOWLEDGE-FRESH-AC03, whose Then is a one-time merge at v0.33 build time
  and whose And keeps new entries in `patterns/<spec-id-lower>.md`
- **When** the test runs on this repository with a per-spec pattern file
  that a done step wrote after that build, and the pattern tokens at or
  under the budget
- **Then** it passes: the check that no `patterns/*.md` file exists is
  removed
- **And** its other checks stay: each app's `patterns.md` starts with
  `# Patterns (<app>)`, `specone validate --json` lists no
  `patterns_over_budget` or `pattern_heading_bad` warning, and specone has
  no merge command and no merge schema

### LOOP-SPEED-AC04: Lint and typecheck run before the green run

- **Given** the implement skill (`plugin/skills/implement/SKILL.md` step 8
  and **Fix mode** in `plugin/skills/implement/when-stuck.md`) and their
  portable copies, and an app whose `app.lint` or `app.typecheck` from
  `specone context <ID> --json` is set
- **When** the last code task is done, or a fix in fix mode is made, and
  before the green run
- **Then** the step runs each set command once from the app folder, with
  the shell tool, not through `specone testrun` (no run is recorded); on a
  failure, a fresh implementer fixes a non-test file and a fresh
  test-writer fixes a test file without changing what a test checks, and
  both commands run again (one round is one run of each set command; a
  command that cannot start fails the round); after 3 failed rounds the step stops in
  `implementing`, shows the output tail and asks the user, as for green
  failures
- **And** an unset command is skipped without a message; the green run and
  the move then follow as today; and this repo's `.specone/config.toml`
  sets the `cli` app's `lint = "make -C ../.. lint"` and
  `typecheck = "make -C ../.. typecheck"`

### LOOP-SPEED-AC05: A review fix that adds behavior asks once

- **Given** the review skill's Decide part (`plugin/skills/review/findings.md`)
  and its portable copy, and an open finding the step would fix
- **When** the fix would add a behavior that a user or caller can see and
  no AC names (for example a new refusal, limit, error or rule)
- **Then** the step does not fix it silently; it asks once, in the same
  question batch as the other Decide questions: "<id>: the fix adds
  <behavior>, which no AC names. Fix it and name it in <AC-ID>?
  Recommended: yes" (a new AC ID when no AC fits)
- **And** on yes, the step returns `next: "spec"` with the finding ID and
  the behavior; the spec skill's reopen adds the behavior to that AC,
  validates and runs `specone amend <ID> --note -`; after the owner's
  approval the fix is built test-first under the amended AC; any other
  answer follows the existing "fix it or change the spec" path; a fix
  whose behavior an AC already names is still fixed without a question

### LOOP-SPEED-AC06: A no-behavior fix runs only the spec's own tests

- **Given** the no-behavior fix steps in `plugin/skills/implement/when-stuck.md`
  (**Fix mode**) and `plugin/skills/verify/failures.md` (step 5), and their
  portable copies
- **When** they record the green run before `--no-behavior-change`
- **Then** they run `specone testrun <ID> --phase green --json` with no
  `--cmd` and no `--skip-proven`, which runs the spec-scoped command when
  the app has one (`test_spec`, or the app's `test` narrowed to the spec's
  test files, RUN-SCOPE) and else the app's `test`; NO-BEHAVIOR-CHANGE-AC03
  counts that run
- **And** with that change no green run in the skills passes
  `--skip-proven` (these two steps were the only ones, GREEN-ONCE-AC04);
  with no spec-scoped command the run is the app's full test, as today;
  verify's full check still runs after the fix, as today

### LOOP-SPEED-AC07: The app sets the test run timeout

- **Given** an `[[apps]]` row in `.specone/config.toml` with `timeout_s`
- **When** `specone testrun <ID> --phase red|green|verify` runs for a spec
  of that app without `--timeout`
- **Then** the run is stopped after `timeout_s` seconds, as CLI-WORKFLOW-AC10
  says for `--timeout`; `--timeout` given wins; with no `timeout_s` the
  limit stays 900 seconds; a `timeout_s` that is not a whole number above
  0 (a boolean, `0`, a string, a decimal) is a config error naming the app
  and the key, as for a bad `test_spec`
- **And** a timed-out run still counts as a failed round
  (AGENT-LOOP-AC06 unchanged); this repo's `cli` app sets
  `timeout_s = 1800`; docs/guide.md lists `timeout_s` with the other
  `[[apps]]` keys, the `specone.testrun/1` row of docs/cli-json.md names
  it, and docs/guide.md and CONTRIBUTING.md say to wait for a test slot
  (any gate or queue that limits parallel runs) before `specone testrun`,
  never inside `--cmd`, because that wait counts toward the timeout

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by LOOP-SPEED` History
  line in its spec, with no AC rewrite (CLAUDE.md rule 13, D0034):
  - KNOWLEDGE-FRESH-AC02: "new pattern entries still go only into
    `patterns/<spec-id-lower>.md`; a `replace` or `drop` may change an
    existing entry in `patterns.md`". On `patterns_over_budget` after
    writing, the done step also merges the app's per-spec files into
    `patterns.md` and shortens or drops any entry (AC02).
  - KNOWLEDGE-FRESH-AC03: "the done step still writes new entries only to
    `patterns/<spec-id-lower>.md` (PATTERNS-PER-SPEC-AC02, as amended for
    AC02)". The over-budget merge of AC02 is the one exception. The AC's
    repo test drops its per-spec-file check (AC03); the AC's text already
    allows these files.
  - PATTERNS-PER-SPEC-AC02: "never edits `patterns.md`" (amended by
    KNOWLEDGE-FRESH to "never add to"). Over budget, the done step merges
    per-spec files into it (AC02).
  - SKILL-DONE-AC02: "(written to the app's `patterns/<id-lower>.md`, never
    into its `patterns.md`)". Same exception (AC02).
  - CLI-KNOWLEDGE-AC02: "while `knowledge_source_missing` errors exist
    (AC01) the record is refused with exit 1 naming them". The record is
    also refused while the spec's app is over the pattern budget (AC01).
  - SKILL-IMPLEMENT-AC05: "on a pass the result is recorded, finished tasks
    are checked off ... The spec then moves on". The app's lint and
    typecheck run before the green run (AC04).
  - SKILL-REVIEW-AC04: "the owner is asked only about a finding that needs
    their choice (its fix would change an approved AC, or it needs a
    product decision)". A fix that adds a behavior no AC names is asked
    too (AC05).
  - GREEN-ONCE-AC04: "they run `specone testrun <ID> --phase green
    --skip-proven --json` and treat `skipped: "proven"` as a passing green
    run". They run the spec-scoped green run without `--skip-proven`
    (AC06). The CLI's `--skip-proven` for green (GREEN-ONCE-AC01 to AC03)
    stays as it is.
- Not amended: NO-BEHAVIOR-CHANGE-AC03 already counts a spec-scoped green
  run (amended 2026-12-23), and its `green_missing` message already names
  `specone testrun <ID> --phase green` with no `--cmd`. KNOWLEDGE-FRESH-AC04
  keeps its warning; AC01 adds a refusal at record time only.
  CLI-WORKFLOW-AC10 keeps how a timeout stops a run; AC07 only sets the
  number. AGENT-LOOP-AC06 keeps counting timeouts. VERIFY-CHECK-AC02 and
  the verify skill keep running only `check` ("Run no other test, lint or
  typecheck command"); AC04's runs happen in implement and are not
  recorded checks.
- AC04 runs lint and typecheck just before the green run, not after it, so
  a lint fix needs no second green run. The owner asked for "after green
  and after each fix"; the effect is the same: no lint or type error
  reaches verify.
- AC05 uses the plain `specone amend <ID> --note -`. SYNC-AMEND-AC02's
  `--source <ID>` path needs a proof run in `verifying`, which a spec in
  `reviewing` does not have (SYNC-AMEND Constraints). Since the fix goes
  back to `implementing` with a new test anyway, the rebuild adds no extra
  run. The question uses the review's existing question batch (D0023).
- AC01 refuses both record forms. Reason: the over-budget files would fail
  the next verify on this repo, and the done step can always merge or
  shorten. A team that wants larger pattern files raises
  `[knowledge] patterns_token_budget`. No new JSON schema.
- AC06 keeps the gate: verify's single full check runs after every fix, as
  today. Only the extra full run before it goes away.
- AC07 adds no CLI flag and no run field. Its default (900) is unchanged.
  The value `1800` for this repo comes from the measured busy-machine check
  time (540 to 1,570 seconds on 2026-12-27).
- Standard: pre-commit and common CI templates run lint and typecheck
  before the test suite; pytest-timeout reads a per-project `timeout` ini
  key. Spec Kit, Kiro and OpenSpec run no tests themselves.
- Non-goals: changing what `make check` runs, skipping tests, time-based
  scheduling, running the verify spec sync in parallel with the check, and
  a `specone knowledge merge` command.
- No new dependency.

## Glossary

- **Pattern budget:** `[knowledge] patterns_token_budget`, the most tokens
  an app's pattern files may hold together (KNOWLEDGE-FRESH-AC04).
- **Per-spec pattern file:** `patterns/<spec-id-lower>.md`, where the done
  step writes a spec's new pattern entries (PATTERNS-PER-SPEC).
- **Spec-scoped green run:** a green run of only the spec's own tests, with
  `scope: "spec"` (RUN-SCOPE).
- **No-behavior fix:** a fix (lint, typecheck, knowledge, a nit) that
  leaves `implementing` with `--no-behavior-change` (NO-BEHAVIOR-CHANGE).
- **Test slot:** a gate outside specone that limits how many test runs go
  at once on one machine.

## Open questions

## History

- 2026-12-27: Created (owner: "all add in v0.34", make the agent loop
  faster without dropping checks; evidence from the 2026-12-27 verify
  runs).
- 2026-12-28: Done (full lane); change note changes/2026-12-28-loop-speed.md.
- 2026-12-28: Amended by MINOR-CLEANUP: front matter `tests` adds `plugin/cli/tests/test_loop_speed.py`, `test_knowledge_fresh_repo.py`, `test_green_once.py` and `test_skill_verify.py`, as the change note's Follow-ups name (MINOR-CLEANUP-AC11). No AC changed.
