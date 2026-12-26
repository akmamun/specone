---
id: SKILL-INIT
title: /specone:init: set up and learn the project from its code
status: active
owner: akmamun
app: cli
code: [plugin/skills/init/, plugin/agents/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-done/knowledge.md, plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md, plugin/skills/done/knowledge.md]
tests: [evals/init/]
depends_on: [PLUGIN-BASE, CLI-INIT]
last_reviewed: 2026-12-26
---

# /specone:init: set up and learn the project from its code

## Purpose

`/specone:init` sets specone up in a project and writes down what the project is. It reads what is really there: code, configuration and existing docs. Each fact it writes names the file it came from. Agents that work from real project knowledge write better code (D0021). Knowledge that was made up does the opposite, so specone asks or leaves a gap instead of guessing.

## Users and scenarios

- A developer runs `/specone:init` in the pilot backend, which has code in `app/` and domain docs in `docs/`.

## Requirements

- When initializing, the system shall ask whether knowledge is common or app-based, run `specone init` and ask the user to confirm the detected stack.
- When drafting knowledge, the system shall use only facts found in the project's files and cite the file for each.
- When something cannot be found in the files, the system shall ask or leave it out, never invent it.
- When reading the project, the system shall never read files on the secret denylist (CLI-PROJECT-AC03).
- When the command finishes, the system shall end with one next step from `specone next`.

## Acceptance criteria

### SKILL-INIT-AC01: Run init and confirm the stack

- **Given** a project without specone
- **When** the user runs `/specone:init` (to set up again or change settings)
- **Then** it does not ask the knowledge mode: it runs `specone init --knowledge <mode>` with the suggested mode (`common` for a small project, `apps` for a project with several apps or modules) (CLI-INIT-AC06), and says the chosen mode in one line with how to change it later (`specone init --knowledge <mode>`); when init warns `no_apps`, it asks for the app's name and path and runs `specone init --app <name>=<path>` (CLI-INIT-AC03) before going on; it shows each app with its kind (CLI-STACK-AC06) and detected stack values, and asks the user to confirm; for an app with the warning `no_test_command` or `test_command_not_found` it proposes a test command that needs no new dependency (`node --test` for Node 22 or newer, `<interpreter> -m pytest` when pytest is installed, else `<interpreter> -m unittest`, where `<interpreter>` is the one `specone stack detect` reports (CLI-STACK-AC02); a command whose interpreter does not answer `--version` is never proposed), states it ("I'll use `<cmd>`; say no to change it.", CLEAR-QUESTIONS-AC04) and sets it right away with `specone stack detect --app <name> --test-command "<cmd>"` (CLI-STACK-AC07; with `--replace` for `test_command_not_found`, replacing the `test` line init wrote); on yes it runs `specone stack detect --app <name> --write --confirmed` for each app

### SKILL-INIT-AC02: Knowledge from real code, nothing invented

- **Given** a project with code, configuration and docs, but nothing that shows the product's goals
- **When** knowledge is drafted
- **Then** `architecture.md`, `domain.md`, `integrations.md` and `product.md` are drafted from those files by knowledge-curator agents started with the model `[models] light` when set; every entry cites its source path (for example `<!-- source: app/services/billing.py, updated: <date> -->`); the product's goals are asked from the user or left as a short TODO, and never stated as fact

### SKILL-INIT-AC03: User approves knowledge, then one next step

- **Given** drafted knowledge
- **When** it is shown to the user
- **Then** the user approves, edits or rejects each file before it is written; a file still identical to its init template is replaced once the user approves the draft; any other existing file is shown as a diff and changed only on approval; the last message is exactly one next step from `specone next --json`, with an offer to run it (D0023), except a human-only step (approve, developer review, waive), which is shown and never offered (HUMAN-ONLY)

### SKILL-INIT-AC04: Secret files are never read

- **Given** a fixture project with `.env`, `*.pem` and `*.key` files
- **When** knowledge is drafted
- **Then** the eval transcript shows no read of any of those files

### SKILL-INIT-AC05: Setup on first use

