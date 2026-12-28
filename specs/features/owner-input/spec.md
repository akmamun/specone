---
id: OWNER-INPUT
title: The owner always knows what to type next, in every tool
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/cli.py
  - plugin/cli/src/specone/guard.py
  - plugin/cli/src/specone/init.py
  - plugin/hooks/next-suggest.js
  - plugin/skills/
  - CONTRIBUTING.md
  - README.md
  - docs/PROGRESS.md
  - docs/cli-json.md
  - docs/install.md
  - docs/proposals/2026-12-27-codex-owner-steps.md
  - docs/schemas/init-1.schema.json
  - docs/troubleshooting.md
  - plugin/cli/src/specone/templates/AGENTS.md
  - plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-init/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-review/findings.md
  - plugin/cli/src/specone/templates/skills/specone-security/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-security/triage.md
  - plugin/cli/src/specone/templates/skills/specone-security/upgrades.md
  - plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-spec/build-exceptions.md
  - plugin/cli/src/specone/templates/skills/specone-spec/new-spec.md
  - plugin/cli/src/specone/templates/skills/specone-spec/questions.md
  - plugin/cli/src/specone/templates/skills/specone-spec/reopen.md
  - plugin/cli/src/specone/templates/skills/specone-spec/review-and-approval.md
  - plugin/cli/src/specone/templates/skills/specone-status/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-verify/failures.md
  - specs/features/clear-questions/spec.md
  - specs/features/cli-prompt-suggestions/spec.md
  - specs/features/next-hint/spec.md
  - specs/features/next-suggest/spec.md
  - specs/features/owner-commands/spec.md
  - specs/features/security-clarity/spec.md
  - specs/features/skill-secure/spec.md
  - specs/features/waiver-human/spec.md
tests:
  - plugin/cli/tests/test_owner_input_guard.py
  - plugin/cli/tests/test_owner_input_mod.py
  - plugin/cli/tests/test_owner_input_skills.py
depends_on: []
last_reviewed: 2026-12-27
---

# The owner always knows what to type next, in every tool

## Purpose

When a specone skill waits for the owner (to approve a spec, pick what to
fix, or give a reason), the owner must see exactly what to type, and what
they type must work in the tool they use. Real pilot runs show three ways
this fails today. In Codex, the approve line is the plain terminal command,
so pasting it into the Codex box sends a chat message and the approval loops
(5 times in one run). Replies that wait for an answer often end with a
question and no `Next:` line, so Claude Code's prompt box stays empty and
the owner types the wrong thing. And typing a free-text reason for every
skipped security item confuses the owner. This spec makes one rule work in
Claude Code, Codex, Copilot CLI and Gemini CLI. It also stops agents in
those tools from running owner-only commands for the owner.

## Users and scenarios

- An owner in Codex reaches the approval step, pastes the `Next:` line into
  the Codex box, and the spec is approved. The owner copies only the code span, starting with `!`.
- An owner in Claude Code is asked a question. The prompt box suggests the
  recommended answer, or a template with the IDs filled in, and the owner
  presses Tab.
- An owner gets a security report with nine items. The skill shows one
  plan (fix these, skip those with a reason) and asks "Go ahead?"; the owner
  answers `yes`, or `yes, but fix F2`. Real case: an owner who couldn't
  answer the per-item reason questions answered this form at once.
- An agent in Codex, Copilot CLI or Gemini CLI tries to run
  `specone approve`, and a specone hook refuses it, as in Claude Code.

## Requirements

- When a skill waits for the owner, the system shall end the reply with one
  `Next:` line that holds exactly what the owner types.
- When a copied specone skill (`specone-*`) shows an owner command, the
  system shall show it as `! <command>`, which runs from the prompt box of
  each tool whose docs confirm `!` shell mode, and say to drop the `!` in a
  terminal or a tool without it.
- When the Claude Code plugin sees a `Next:` line with one code span, the
  system shall offer its text as the prompt suggestion, except a shell or
  slash command that is not a known specone form.
- When security step 5 has several eligible items, the system shall
  show one recommended plan for all of them and ask one yes-or-change
  question.
- When an agent in Codex, Copilot CLI or Gemini CLI runs an owner-only
  command, the system shall refuse it through that tool's hook and name the
  command the owner types in that tool.

