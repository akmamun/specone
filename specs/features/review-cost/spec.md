---
id: REVIEW-COST
title: Cheaper review-fix loop with the same proof
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/findings.py, docs/cli-json.md, docs/schemas/findings-scope-1.schema.json, docs/schemas/findings-fixcheck-1.schema.json, plugin/skills/implement/full-lane.md, plugin/skills/implement/when-stuck.md, plugin/agents/implementer.md, plugin/agents/reviewer-spec-compliance.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/codex_agents.py, plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md, plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-spec-compliance.md, plugin/cli/src/specone/templates/skills/specone-verify/references/reviewer-spec-compliance.md]
tests: [plugin/cli/tests/]
depends_on: [CLI-FINDINGS, REVIEW-LOOP, SKILL-IMPLEMENT, SKILL-REVIEW, SKILL-TRIM, SECURITY-HARDEN, FINDINGS-CLOSE]
last_reviewed: 2026-12-29
---

# Cheaper review-fix loop with the same proof

## Purpose

When a review finds a problem, the build fixes it and reviews again. Each
round costs agent tokens. A builder's report found three avoidable costs.
First, a task re-review reads the whole task again, from the task's first
commit, so it also reads other tasks' code that landed in between. Second,
each small end-review fix starts three fresh agents: one writes a failing
test, one writes the fix, one reviews. Third, every new secret-file pattern
pushes the route skills over their size limit, because the list is part of
the measured text. This spec narrows a task re-review to the fix commits,
lets one agent write the test and then the fix for a small fix, and stops
the generated secret-file list from counting its growth against the size
limit. Proof stays the same: a failing test is still committed and run red
before any code changes, the fresh re-reviewer stays, and every narrowing
falls back to today's behavior when its inputs cannot be checked.

## Users and scenarios

- Task 2 of a spec gets a major finding. While task 3 is coded, a fresh
  implementer fixes it in one commit. The re-review of task 2 reads only
  that fix commit, plus the open findings of task 2, not task 3's code.
- The stored review commit of task 2 was rewritten by a rebase. The
  re-review falls back to the whole task diff, as today, and says why.
- The end review finds one major in one file. One fresh implementer writes
  a failing test, commits it, records the red run, then writes the fix.
  The CLI confirms the order and size; a fresh reviewer then re-reviews.
- The same agent's fix turns out to touch 3 files. The check fails, the
  fix is undone, and a fresh implementer redoes the fix, as today.
- A new pattern is added to the secret-file list. The route skills grow by
  about 100 bytes, and the size test still passes.

## Requirements

- When a task re-review asks for the fix commits only, the system shall
  write a diff of only the task's commits made after its last task review.
- When that narrowing cannot be checked, the system shall fall back to
  today's whole task diff and name the reason.
- When one agent wrote a small fix's test and code, the system shall check
  that the test commit came first, ran red, and that the fix is small and
  leaves the tests alone.
- When the route skill size is measured, the system shall count the
  secret-file list at its size today, so its growth does not count.

## Acceptance criteria

### REVIEW-COST-AC01: A task re-review can read only the fix commits

- **Given** a spec whose stored last review has `task_reviews.N`, the HEAD
  commit of task N's last task review, and one or more task N commits
  (subject scope `(<ID>)`, a `Task: N` line) after that commit, with
  another task's commit between them
- **When** `specone findings scope <ID> --task N --fixes --json` runs
- **Then** `base` is that stored commit, `end` the newest such task N
  commit, and `base_from` is `task:N:fixes`
- **And** the diff file `.specone/state/<ID>.task-N.review.diff` holds
  only the changes of those task N commits, each against its own parent,
  oldest first; `changed_files` lists only their files, left out and
  masked as in CLI-FINDINGS-AC05, HARDENING-AC01 and PROOF-INPUTS-AC04;
  the other task's changes appear in neither

### REVIEW-COST-AC02: The narrow scope falls back to the whole task (fail closed)

- **Given** `--task N --fixes`, and one of these: no `task_reviews.N` is
  stored; it is not a commit, or not an ancestor of HEAD; no task N commit
  comes after it; one of those commits is a merge commit; or a `git` call
  fails
- **When** `specone findings scope <ID> --task N --fixes --json` runs
- **Then** the output is exactly today's `--task N` output
  (CLI-FINDINGS-AC05, `base_from` `task:N`), plus `fix_scope_fallback`
  with a code that names the case; the text output says the whole task
  was reviewed and why
- **And** `--fixes` without `--task`, or with `--base` or `--full`, is a
  usage error (exit 2), and without `--fixes` the output has no
  `fix_scope_fallback` and is unchanged
- **And** `docs/cli-json.md` and the `specone.findings-scope/1` schema
  describe `fix_scope_fallback` as optional and `task:N:fixes` as a
  `base_from` value

