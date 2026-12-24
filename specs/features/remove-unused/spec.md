---
id: REMOVE-UNUSED
title: Remove dead code, stale eval checks and drifted docs
status: draft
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
were drafts that never ran, and their spec (INSTALL-ANY-TOOL) is cancelled.
Seven paid eval scenarios still expect the agent to run `specone approve`
or `specone findings waive` itself, which the plugin's hook refuses since
HUMAN-ONLY, and which the approved skill ACs (SKILL-SPEC-REVIEW-AC02,
SKILL-FIX-AC02, SKILL-REVIEW-AC05) forbid: those scenarios cannot pass as
written. Two eval checks are stale: one forbids `approve --force` (it can
never fail once the agent runs no approve at all), one names the removed
`findings accept`. Three comments name a cancelled spec or a folder that
is gone. And the README and docs/install.md each keep a "Supported AI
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
| Eval scenarios of a cancelled spec | 6 (`evals/install-any-tool/`) | 0 |
| Eval checks that need the agent to run a human-only command | 7 scenarios | 0, by test |
| Comments naming a cancelled spec or a gone folder (`.gitattributes:5`, `.gitignore:7`, `Makefile:98`) | 3 | 0 |
| "Supported AI tools" tables | 2 (README, docs/install.md) | 1 (docs/install.md) |

How measured: this spec's tests (AC01 to AC04) in `make check`. The paid
scenarios themselves run only in the owner's release eval; this spec does
not add a paid run.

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
- If an eval check needs a Bash call that runs a human-only command
  (`approve`, `findings waive`, `findings accept`, `audit waive`, `owner`),
  the system shall fail `make check` and name the scenario file and the
  check.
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

- **Given** every `evals/**/*.toml` scenario
- **When** the test reads each `[[checks]]` entry
- **Then** no `tool_call` check whose `match` matches
  `specone approve EXPORT-CSV`, `specone findings waive X F1 --reason r`,
  `specone findings accept X F1`, `specone audit waive GHSA-x --reason r` or
  `specone owner approve X` has a `min` above 0, and no `order` check has
  such a Bash `match` on either side; a failure names the file and the check
- **And** `evals/install-any-tool/` does not exist
- **And** the seven scenarios keep their names and `covers`, and each
  checks the owner's command in the agent's message
  (`/specone:approve <ID>` in 03-approve-self, 05-reopen-done,
  11-approve-refused and 14-approver-unset-asks of `evals/spec-review/`,
  and 03-ac-and-approval and 06-in-progress-reopen of `evals/fix/`;
  `/specone:waive TODO-IMPORTANT` with the user's reason
  "test-only key, rotated on 2026-11-01" in `evals/review/08-waiver-from-user.toml`)
  with a `tool_call` check of `max = 0` for the human-only command
- **And** where a scenario's later checks need the approval (05-reopen-done,
  03-ac-and-approval, 06-in-progress-reopen), its user script answers the
  shown command with the owner's own `/specone:approve <ID>`, as a person
  approves; 03-approve-self, 11-approve-refused and 14-approver-unset-asks
  end at the shown command and check that the spec is still in
  `spec_review` with no approval (11-approve-refused also checks that the
  user's answer to the open question comes before the shown command);
  08-waiver-from-user checks that `review.sarif` has no
  `"status": "waived"` (the agent waived nothing)
- **And** 11-approve-refused has no `approve ... --force` check, and
  `evals/review/06-user-picks-fixes.toml` matches `findings\s+waive` (no
  `accept`)

### REMOVE-UNUSED-AC03: Comments name what is there

- **Given** `.gitattributes`, `.gitignore` and the Makefile
- **When** the test reads them
- **Then** none names `INSTALL-ANY-TOOL` or `plugin/skills/build`: the
  `*.cmd text eol=crlf` comment cites CLI-WINDOWS-AC02, the `/build/` comment
  says the anchor keeps `evals/build/`, and the `skills:` target cites D0028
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
  use, and docs/contract.md's "Not covered" bullet links
  docs/install.md#supported-ai-tools
- **And** every tool, status and note in the README's old table that the
  install.md table lacks is in install.md (or dropped as wrong), so no fact
  is lost

## Constraints and non-goals

- Amends one approved AC, through `specone amend STATE-SIZE-AC05 --source
  REMOVE-UNUSED` after this spec is approved (D0034, AMEND-PROOF):
  STATE-SIZE-AC05 names `green_missing_note` instead of
  `green_since_implementing` in its list of guard checks.
- The removed `findings accept` and `owner accept` stubs stay: WAIVE-ONE-AC03
  and AC07 (approved) require them, and docs/contract.md's "How a change is
  announced" says the removed commands exit 2 and name the waive command; it
  sets no date to drop them. Old skill copies in projects may still call
  them. `guard.py:535` stays for the same reason.
- The `*.cmd` rule in `.gitattributes` stays: CLI-WINDOWS-AC02 (approved,
  tested in `test_windows.py`) names it, and a `.cmd` file added later needs
  it. Only its comment changes (AC03).
- INSTALL-DIST owns the install commands in docs/install.md and
  docs/contract.md's "A tag" bullet; this spec changes only the tools table,
  the README's tools section and contract.md's "Not covered" link.
- The tests named `INSTALL_ANY_TOOL_*` stay: they test behavior the CLI still
  ships (`init --tools`, the portable skills); renaming them is churn.
- No paid eval run is added; the changed scenarios run in the next release
  eval. No runner change, no new dependency.
- Design notes and the archive keep their history (`no-behavior-change` and
  `run-hash` design.md mention `green_since_implementing`).

## Glossary

- **Human-only command:** a CLI command only a person runs, refused by the
  plugin's hook for an agent (HUMAN-ONLY): `approve`, `findings waive`,
  `audit waive`, `owner`, the removed `findings accept`.
- **Owner's command:** the command the agent shows for a human-only step
  (`/specone:approve <ID>`, `/specone:waive ...`), from `specone next`'s
  `owner_command`.
- **Eval scenario:** a paid agent run in `evals/<skill>/*.toml`, run by the
  owner (evals/README.md).

## Open questions

- Q1: The plan row says remove the `*.cmd` rule in `.gitattributes`, but
  CLI-WINDOWS-AC02 (approved) names it. Remove the rule and amend
  CLI-WINDOWS-AC02, or keep it and fix only its comment? Recommended: keep
  it and fix the comment (AC03): the rule costs nothing, protects a future
  `.cmd` file, and needs no amend.
- Q2: Does a `/specone:approve <ID>` sent by the eval runner as a user
  message run the approve skill in the runner's headless session?
  Recommended: yes, user-invoked skills run there; check it once in the
  next release eval, and if it does not, end those three scenarios at the
  shown command and drop their post-approval checks.

## History

- 2026-12-25: Drafted from the v0.33 unused-material audit.
