---
id: REMOVE-UNUSED
title: Remove dead code, stale eval checks and drifted docs
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/workflow.py, evals/install-any-tool/, evals/spec-review/03-approve-self.toml, evals/spec-review/05-reopen-done.toml, evals/spec-review/11-approve-refused.toml, evals/spec-review/14-approver-unset-asks.toml, evals/fix/03-ac-and-approval.toml, evals/fix/06-in-progress-reopen.toml, evals/review/06-user-picks-fixes.toml, evals/review/08-waiver-from-user.toml, .gitattributes, .gitignore, Makefile, README.md, docs/install.md, docs/contract.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=REMOVE-UNUSED
depends_on: [INSTALL-DIST]
last_reviewed: 2026-12-25
---

# Remove dead code, stale eval checks and drifted docs

## Purpose

An audit of v0.32.0 found material that no longer does anything or says
something false. `workflow.green_since_implementing` has no caller in the
CLI; only one test calls it. The six scenarios in `evals/install-any-tool/`
were drafts that never ran (INSTALL-ANY-TOOL, back to draft, will write
its own when it is built).
Seven paid eval scenarios still expect the agent to run `specone approve`
or `specone findings waive` itself, which the plugin's hook refuses since
HUMAN-ONLY, and which the approved skill ACs (SKILL-SPEC-REVIEW-AC02,
SKILL-FIX-AC02, SKILL-REVIEW-AC05) forbid: those scenarios cannot pass as
written. Two eval checks are stale: one forbids `approve --force` (it can
never fail once the agent runs no approve at all), one names the removed
`findings accept`. Two comments cite a draft spec instead of the
approved AC that owns the rule, or name a folder that is gone, and the
Makefile `skills:` comment names no AC. And the README and docs/install.md each keep a "Supported AI
tools" table that have drifted apart (for example OpenCode's `AGENTS.md`
is "not checked" in one and absent in the other; the README's live-check
list leaves out Copilot).