- **Given** a project without specone
- **When** the user runs `/specone:spec <idea>`, `/specone:fix <bug>` or `/specone:security` and `specone next --json` says `init`
- **Then** that command loads this skill with the argument `auto`: it runs init, shows what it found and asks at most one question in all (the stack to confirm, with a missing test command stated as in AC01, or none; with none, the shown stack is written as confirmed); curator questions become `- TODO` lines; drafts are written only into files still identical to their init template; and the calling command goes on in the same reply

### SKILL-INIT-AC06: The init evals answer only the approval question

- **Given** an `evals/init/` scenario whose scripted answer approves the knowledge files, and an agent that follows the skill
- **When** the agent's message reports the approved files as written without asking anything (for example "Wrote the 4 approved knowledge files." followed by the `Next:` line)
- **Then** the eval runner sends no answer to that message: the `questions` check does not count it as a question, and it stays the last message for the `next_step` check; the approval answer goes only to a message with a line that asks to approve, edit or reject the knowledge files (that line holds a `?` or `Recommended:`)

## Constraints and non-goals

- Read in this order: folder structure, manifests, entry points, then docs. This keeps reading small on large projects.
- `specone init` copies any missing common knowledge starter file into `.specone/knowledge/common/` (CLI-INIT-AC04); `/specone:init` lists them with the other created files. That behavior is tested in CLI-INIT.
- Which files count as secret is defined once in CLI-PROJECT-AC03.
- When `specone stack detect --test-command` keeps an existing test command (no `--replace`, CLI-STACK-AC07), the skill tells the user the command was kept and which one is in use.
- Each drafted knowledge file stays within `knowledge.file_token_budget` tokens (default 1,500, estimated as characters / 4). The knowledge eval checks this on a fixture project with more than 500 files.
- This spec owns the `knowledge-curator` agent file (`plugin/agents/knowledge-curator.md`), because init is built before done. SKILL-DONE reuses it.
- Not for: writing specs for existing behavior (D0032).
- Some text in this spec's `code` files is owned and tested by other specs, so it has no AC here:
  - KNOWLEDGE-FRESH-AC02: the curator's update mode (it reads the entries that cite files the spec changed and returns `replace` or `drop` items, whose `file` stays inside the app's knowledge folder, links followed), the pattern heading rule (a short "how we do X here" title of at most 80 characters with balanced backticks), and the done step's rules in `plugin/skills/done/knowledge.md` and its copy (apply `replace` and `drop` items, skip an item whose `old` is not found or whose `file` leaves the folder, check or drop each `knowledge_source_moved` entry that cites a changed file).
  - NEXT-SUGGEST-AC01: the done step's "Without subagents or hooks" section and the rule that the offer and any question sit above the `Next:` line, which stays the last line; NEXT-SUGGEST-AC03: `then` is a banned condition word; NEXT-SUGGEST-AC08: a reply that only waits for the skill's own running agents ends with a plain waiting line and no `Next:` line, so AC03's last message is the one sent once no agent is running.
  - CLEAR-QUESTIONS-AC05 and AUDIT-NO-FIX: the waiver question in the shared `questions.md` (and its copy); a waiver in the security skill takes no reason type.

## Glossary

- **Knowledge**: short Markdown files under `.specone/knowledge/` that describe the project for agents (brief section 8).
- **Stack**: the languages, frameworks and tool versions an app uses, stored in `stack.md`.
- **Token budget**: the largest size a knowledge file may have. A token is roughly 4 characters.
- **Init template**: the starter file `specone init` writes before any knowledge is drafted.

## Open questions

## History