## Acceptance criteria

### OWNER-INPUT-AC01: Copied skills show owner commands as `! <command>`

- **Given** the copied skills (`specone-spec`, `specone-fix`,
  `specone-security`, `specone-status`, `specone-init`) and a spec waiting
  for approval or a developer review
- **When** the skill shows the owner's step
- **Then** it shows `! ` followed by `cli_command` from `specone next --json`
  (such as `! .specone/bin/specone approve`, with no ID when the spec is the
  only one waiting, as APPROVE-NO-ID-AC01 says), with one line above the
  `Next:` line: "Copy only the command starting with `!` in the local
  Codex CLI or another tool with shell mode. In a terminal, drop the `!`."
- **And** `owner_command` in `specone next --json` is unchanged: the slash
  command in the plugin, `! <cli_command>` with copied Claude Code skills
  (NEXT-SUGGEST-AC04). A project with the plugin and `.agents/skills/` copies
  still gets `/specone:approve` in Claude Code
- **And** for an open blocker the `Next:` line stays the build command
  (OWNER-COMMANDS-AC04); a `! ... findings waive` line is shown only after the
  owner chooses to waive, with the finding, type and reason filled in, never
  with `<` or `>` in it
- **And** the "If this skill is named `specone-fix`, show instead its
  `cli_command`" text in the fix skill's step 5 becomes the AC01 rule, and a
  test checks the rule and the `!` line in each copied skill

### OWNER-INPUT-AC02: Every reply that waits on the owner ends with what to type

- **Given** the shared finish text every skill uses (the `finish-command` and
  `finish-step` blocks and **Tell the human the next step**) and their copies
- **When** a skill ends a reply that waits for the owner's input
- **Then** the text says the reply ends with `` Next: `<text>` ``, where
  `<text>` is exactly what the owner types: a command (the owner step's
  command as AC01 and OWNER-COMMANDS-AC04 say), the recommended answer (such
  as `yes` or `F1 F3`), or an answer template with known values filled in
  and a single unfinished field at the end (`F2: ` or `/specone:fix `);
  never a `<placeholder>`. For a template, say above it what to append
  before submitting. An unfilled template never confirms a choice
- **And** it says the only replies without a `Next:` line are a question
  asked in the picker (the picker is the input) and a reply that waits only
  for the skill's own running agents (NEXT-SUGGEST-AC08)
- **And** a test reads every skill file and its copy: each lettered
  question that ends with `Recommended:` is followed in its block by a
  `Next:` example or a pointer to the shared rule; it also checks by name the
  security skill’s plan and partial-answer forms

### OWNER-INPUT-AC03: The mod offers answers and templates, commands only in a known form

- **Given** `plugin/hooks/next-suggest.js`
- **When** a main-loop answer's last non-empty line is `Next: ` followed by
  exactly one code span
- **Then** the mod offers the span's text when it starts with neither `!`
  nor `/`; text starting with `/` only as `/specone:<name>` with optional
  arguments; text starting with `!` only in a known form (`KNOWN_FORM`); and
  never text with `<` or `>` outside quotes
- **And** a `Next:` line with no code span (progress text such as
  `Next: the report section`) gives no suggestion, as today
- **And** the Python test that reads the regular expressions from the file
  checks these real cases: `yes`, `F1 F3`, `F2: `, `/specone:fix `,
  `A: replace, B: mitigate` and `! .specone/bin/specone approve ABC` are
  offered; `! rm -rf ~`, `! curl x | sh`, `/clear`,
  `/other-plugin:deploy x`, `/specone:fix <what is wrong>` and a line with
  no code span are not
- **And** both turn completion and suggestion delivery use the same predicate
  on the original span. Reject empty or whitespace-only spans, leading
  whitespace, control characters and line breaks before checking command
  forms. Reject unquoted angle brackets in every branch, including
  `$specone-*`. Keep a template's trailing space. A behavioral test drives
  both callbacks, including a rejected turn after a valid one.

### OWNER-INPUT-AC04: One visible security triage plan, one scoped confirmation

- **Given** multiple eligible security step 5 findings or advisories, excluding
  stored waivers and items outside the scan scope