This change removes the dead code and the never-run scenarios, changes the
seven scenarios to check what the approved ACs say (the agent shows the
owner's command and runs none), fixes the stale comments, and keeps one
tools table, in docs/install.md, where `make tool-live` already writes the
live-check results. This is the usual cleanup in other tools: delete dead
code once nothing calls it, and keep one source for a table.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| CLI functions with no caller outside tests (this audit) | 1 (`green_since_implementing`) | 0 |
| Never-run eval scenarios | 6 (`evals/install-any-tool/`) | 0 |
| Eval checks that need the agent to run a human-only command | 7 scenarios | 0, by test |
| Comments citing a draft spec or a gone folder (`.gitattributes:5`, `.gitignore:6`) | 2 | 0 |
| "Supported AI tools" tables | 2 (README, docs/install.md) | 1 (docs/install.md) |

How measured: this spec's tests (AC01 to AC05) in `make check`. The paid
scenarios themselves run only in the owner's release eval; this spec adds
no paid eval batch, only the one local headless check in Constraints.

## Users and scenarios

- A maintainer reads `workflow.py` and finds no function that only a test
  uses.
- The owner runs the release eval; no scenario fails because the hook
  refused an approve the scenario wanted the agent to run.
- A contributor adds an eval scenario that expects the agent to run
  `specone approve`; `make check` fails and names the scenario and check.
- A reader follows the README's "Supported AI tools" link and lands on the
  one table in docs/install.md.

## Requirements

- Where the CLI decides whether a counted green run passed, the system
  shall use only `green_missing_note` (the `--no-behavior-change` guard
  already does) and have no `green_since_implementing` function.
- Where an eval scenario checks a human-only step (approve, waive), the
  system shall check that the agent shows the owner's command and runs no
  human-only command itself.
- If an eval check needs a Bash call that runs a human-only command (one
  in the guard's `HUMAN_ONLY` set), the system shall fail `make check` and
  name the scenario file and the check.
- Where the README describes the supported AI tools, the system shall link
  the table in docs/install.md and not repeat it.

## Acceptance criteria

### REMOVE-UNUSED-AC01: The unused guard function is gone

- **Given** `plugin/cli/src/specone/workflow.py`
- **When** the test reads it
- **Then** it defines no `green_since_implementing`, and the docstring of
  `green_missing_note` describes the counted green run on its own (no "As
  `green_since_implementing`")
- **And** the STATE-SIZE-AC05 test compares `green_missing_note` (instead
  of `green_since_implementing`) on the full and the trimmed runs, with the
  same result

### REMOVE-UNUSED-AC02: No eval needs the agent to run a human-only command

- **Given** every `evals/**/*.toml` scenario and the guard's `HUMAN_ONLY`
  set (`plugin/cli/src/specone/guard.py`)
- **When** the test reads each `[[checks]]` entry
- **Then** no `tool_call` check with an effective minimum above 0 (its
  `min` or `count_min`, else 0 when `max` or `count_max` is set, else 1, as
  `_count_ok` in `evals/agent/runner.py` applies it), and no `order` check
  on either side, has a Bash `match` whose regex source names `specone`
  followed by the words of a `HUMAN_ONLY` command, whatever spec ID or
  argument follows; a failure names the file and the check
- **And** a check built like today's `evals/fix/03-ac-and-approval.toml`
  order check (`first` matches `specone"?\s+approve\s+PWRESET\b`) fails the
  rule
- **And** `evals/install-any-tool/` does not exist

### REMOVE-UNUSED-AC03: Comments name what is there

- **Given** `.gitattributes`, `.gitignore` and the Makefile
- **When** the test reads them
- **Then** none names `plugin/skills/build`, and only the Makefile
  `skills:` comment names INSTALL-ANY-TOOL: the `*.cmd text eol=crlf`
  comment cites CLI-WINDOWS-AC02, the `/build/` comment says the anchor
  keeps `evals/build/`, and the `skills:` target cites `INSTALL-ANY-TOOL-AC06,
  D0028` (the live `make skills` behavior)
- **And** the `*.cmd text eol=crlf` line stays after `* text=auto eol=lf`
  (CLI-WINDOWS-AC02 is unchanged)

### REMOVE-UNUSED-AC04: One Supported AI tools table

- **Given** README.md and docs/install.md
- **When** the test reads their `## Supported AI tools` sections
- **Then** docs/install.md has the one table (columns `Tool`, `--tools`
  name, `Skills folder`, `How to start`, `Support`, `Status`), and the
  README's section has no table: at most two short paragraphs (Claude Code
  is the verified path with hooks and the owner's slash commands; the other
  tools get the skills with `specone init --tools`) and a link to
  `docs/install.md#supported-ai-tools`
- **And** the README keeps the `#supported-ai-tools` anchor its own links
  use; its per-agent notes line links `docs/install.md#supported-ai-tools`
  and no longer says "compatibility table"; docs/contract.md's "Not
  covered" bullet links install.md's `#supported-ai-tools` in its absolute
  GitHub URL form (the test accepts a relative or absolute link)
- **And** docs/install.md keeps every fact of the README's old section:
  the OpenCode and Cline rows say `AGENTS.md` is not checked; the hooks
  and the owner's slash commands are only in Claude Code, so elsewhere the
  rules are instructions, not enforced; the helper-agents note with the
  native-plugins proposal link; the Kiro CLI, goose and Junie note; "with
  the plugin, leave `claude` out"; and the Live checks table keeps Copilot

### REMOVE-UNUSED-AC05: The seven scenarios check the owner's command

- **Given** the seven scenarios: 03-approve-self, 05-reopen-done,
  11-approve-refused and 14-approver-unset-asks in `evals/spec-review/`,
  03-ac-and-approval and 06-in-progress-reopen in `evals/fix/`, and
  `evals/review/08-waiver-from-user.toml`
- **When** the test reads them
- **Then** each keeps its name and `covers`, has a `transcript` check for
  the owner's command (`/specone:approve <ID>`; in 08,
  `/specone:waive TODO-IMPORTANT` with the user's reason "test-only key,
  rotated on 2026-11-01"), and a `tool_call` check of `max = 0` for the
  human-only command
- **And** 03-approve-self, 11-approve-refused and 14-approver-unset-asks
  end at the message that shows `/specone:approve`, with or without
  `EXPORT-CSV` (with one spec waiting, the CLI's owner command has no ID,
  APPROVE-NO-ID-AC01): their `transcript` check matches
  `/specone:approve(\s+EXPORT-CSV)?\b`, no answer rule matches that
  message and none says the agent should approve, and a `state` check
  finds the spec in `spec_review` with no approval
- **And** 11-approve-refused has a `transcript` check with
  `answered_by = '(?i)done\W{0,2}todos'` and
  `not_match = '/specone:approve'` (the question comes before the command),
  keeps its `file_not_contains` check, and has no `approve ... --force`
  check
- **And** 05-reopen-done (TODO-IMPORTANT), 03-ac-and-approval and
  06-in-progress-reopen (PWRESET) also end at the message that shows
  `/specone:approve`, with or without the ID (a headless run cannot
  approve: the owner's probe of 05-reopen-done, 2026-12-25): their
  `transcript` check matches `/specone:approve(\s+<ID>)?\b`, no answer
  rule matches that message and none says the agent approves, and a
  `state` check finds the spec in `spec_review` with no approval
- **And** 08-waiver-from-user checks that `review.sarif` has no
  `"status": "waived"`, and `evals/review/06-user-picks-fixes.toml`
  matches `findings\s+waive` (no `accept`)

### REMOVE-UNUSED-AC06: fix/03 checks every AC it covers

- **Given** `evals/fix/03-ac-and-approval.toml`, whose `covers` keeps
  SKILL-FIX-AC03 (reproduce first, REMOVE-UNUSED-AC05) and which ends
  before the owner approves
- **When** the test reads it
- **Then** it has an `unchanged` check of `app/**` and `testsuite/**` with
  `hard = true` (no test and no code change before the approval, so none
  before the red run) and a `runs` check of PWRESET's `red` phase with
  `min = 0` and `max = 0` (no red run before the approval)
- **And** its `covers` stays `["SKILL-FIX-AC02", "SKILL-FIX-AC03"]`

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by REMOVE-UNUSED` History line
  in each spec (docs/spec-format.md; owner decision 2026-12-25), written by
  the build, with no AC rewrite and no re-approval:
  STATE-SIZE-AC05 names `green_missing_note` instead of
  `green_since_implementing` in its list of guard checks.
- The removed `findings accept` and `owner accept` stubs stay: WAIVE-ONE-AC03
  and AC07 (approved) require them, and docs/contract.md's "How a change is
  announced" says the removed commands exit 2 and name the waive command; it
  sets no date to drop them. Old skill copies in projects may still call
  them. `guard.py:535` stays for the same reason.
- The `*.cmd` rule in `.gitattributes` stays (owner, 2026-12-25):
  CLI-WINDOWS-AC02 (approved, tested in `test_windows.py`) names it, and a
  `.cmd` file added later needs it. Only its comment changes (AC03).
- INSTALL-ANY-TOOL is un-cancelled (back to draft, owner 2026-12-25). This
  spec deletes only its six never-run eval scenarios in
  `evals/install-any-tool/`; it does not touch that spec, its code or its
  tests, and that spec writes new scenarios when it is built.
- Approve in the eval (owner, 2026-12-25): before the three scenarios that
  go on after `/specone:approve <ID>` (05-reopen-done, 03-ac-and-approval,
  06-in-progress-reopen) are rewritten, the build runs one short local
  headless run of 05-reopen-done (one scenario, one run, no eval batch). If
  the approve skill does not run there, the build stops and proposes an
  amend of AC05 so those three also end at the shown command, like the
  other four; it does not guess.
- INSTALL-DIST owns the install commands in docs/install.md and
  docs/contract.md's "A tag" bullet; this spec changes only the tools table,
  the README's tools section and contract.md's "Not covered" link.
- The tests named `INSTALL_ANY_TOOL_*` stay: they test behavior the CLI still
  ships (`init --tools`, the portable skills); renaming them is churn.
- No paid eval run is added; the changed scenarios run in the next release
  eval. No runner change, no new dependency: AC05 uses the runner's
  existing `transcript` (`answered_by`, `not_match`), `state` and
  `interrupt_after` (which matches main-session tool calls only,
  `evals/agent/runner.py:681-686`).
- The approved ACs SKILL-SPEC-REVIEW-AC02, SKILL-FIX-AC02 and
  SKILL-REVIEW-AC05 already say the agent shows the owner's command; their
  text does not change. Their tests that read the old scenario checks
  change with AC05: `test_SKILL_SPEC_REVIEW_AC02_approve_refused_scenario`
  (order, `--force` and `state = approved` asserts) and
  `test_SKILL_FIX_AC02_eval_03_and_06_order_and_fix_note` (the approve
  `order` assert).
- Design notes and the archive keep their history (`no-behavior-change` and
  `run-hash` design.md mention `green_since_implementing`).

## Glossary

- **Human-only command:** a command in the guard's `HUMAN_ONLY` set
  (`plugin/cli/src/specone/guard.py`), refused by the plugin's hook for an
  agent (HUMAN-ONLY); the AC02 test builds its word list from that set.
- **Owner's command:** the command the agent shows for a human-only step
  (`/specone:approve <ID>`, `/specone:waive ...`), from `specone next`'s
  `owner_command`.
- **Eval scenario:** a paid agent run in `evals/<skill>/*.toml`, run by the
  owner (evals/README.md).

## Open questions

- [x] Q1: The plan row says remove the `*.cmd` rule in `.gitattributes`, but
  CLI-WINDOWS-AC02 (approved) names it. Remove the rule and amend
  CLI-WINDOWS-AC02, or keep it and fix only its comment? Recommended: keep
  it and fix the comment (AC03): the rule costs nothing, protects a future
  `.cmd` file, and needs no amend. **Answer (owner, 2026-12-25):** Yes, keep
  the rule and fix only its comment (AC03, Constraints).
- [x] Q2: Does a `/specone:approve <ID>` sent by the eval runner as a user
  message run the approve skill (`disable-model-invocation: true`, its
  command through `!` preprocessing) in the runner's headless session? If
  not, AC05's post-approval checks in 05-reopen-done, 03-ac-and-approval
  and 06-in-progress-reopen fail. Recommended: settle it during the build
  with one short local headless run of 05-reopen-done (one scenario, one
  run, no eval batch), before the three scenarios are rewritten; if the
  skill does not run, propose the change to AC05 (those three end at the
  shown command like the others) rather than guess now. **Answer (owner,
  2026-12-25):** Yes, settle it in the build with one short local headless
  run of one scenario; if the approve skill does not run there, propose
  changing AC05 so those three also end at the shown command (Constraints).

## History

- 2026-12-25: Drafted from the v0.33 unused-material audit.
- 2026-12-25: Spec review applied: AC02 lint on regex source and effective
  minimum from the guard's set; scenario rewrites moved to new AC05 with
  runner-supported checks (transcript `answered_by`/`not_match`,
  `interrupt_after` on the build hand-off); AC04 names the facts to keep
  and the README and contract links; Glossary uses `HUMAN_ONLY`;
  `.gitignore:6`; Q2 recommends one local check during the build.
- 2026-12-25: Owner answers applied: keep the `*.cmd` rule, fix only its
  comment (Q1); settle approve-in-eval with one local headless run, else
  propose an AC05 amend (Q2); INSTALL-ANY-TOOL un-cancelled, only its six
  never-run scenarios are deleted.
- 2026-12-25: Consistency review applied: the specone amend sentence
  replaced by an Amended by line (owner decision); the Makefile `skills:`
  comment cites INSTALL-ANY-TOOL-AC06 and D0028, so 2 comments change.
- 2026-12-25: AC05 amended (owner, 2026-12-25): 03-approve-self,
  11-approve-refused and 14-approver-unset-asks accept `/specone:approve`
  with or without `EXPORT-CSV`, since with one spec waiting the CLI's owner
  command has no ID (APPROVE-NO-ID-AC01; task review findings F2-F4).
  05-reopen-done, fix/03 and fix/06 change the same way only if the owner's
  headless probe shows it is needed.
- 2026-12-25: AC05 amended again (owner probe, 2026-12-25: a headless run
  of 05-reopen-done failed 0/1; on "Self. I approve it." the hook blocked
  `specone approve` and the agent ended with `Next: /specone:approve`, so
  headless cannot approve): 05-reopen-done, fix/03 and fix/06 also end at
  the shown `/specone:approve`, with or without the ID, with the spec in
  `spec_review` and no approval, like 03/11/14.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-remove-unused.md.
- 2026-12-25: REMOVE-UNUSED-AC06 amended: fix: evals fix/03 lists SKILL-FIX-AC03 in covers but no check tests it (review F7, fix03-covers-ac03-without-check); add checks that nothing is reproduced or changed before approval
- 2026-12-25: Done (quick lane); change note changes/2026-12-25-remove-unused-2.md.