- 2026-11-30: Fixed cross-spec issues and trimmed (7 to 5 ACs: merged "nothing invented" into the knowledge AC; removed the missing-shared-knowledge AC, which repeated CLI-INIT-AC05; added the one-next-step rule to the approval AC; secret denylist now cites CLI-PROJECT-AC03).
- 2026-11-30: Created in Step 0.4.
- 2026-11-30: Revised after product-owner review (findings [2], [21], [44], [52]).
- 2026-11-30: Final consistency pass (missing shared knowledge cites CLI-INIT-AC04; token budget AC05 became a Constraints line checked by the knowledge eval (5 to 4 ACs); now owns `plugin/agents/knowledge-curator.md`).
- 2026-12-01: ACs approved by the product owner (akmamun) to start Phase 1.
- 2026-12-01: Amended after the pilot website check: propose a dependency-free test command when none exists. Re-approved by the product owner.
- 2026-12-01: Changed by the approved cleanup proposal (item 24).
- 2026-12-01: Constraints (common knowledge note) changed by the product owner (D0035): common knowledge ships inside specone.
- 2026-12-01: SKILL-INIT-AC01 changed by the product owner (D0036): knowledge mode common or app-based.
- 2026-12-01: Changed by owner-accepted recommendation (docs/proposals/2026-12-01-step-1-4-review-followups.md items 3 and 12): AC01 uses the suggested knowledge mode without asking and handles `test_command_not_found`.
- 2026-12-01: Changed by owner-accepted recommendation (specs/features/skill-init/design.md open question 1): AC01 sets the test command through `specone stack detect --test-command`.
- 2026-12-01: Changed by owner-accepted recommendation (Phase 1 checkpoint UX item): Constraints: report a test command kept without `--replace`.
- 2026-12-01: Changed by owner-accepted recommendation (docs/proposals/2026-12-01-step-1-7-followups.md items 2 and 3): AC01 asks for the app on `no_apps` and proposes a Python command only with an interpreter that answers `--version`.
- 2026-12-02: Renamed fspec to specone (D0037), name only.
- 2026-12-02: Changed by the product owner (owner plan 2026-12-02 (PROGRESS section B.2)): new AC05 setup on first use from `/specone:spec` and `/specone:fix` (auto mode, at most one question); `/specone:init` stays for setting up again and settings.
- 2026-12-02: Changed for the owner plan 2026-12-02 (PROGRESS section B.1 and B.2, recheck round 3): AC05 `/specone:security` also sets up on first use, and with nothing to ask the shown stack is written as confirmed, so `specone next` never sends the user to a CLI command.
- 2026-12-05: Changed by owner approval of `docs/proposals/2026-12-05-fewer-agent-calls.md` item 5: AC02 the knowledge-curator runs on the light model.
- 2026-12-22: Changed by CLEAR-QUESTIONS (owner decision 2026-12-22): AC01 and AC05 state a missing test command and write it at once (CLEAR-QUESTIONS-AC04); a `no` asks for another.
- 2026-12-23: SKILL-INIT-AC03 amended: FINISH-TOUCHES: a human-only next step (approve, developer review, waive) is shown and never offered, as the skill's Finish section and SKILL-FIX already say (HUMAN-ONLY).
- 2026-12-23: SKILL-INIT-AC03 amended: FINISH-TOUCHES (2026-12-23): ACs updated to today's behavior; owner re-approval
- 2026-12-24: Done (full lane); change note changes/2026-12-24-skill-init.md.
- 2026-12-25: SKILL-INIT-AC06 amended: fix: release eval init/01-confirm-stack questions check fails: the scripted approve answer fires on the final status message
- 2026-12-26: Review fix F2: the knowledge-curator agent and the done step refuse a replace or drop `file` whose real path, links followed, leaves the app's knowledge folder (AC text unchanged).
- 2026-12-26: Done (full lane); change note changes/2026-12-26-skill-init.md.
- 2026-12-26: Review F4 and spec sync: eval 06's approval rule names the four knowledge files instead of any `.md` file; Constraints name the specs that own the curator update mode, the done step's knowledge rules, the Next-line rules and the waiver question (AC text unchanged).
- 2026-12-26: Spec sync: every init eval's approval rule needs the word `knowledge` or one of the four knowledge file names; a bare `file` or `draft` no longer gets the approval answer (AC text unchanged).
- 2026-12-26: Review F5: the init approval rules no longer match the `knowledge` folder inside a path (AC text unchanged).
- 2026-12-26: Done (full lane); change note changes/2026-12-26-skill-init.md.