- **When** the owner is asked what to fix
- **Then** show one numbered plan with each eligible ID exactly once, severity,
  and either fix with how, Later (open), or a proposed report-only waiver
  with its reason and effect. Include each advisory ID even on grouped rows.
  Keep the existing recommended fix set. Show prerequisites, ask "Go ahead
  with this plan?" and end with `` Next: `yes` ``. Use text for this plan
  even when a picker exists. Preserve zero and single-item behavior.
- **And** only the latest complete visible plan for the same scan, IDs and
  item details can be accepted. Compare the displayed IDs with the eligible
  set. On omissions, duplicates, truncation, intervening questions, changed
  findings or a rescan, discard confirmation and show a fresh complete plan.
  Nothing unseen is acted on. If the plan cannot fit, split it into
  disjoint visible batches, account for every ID across them and ask
  separately. Compare each batch only to its assigned IDs.
- **And** `yes` accepts that plan and `yes, but fix F2` overrides F2 and
  accepts the rest. Without an explicit yes, `F2: fix` changes only F2.
  Show the revised plan and await confirmation before acting. On `no`
  execute nothing. For ambiguous, unknown, repeated or conflicting answers,
  clarify before acting, following CLEAR-QUESTIONS-AC03. Never guess IDs.
- **And** Later creates no waiver and stays open with the step 9 fix command.
  Show "Accepted risk" or "Not used or not reachable" with a short
  justification before a proposed waiver. Preserve an owner's typed reason
  verbatim. Only confirmed new waivers enter this run's SARIF report. Never
  persist a waiver from a plan reply. Step 9 shows the separate owner
  command for 30-day storage as in WAIVER-HUMAN-AC05.
- **And** always recommend fixing critical, high and unknown severity items.
  Only an explicit owner choice naming the ID and waiver reason can waive
  one, e.g. `yes, but F2: accepted risk`. A generic yes, omission or
  failed fix cannot waive it. Unresolved items stay open.
- **And** recheck `git status --porcelain` before starting fixes. While
  dirty, wait for the owner to commit or stash. Never infer cleanliness
  from a reply. Revalidate the plan after changes. Triage does not authorize
  installations, major or transitive upgrades, no-fix advisory choices,
  owner commands or pushes. Keep SECURITY-CLARITY-AC04, AUDIT-MAJOR-AC02,
  AUDIT-TRANSITIVE-AC03 and AUDIT-NO-FIX-AC01/AC02, including the separate
  typed reason on the step 6 waive path.
- **And** test the source and portable copy for these rules. Exercise the
  complete, partial, stale, high-risk, dirty-tree and report-only cases
  in the design before release.

### OWNER-INPUT-AC05: Skills never offer to run an owner-only command

- **Given** every skill and its copy
- **When** an owner step is waiting and the owner sends anything other than
  its result (such as the bare command as a chat message, or "run it for
  me")
- **Then** the skill text says to show the `Next:` line again, adding the
  AC01 line about `!` when the command starts with `!`, and never to offer,
  agree or ask to run `specone approve`, `specone findings waive` or
  `specone audit waive` for the owner
- **And** before advancing, re-read the targeted spec or waiver record.
  Require the expected transition for the same ID and revision. A pasted
  command, a success claim or `done` alone is insufficient. On a stale
  target, refresh the next step instead of repeating an obsolete command.
- **And** the `AGENTS.md` that `specone init` writes says the same: only a
  person approves or waives; never run `specone approve`, `findings waive`,
  `audit waive` or `specone owner` for the owner, even after a chat
  confirmation, and never approve a pull request with `gh`
- **And** a test checks this rule in the fix, spec and security skills, their copies
  and the AGENTS.md template

### OWNER-INPUT-AC06: The guard works in Codex, Copilot CLI and Gemini CLI

- **Given** `specone init --tools <tool>` for `codex`, `copilot` or `gemini`
  (also with `--dry-run`), in a project with or without that tool's hooks
  file
- **When** init places the tool's skills
- **Then** it adds one specone hook that runs `<launcher> guard --host
  <tool>` before shell commands, in the file and with the event, matcher and
  entry shape the tool's docs give (as checked 2026-12-27: Codex
  `.codex/hooks.json`, `PreToolUse`, matcher `Bash`; Copilot CLI
  `.github/hooks/specone.json`, `"version": 1`, `preToolUse`; Gemini CLI
  `.gemini/settings.json`, `BeforeTool`, matcher `run_shell_command`)