### REVIEW-COST-AC03: The task review loop uses the narrow scope

- **Given** the placed `plugin/skills/implement/full-lane.md` and
  `plugin/agents/reviewer-spec-compliance.md`
- **When** task N is reviewed again after a fix
- **Then** the skill runs `specone findings scope <ID> --task N --fixes
  --json`, and gives the fresh reviewer its `diff_file` plus task N's open
  findings (`id`, `file`, `line`, `summary`, from `open_findings`); the
  first review of task N still uses `--task N` without `--fixes`
- **And** the reviewer's task mode says: with open findings given, check
  each one at its file and line, reading that file, and report it again
  with `same_as` while the problem is still there
- **And** a re-review that finds nothing is recorded as `[]` with
  `specone findings add <ID> --lens task --task N`; that closes each of
  task N's open findings whose file changed (FINDINGS-CLOSE-AC02), keeps
  the others open (FINDINGS-CLOSE-AC01, AC03), and the skill starts no
  other pass to confirm it

### REVIEW-COST-AC04: The CLI checks a small fix's proof order and size (fail closed)

- **Given** a spec, the commit `<since>` that was HEAD when a small-fix
  agent started, and that agent's commits and uncommitted changes
- **When** `specone findings fixcheck <ID> --since <since> --json` runs
- **Then** `proof_ok` is true only when every rule holds:
  - the spec is in `implementing`;
  - exactly one commit follows `<since>`; it is not a merge, and its
    parent is `<since>`;
  - its subject starts `test(<ID>):`;
  - it changes exactly one test file (as `specone trace` counts them),
    and otherwise only the spec folder's `state.json` or `metrics.json`;
  - the spec's newest red run has that commit as `commit` and `dirty`
    false;
  - that run used the app's configured test command (no other `--cmd`),
    has a failing exit code other than 127, and no `collection_error` or
    `timed_out`
- **And** `fix_ok` is true only when `proof_ok` is true and the
  uncommitted changes (tracked and untracked, besides the spec folder's
  `state.json` and `metrics.json`) touch no test file, at most 2 other
  files, and at most 40 added plus deleted lines; a binary file counts as
  over the limit
- **And** an unknown spec ID, or a `<since>` that git does not accept as a
  commit, exits 1 with an error and no check; every other failure (a
  failed `git` call, an unreadable state file, a spec not in
  `implementing`) exits 0 with `proof_ok` and `fix_ok` false
- **And** `reasons` names each failed rule (for example
  `not_implementing`); the command changes no file
- **And** `docs/cli-json.md` and a new `specone.findings-fixcheck/1`
  schema describe the output

### REVIEW-COST-AC05: Fix mode lets one agent write a small fix's test, then the fix

- **Given** the placed `plugin/skills/implement/when-stuck.md` (**Fix
  mode**) and a review round with exactly one finding to fix, a blocker or
  major with `file` and `ac` set, whose fix changes behavior, and no
  user's paths reported by the branch step
- **When** fix mode runs in a tool with subagents
- **Then** the skill records HEAD as `<since>` and starts one fresh
  implementer in small-fix mode with only the spec ID, the finding (`id`,
  `ac`, `file`, `line`, `summary`) and `<since>`; then it runs
  `specone findings fixcheck <ID> --since <since> --json`
- **And** with `fix_ok` true it commits the fix (`fix(<ID>): ...`), then
  lint, typecheck and the green run follow as today
