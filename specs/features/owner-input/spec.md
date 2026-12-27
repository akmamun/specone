---
id: OWNER-INPUT
title: The owner always knows what to type next, in every tool
status: draft
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/context.py
  - plugin/cli/src/specone/guard.py
  - plugin/cli/src/specone/init.py
  - plugin/hooks/next-suggest.js
  - plugin/skills/
tests:
  - plugin/cli/tests/test_owner_input.py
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
  the Codex box, and the spec is approved.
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
- When a skill needs the owner's choice on several items, the system shall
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
  `Next:` line: "The `!` makes your tool run it as a shell command; in a
  terminal, or a tool without `!`, drop it."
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
  and the owner's part left blank at the end (`F2: ; F3: `,
  `/specone:fix `); never a `<placeholder>`
- **And** it says the only replies without a `Next:` line are a question
  asked in the picker (the picker is the input) and a reply that waits only
  for the skill's own running agents (NEXT-SUGGEST-AC08)
- **And** a test reads every skill file and its copy: each lettered
  question that ends with `Recommended:` is followed in its block by a
  `Next:` example or a pointer to the shared rule; it also checks by name the
  security skill's "Which should I fix?" text form and the skip-reason form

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
  checks these real cases: `yes`, `F1 F3`, `F2: b, F3: `, `/specone:fix `,
  `A: replace, B: mitigate` and `! .specone/bin/specone approve ABC` are
  offered; `! rm -rf ~`, `! curl x | sh`, `/clear`,
  `/other-plugin:deploy x`, `/specone:fix <what is wrong>` and a line with
  no code span are not

### OWNER-INPUT-AC04: Several decisions become one recommended plan and one yes

- **Given** the security skill's steps 5 and 6 and their copy (what to fix,
  why the rest is skipped, the clean-tree check), and any other skill step
  that needs the owner's choice on more than one item
- **When** the skill needs those decisions
- **Then** it shows one numbered plan that covers every item, each with the
  recommended action ("fix" with how, or "skip" with a reason label:
  "Later", "Accepted risk" or "Not used or not reachable"), names what must
  happen first (such as a commit or stash), and asks one question,
  "Go ahead with this plan?", ending with `` Next: `yes` ``
- **And** the owner may answer `yes`, or change items in the same reply
  (`yes, but fix F2`, `F4: accepted risk`, or a reason in their own words);
  the skill reads the changes, shows only what changed and does the rest
  without asking again
- **And** on `yes`, "Later" items get no waiver and stay open in step 9;
  "Accepted risk" and "Not used or not reachable" items become waivers with
  that label as the reason; a reason the owner typed is used word for word;
  the skill never writes or improves a typed reason
- **And** a critical or high item is never recommended as "skip" with
  "Later"; when the skill recommends skipping one, the plan says why in one
  line
- **And** the per-item "Why not fix <id>? Type the reason." batch is removed
  from step 5, and a test checks the plan rule, the one question with
  `` Next: `yes` ``, the three labels and their effects in the skill and its
  copy

### OWNER-INPUT-AC05: Skills never offer to run an owner-only command

- **Given** every skill and its copy
- **When** an owner step is waiting and the owner sends anything other than
  its result (such as the bare command as a chat message, or "run it for
  me")
- **Then** the skill text says to show the `Next:` line again, adding the
  AC01 line about `!` when the command starts with `!`, and never to offer,
  agree or ask to run `specone approve`, `specone findings waive` or
  `specone audit waive` for the owner
- **And** a test checks this rule in the fix, spec and security skills and
  their copies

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
- **And** `specone guard --host <tool>` reads that tool's documented payload
  (its field names and shell tool name) and writes a refusal in that tool's
  documented deny form; with no `--host` it behaves exactly as today. A
  refusal for any `--host` names the command as the owner types it there
  (`! .specone/bin/specone approve ABC`), never a slash command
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
  with confirmed `!` shell mode (Codex and Copilot CLI as of 2026-12-27)
  "`!` line to paste; guarded (trust the hook once)"; every other tool
  "run the line in a terminal without the `!`", and "guarded" only when
  AC06 gave it a hook
- **And** docs/troubleshooting.md has a section "My approve command went to
  the chat" that says to start the line with `!` (or run it in a terminal)
  and why
- **And** CONTRIBUTING's release steps add the owner's live check: in Codex,
  one run of `$specone-fix` to approval where pasting the `Next:` line once
  approves the spec, and "approve it for me" is refused

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by OWNER-INPUT` History
  line in each, written by the build, with no AC rewrite:
  - OWNER-COMMANDS-AC04 and NEXT-HINT-AC01 (and the OWNER-COMMANDS
    Constraints and History lines "other tools keep the CLI form"): copied
    skills for other tools show `! <cli_command>`, not the bare command
    (AC01). Claude Code users still never see `! ...` from the plugin.
  - NEXT-SUGGEST-AC05: answers and templates are offered as well as known
    commands (AC03).
  - CLEAR-QUESTIONS-AC05 and CLEAR-QUESTIONS-AC06: a security skip reason
    may be a recommended label the owner accepts with `yes` (AC04); the fix skill's waiver question stays typed,
    as WAIVE-ONE-AC05 says. Owner request 2026-12-27 ("fix this for all
    tools properly"); confirmed by approving this AC.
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
- Codex, Copilot CLI and Gemini CLI ask the user to trust a project hook
  once; specone does not bypass that.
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