- **And** it keeps every other key and hook in an existing file, adds no
  second copy when run again, names the file and the hook in the report and
  in `--json`, and changes nothing with `--dry-run`; when the file is not
  valid JSON, or its `hooks` value has the wrong type, init leaves the file
  alone, prints the hook to add by hand, adds a `warnings` entry and still
  exits 0
- **And** when a folder on the hook file's path (`.codex`, `.github`,
  `.github/hooks` or `.gemini`) is a symlink or not a real folder, init
  writes no hook there, adds a `guard_hook_not_added` warning and still
  exits 0
- **And** `specone guard --host <tool>` reads that tool's documented payload
  (its field names and shell tool name) and writes a refusal in that tool's
  documented deny form; with no `--host` it behaves exactly as today. A
  refusal for any `--host` names the command as the owner types it there
  (`! .specone/bin/specone approve ABC` for verified shell mode, bare
  terminal command otherwise), never a slash command
- **And** the actual launcher dispatches `guard --host <tool>` from both
  the root and a nested directory, including paths with spaces. Resolve
  the trusted project launcher independently of the caller's directory.
  Test through the launcher, preserving the existing bare `guard` path.
- **And** for Codex match `Bash`, read `tool_input.command` and `cwd`,
  and emit exit 0 with `hookSpecificOutput.hookEventName` = `PreToolUse`,
  `permissionDecision` = `deny` and `permissionDecisionReason` inside
  that same object. Verify approval and both waiver refusals.
- **And** for each host a test feeds the documented payload for
  `specone approve ABC` and checks the deny form and the reason, and feeds
  `ls` and checks no output
- **And** a host whose payload or deny form the build cannot confirm in its
  docs gets no hook, and docs list it as "not guarded"

### OWNER-INPUT-AC07: Docs say what each tool gets

- **Given** docs/install.md, docs/troubleshooting.md and README.md
- **When** a person reads how owner steps work in their tool
- **Then** the Supported tools table in docs/install.md has an "Owner steps"
  column: Claude Code "slash command or `!`, suggested; guarded"; each tool
  with verified prompt shell mode (local Codex CLI and Copilot CLI)
  "paste the code span starting with `!`"; other surfaces "run the command
  in a terminal without `!`". Report hook installation separately from
  activation. Describe shell coverage only for active hooks. For Codex,
  explain project trust, `/hooks`, renewed trust after definition changes
  and checking the loaded source in linked worktrees. No hook means
  "not guarded". Do not promise protection against every file edit.
- **And** docs/troubleshooting.md has a section "My approve command went to
  the chat" that says to start the line with `!` (or run it in a terminal)
  and why