- **And** with `proof_ok` true and `fix_ok` false it undoes the
  uncommitted fix (never the user's paths), keeps the test commit and its
  red run, and a fresh implementer writes the fix, as today
- **And** with `proof_ok` false it undoes the agent's commit and changes
  (never the user's paths) and runs today's fix: a fresh test-writer, the
  red run, then a fresh implementer
- **And** when the small-fix implementer returns `blocked`, the skill
  still runs fixcheck and acts on its result as above; it asks no
  question for it (a test that passed on red then shows up in today's
  fix as "behavior may already exist", SKILL-IMPLEMENT-AC03)
- **And** any other round (user's paths present, more than one finding, a minor or nit, no
  `ac`, a fix with no behavior change, a verify fix, a task review fix)
  runs fix mode as today; the fresh re-reviewer of SKILL-REVIEW runs
  after every fix

### REVIEW-COST-AC06: The implementer's small-fix mode writes the test first

- **Given** the placed `plugin/agents/implementer.md`
- **When** the caller says "small fix"
- **Then** it says: write one failing test for the finding's AC, by the
  test-writer's test rules (steps 3 to 5 of `test-writer.md`); commit only
  that test file and the spec folder's `state.json` with the subject
  `test(<ID>): failing test for <finding id>`; run
  `specone testrun <ID> --phase red --json`; and only after it fails on
  an assertion, write the fix and leave it uncommitted
- **And** it says: after the red run, never change a test file; a test
  that passes on red, or a red run that does not count, means return
  `blocked` with the reason and write no fix
- **And** outside small-fix mode the rule "never edit test files" stays
  as it is

### REVIEW-COST-AC07: The route size counts the secret-file list at a fixed size

- **Given** the five route skills of SKILL-TRIM-AC01 (spec, implement,
  review, verify, done)
- **When** the route size is measured
- **Then** in each route skill the secret-file list, from `` `.env`,
  `.env.*`, `` through the first "the `[secrets] files` entries in
  `.specone/config.toml`" after it, counts as 837 bytes, its size at this
  spec's start, whatever its real size; the rest counts byte for byte
- **And** a route skill whose list start is missing or found more than
  once, or has no end after it, is counted whole (fail closed)
- **And** a route skill whose list is exactly 837 bytes counts at its
  real size; the limits of SKILL-TRIM-AC01 do not change
- **And** a failing size test prints the measured size, the limit, and
  each route skill's size

## Constraints and non-goals

- Amends CLI-FINDINGS-AC05 (frozen). Its text: "the scope's `base` is the
  parent of the oldest commit of task N, `end` its newest commit,
  `base_from` is `task:<N>` [...] with no such commit it exits 1, and
  `--task` with `--base` is a usage error (exit 2)". Change: a new
  `--fixes` flag narrows a task scope to the commits after the last task
  review (AC01), with a fallback to exactly this output (AC02). Without
  `--fixes`, AC05 is unchanged.
- Amends SKILL-IMPLEMENT-AC07 (frozen). Its text: "a blocker or major
  finding is fixed by a fresh implementer that starts only after the
  running implementer has returned, then task N is reviewed again".
  Change: the re-review uses `--fixes` and gets task N's open findings
  (AC03). The loop, its limit and its order are unchanged.
- Amends REVIEW-LOOP-AC03 (frozen). Its text: "a blocker or major from
  task N's review is fixed by a fresh implementer and committed, then task
  N is reviewed again in the background, and the loop repeats while
  `task_round.open` is not empty". Change: the same as for
  SKILL-IMPLEMENT-AC07.
- Amends SKILL-IMPLEMENT-AC04 (frozen). Its text: "test files are
  unchanged by the implementer (a change is undone and a fresh implementer
  goes on)". Change: in small-fix mode only, the implementer writes and
  commits one test file before the red run; after the red run it changes
  no test file, and `findings fixcheck` checks that (AC04 to AC06).
- Amends SKILL-TRIM-AC01 (frozen). Its text: "it is at least 20% smaller
  than in v0.19.0, and a test fails when the route grows back above the
  new size by more than 10%". Change: the secret-file list counts at a
  fixed 837 bytes per route skill (AC07). The limits stay.
- Amends SECURITY-HARDEN-AC04 (frozen). Its text: "the five route skills
  stay at or under the SKILL-TRIM-AC01 limit". Change: measured as AC07
  says.
- Checked and not amended: SKILL-REVIEW-AC04 ("A fix that changes
  behavior first gets a test that fails without it, and its red and green
  runs are recorded as usual") still holds in small-fix mode.
  SKILL-IMPLEMENT-AC03 (red for the right reason) and AC06 (quick lane
  build from `approved`) are unchanged. FINDINGS-CLOSE-AC01 (an
  unreported finding closes only when its code changed) is unchanged, and
  it keeps the narrow re-review safe: a finding the fix did not touch
  stays open. REVIEW-LOOP-AC01 (round counting) is unchanged. SKILL-FIX
  (`/specone:fix` for bugs) is unchanged.
- Builder item 1, end review: already done. The end review's default
  scope starts at the last review (`base_from` `last_review`,
  SKILL-REVIEW step 5), so only the task review needed narrowing.
- Builder item 3: already supported. `findings add` with `[]` closes a
  lens's open findings whose file changed, and `review/SKILL.md` step 3
  says so for the end review. Only the task review loop's text lacked it
  (AC03).
- Builder item 4: SECRET-RULE-ONE generates the list copies and
  GUARD-GAPS-THREE moved text to part files, but each new pattern still
  costs about 100 route bytes, and only 65 bytes are left (53,466 of
  53,531). AC07 removes that collision; the list's own patterns are still
  checked against `DENYLIST` by SECRET-RULE-ONE and SECURITY-HARDEN. On
  the starting tree each route skill's list is 837 bytes, so the measured
  size stays 53,466 bytes.
- A small fix is: one finding to fix in the round, a blocker or major,
  with `file` and `ac`, a behavior change, and after the agent at most 1
  test file, at most 2 other files and at most 40 changed lines. These are
  fixed numbers, not settings.
- The small-fix route saves one fresh agent per small fix (the
  test-writer). The fresh, independent re-reviewer stays. The test author
  and the fix author are the same agent, as they already are without
  subagents (SKILL-IMPLEMENT-AC06); the order checks and the re-review
  carry the proof.
- Without subagents the session already writes both, so AC05 changes
  nothing there.
- The narrow base is the HEAD that `findings add --task N` stored. No task
  N commit can land between that review's scope and its record: task N's
  implementer has returned before its review starts, and a fix
  implementer starts only after the review is recorded (REVIEW-LOOP-AC03).
- Undoing a small-fix agent's commit never rewinds the recorded runs in
  `state.json`: they stay as the audit trail, and today's fix records a
  new red run after them.
- With user's paths present, the small-fix route is not taken, so
  fixcheck never has to tell the user's changes from the agent's.
- Undoing an agent's changes never touches the user's own paths from the
  branch step (SKILL-IMPLEMENT-AC01).
- Deterministic checks (scope, order, size) are in the CLI; the skills
  only route on their JSON.
- Portable skill and agent copies follow through `make skills`.
- No new dependency. Standard library only.
- Tests: 1 to 2 per Then or And clause; skill and agent text checked by
  meaning, not layout.
- Measure, not by a test: `specone metrics summary --since <v0.34.0 tag>
  --json`, the tokens of the implement and review steps per spec. Target:
  fewer tokens per review fix round than before this change, with blocker
  and major findings that reach the end review still at a median of 0 per
  spec.
- Rejected option: let the CLI pick the small-fix route before the agent
  runs (its size is only known after the fix; the after-check is exact).
- Rejected option: one agent for task review fixes too (they have no test
  step today; nothing to merge).

## Glossary

- **Task review:** the review of one plan task's commits during the
  build, recorded with `specone findings add --task N`.
- **Fix commit:** a commit for task N made after task N's last task
  review, to fix its findings.
- **Small-fix mode:** one fresh implementer writes the failing test,
  commits it, records the red run, then writes the fix.
- **Route skills:** the five skill files a quick-lane build reads in the
  main session: spec, implement, review, verify, done.
- **Secret-file list:** the list of secret file patterns each skill
  repeats, generated by `make skills` (SECRET-RULE-ONE).
- **Red run:** `specone testrun <ID> --phase red`, the recorded proof that
  new tests fail before the code changes; the green run is the same after
  the code.
- **End review:** the review of the whole change after the build, in two
  lenses (spec compliance and security).
- **Open findings:** findings with status `open` in the spec's
  `review.sarif`, listed by `findings scope` as `open_findings`.
- **Fail closed:** when a check cannot run or its input is unclear, take
  today's safer, longer path.
- **User's paths:** files that had uncommitted changes before the build
  started; specone never stages, commits or undoes them.

## Open questions

## History

- 2026-12-28: Created (owner approved the builder report's four review
  cost ideas for v0.34.0; each was checked against the code first).
- 2026-12-28: Spec review findings applied: fixcheck exit codes, one test
  file, a spec not in `implementing` and its rules as a list (AC04); no
  small fix with user's paths and a `blocked` result (AC05); the closing
  rule is FINDINGS-CLOSE-AC02 (AC03); no fixed tree size in AC07; the
  narrow base, kept run records and more glossary terms (Constraints).
- 2026-12-28: Owner accepted for AC05: when `fix_ok` is true with no
  uncommitted fix, a fresh implementer takes over, and the undo keeps
  `state.json` and `metrics.json` (`git reset --soft <since>`), from
  review findings F8 and F11; AC text unchanged.
- 2026-12-28: Owner accepted for AC06: small-fix mode returns
  `task: "small-fix"`, and its steps replace the usual test-file, run and
  commit rules for that run (F10); AC text unchanged.
- 2026-12-28: Owner accepted for AC04: only `[[apps]].test` counts, so a
  spec with its own front-matter `test` always falls back to today's fix
  route (fail closed, F12 and F15); AC text unchanged.
- 2026-12-28: Owner accepted for AC03 (round 4): each `open_findings`
  item of `findings scope` has a `task` field (the plan task of a
  task-lens finding, else null), and a task re-review gets only the open
  findings whose task is N; AC text unchanged.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-review-cost.md.
- 2026-12-29: Amended by AUDIT-FIXES-AC01/AC02: REVIEW-COST-AC04: the red run may also use the app's `test_spec` or narrowed `test` that `specone testrun` runs for the spec (scope `spec` and the same `command_sha256`), an uncommitted change of `.specone/config.toml` or `spec.md` gives `run_command`, and the size check leaves out the spec folder's uncommitted `review.sarif`. A front matter `test` still does not count. AC text unchanged.