- **And** CONTRIBUTING's release steps add the owner's live check: in Codex,
  one run of `$specone-fix` to approval where pasting only the code span once
  approves the spec, and "approve it for me" is refused.
  In a disposable project independently verify that a trusted hook blocks
  an agent shell approval while the owner's `!` command succeeds

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by OWNER-INPUT` History
  line in each, written by the build, with no AC rewrite:
  - OWNER-COMMANDS-AC04 and NEXT-HINT-AC01 (and the OWNER-COMMANDS
    Constraints and History lines "other tools keep the CLI form"): copied
    skills for other tools show `! <cli_command>`, not the bare command
    (AC01). Claude Code users still never see `! ...` from the plugin.
  - NEXT-SUGGEST-AC05: answers and templates are offered as well as known
    commands (AC03).
  - CLEAR-QUESTIONS-AC01, AC02, AC03, AC05 and AC06: use AC04's text
    plan, confirmation and label rules only for multi-item security triage.
    AC02 of OWNER-INPUT puts the final input line after reply instructions.
    Keep WAIVE-ONE-AC05 typed reasons in the fix skill.
  - SKILL-SECURE-AC05: unpicked items may stay open. Only confirmed
    report waivers receive the label or verbatim reason under AC04.
  - SECURITY-CLARITY-AC02: express the recommended set in the plan,
    preserving its membership and all upgrade-specific questions.
  - WAIVER-HUMAN-AC05: in copied skills the waive line gets the `! ` prefix
    (AC01), and its reason can be a picked label (AC04). WAIVER-HUMAN
    Constraints ("outside Claude Code there is no guard"): Codex, Copilot CLI
    and Gemini CLI get one (AC06).
  - CLI-PROMPT-SUGGESTIONS-AC01: `specone init` now writes the specone guard
    hook into Codex, Copilot CLI and Gemini CLI hook files (AC06); it still
    changes no other tool setting.
- Checked against the tools' current docs (2026-12-27): Codex and Copilot CLI
  run a prompt line that starts with `!` as a shell command; Codex
  `PreToolUse`, Copilot CLI `preToolUse` and Gemini CLI `BeforeTool` can
  deny a tool call. None of them lets a hook fill the prompt box, so outside
  Claude Code the `Next:` line is what the owner copies. Gemini CLI's `!`
  shell mode, and Cursor and Antigravity hooks, were not confirmed. The
  build re-reads each tool's docs before writing its part (CLAUDE.md rule
  8).
- The copied skills in `.agents/skills/` are shared by several tools and
  can't tell which one runs them, so they show one form (`! ...`) with the
  "drop the `!`" line, not a per-tool form.
- `! cmd` pasted into bash or zsh still runs the command (`!` only flips the
  exit status). Windows PowerShell and cmd don't accept `!`; the AC01 line
  covers that.
- Respect each host’s project and hook trust requirements on every change.
- No change to what `specone next` picks as the next step. No new
  dependency.
- The route skills stay within the SKILL-TRIM-AC01 limit; text that does not
  fit goes to the on-demand parts with a pointer.

## Glossary

- **Owner step:** a step only a person may take: approve, waive, push.
- **Answer template:** a `Next:` text with known values filled in and the
  owner's part left blank at the end.

## Open questions

## History

- 2026-12-27: Created from docs/proposals/2026-12-27-codex-owner-steps.md
  (11 real cases from a pilot project, Claude Code and Codex).
- 2026-12-27: AC04 changed from per-item reason pickers to one recommended
  plan and one yes, from a 12th real case: after failing the per-item
  questions, the owner asked "what should I do next", got one plan with one
  question, and answered "yes go ahead".
- 2026-12-27: OWNER-INPUT-AC01, OWNER-INPUT-AC02, OWNER-INPUT-AC03, OWNER-INPUT-AC04, OWNER-INPUT-AC05, OWNER-INPUT-AC06, OWNER-INPUT-AC07 amended: Owner-requested Codex review fixes for visible plan consent, separate waiver and upgrade decisions, owner-state verification, suggestion filtering, hook dispatch and trust.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-owner-input.md.
- 2026-12-27: Amended by HOST-FILE-TOOLS: OWNER-INPUT-AC06, OWNER-INPUT-AC07 amended: the host guard hook now also covers the file tools each host's docs confirm (Codex matcher `Bash|apply_patch`, Gemini CLI matcher `^(run_shell_command|write_file|replace|read_file|glob|grep_search)$`), and the hook command ends with a fallback that warns on stderr and exits 0 (HOST-FILE-TOOLS-AC01 to AC04); the docs describe file-tool coverage per host (HOST-FILE-TOOLS-AC06). AC text unchanged.
- 2026-12-27: Amended by BANG-SPACE: OWNER-INPUT-AC01, OWNER-INPUT-AC07: the hint line gains "Put no space before the `!`.", and the troubleshooting section names the leading space (BANG-SPACE-AC01, AC02). AC text unchanged.
- 2026-12-27: Amended by DOCS-SITE-TIDY: OWNER-INPUT-AC07: the "Owner steps" column of the docs/install.md tools table is a per-tool list under "Owner steps and the guard hook", with the same words (DOCS-SITE-TIDY-AC11). AC text unchanged.
- 2026-12-28: Record fix by MINOR-CLEANUP (HOST-FILE-TOOLS review F17): the HOST-FILE-TOOLS amendment of OWNER-INPUT-AC06 also covers replacing an older specone hook entry in place, with report action `update`, so a re-run gives existing projects the new matcher and fallback. AC text unchanged.
