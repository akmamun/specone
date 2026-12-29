---
id: NEXT-SUGGEST
title: The next command shows as Claude Code's prompt suggestion
status: active
owner: akmamun
app: cli
code: [plugin/skills/spec/SKILL.md, plugin/skills/spec/review-and-approval.md, plugin/skills/status/SKILL.md, plugin/skills/fix/SKILL.md, plugin/skills/init/SKILL.md, plugin/skills/security/SKILL.md, plugin/skills/done/SKILL.md, plugin/skills/implement/SKILL.md, plugin/skills/plan/SKILL.md, plugin/skills/review/SKILL.md, plugin/skills/verify/SKILL.md, plugin/hooks/hooks.json, plugin/hooks/next-suggest.js, plugin/cli/tests/test_host_superpowers.py, plugin/cli/src/specone/context.py, docs/cli-json.md, docs/schemas/next-1.schema.json, docs/troubleshooting.md, docs/guide.md, docs/install.md, README.md, .specone/knowledge/apps/cli/patterns.md, CONTRIBUTING.md, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-done/change-note-rules.md, plugin/cli/src/specone/templates/skills/specone-done/knowledge.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/findings.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/review-and-approval.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/failures.md, plugin/skills/done/change-note-rules.md, plugin/skills/done/knowledge.md, plugin/skills/implement/when-stuck.md, plugin/skills/review/findings.md, plugin/skills/verify/failures.md, specs/features/host-superpowers/spec.md, specs/features/human-commands/spec.md, specs/features/human-next-step/spec.md, specs/features/next-hint/spec.md, specs/features/next-one-step/spec.md, specs/features/owner-commands/spec.md, specs/features/owner-next/spec.md, specs/features/plugin-base/spec.md, specs/features/secure-via-spec/spec.md, specs/features/skill-secure/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=NEXT-SUGGEST
depends_on: [NEXT-HINT, NEXT-ONE-STEP, OWNER-COMMANDS, OWNER-NEXT, HUMAN-COMMANDS, SKILL-SECURE, SECURE-VIA-SPEC, HOST-SUPERPOWERS, SECURITY-HARDEN]
last_reviewed: 2026-12-26
---

# The next command shows as Claude Code's prompt suggestion

## Purpose

Every specone reply that hands control back ends with one `Next:` line, the
command the user types next. In Claude Code the easiest way to run it is the
grey prompt suggestion: press Tab, then Enter. Today that suggestion rarely
equals the `Next:` command. Claude Code makes its own guess after each turn,
and our replies make that guess harder. Ten skill Finish sections say "Offer
to run it" after the `Next:` rule without saying where, so a reply often ends
with a question below the `Next:` line. The security skill's `Next:` line is
prose, not a command. The five internal skills, when run alone, point only to
the human-only part of the `Next:` rule. With copied Claude Code skills, an
owner step shows a bare terminal command that does not run when typed into
the Claude Code prompt.

This change makes the `Next:` line always the last line and always one
typeable command. It adds a small Claude Code mod in the plugin that takes
that command from the reply and offers it as the prompt suggestion. A new
troubleshooting entry says why a suggestion can be missing.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| Skill Finish sections whose "offer to run it" has no place (a question can follow `Next:`) | 10 | 0 |
| Literal `Next:` examples in skill text that are not one typeable command | 1 (security) | 0, by test |
| Internal skills that, run alone, point only to the human-only part of the `Next:` rule | 5 | 0 |
| Owner steps with copied Claude Code skills whose `Next:` runs when typed into the Claude Code prompt | 0 (bare `specone approve <ID>`) | all (`! .specone/bin/specone approve <ID>`) |
| Skills whose text says how to end a reply that only waits for the skill's own running agents (no `Next:` line) | 0 (the owner sees `Next: /specone:spec <ID>`, which does nothing while agents run) | all, by test |
| Replies in a live Claude Code session whose prompt suggestion equals the `Next:` command | not measured (the owner sees it rarely) | N of N |

How measured: this spec's tests for the first four rows. For the last row,
the owner runs one live check before the release (AC06): a terminal session
with the plugin, at least 5 replies that end with a `Next:` line, and the
count of replies whose suggestion equals that command.

## Users and scenarios

- A user runs `/specone:spec` in Claude Code. The reply ends with
  ``Next: `/specone:spec ABC` ``. The prompt shows `/specone:spec ABC` in grey;
  Tab and Enter run it.
- A user runs `/specone:security`, which fixed findings on
  `fix/secure-<date>`. The advice to look over the branches comes first; the
  last line is a commit command the user can take with Tab.
- A user with copied Claude Code skills (`.claude/skills/specone-spec/`)
  reaches approval. The `Next:` line is `! .specone/bin/specone approve ABC`,
  which runs in Claude Code's shell mode.
- A user turned prompt suggestions off in `/config`. The mod shows nothing.
- A user sees no suggestion. `docs/troubleshooting.md` names the reasons and
  the checks.

## Requirements

- When a skill hands control back, the system shall end the reply with
  exactly one `Next:` line, after any offer to run it.
- Where skill text gives a literal `Next:` example, the system shall give one
  typeable command in a code span, with no condition word, no absolute path
  and nothing after it in its block.
- When a project has copied Claude Code skills and the next step is the
  owner's, the system shall give the owner command with `! ` and the
  project's launcher.
- When a main-loop turn in an interactive terminal session ends with a
  `Next:` line, the system shall offer that line's command as the prompt
  suggestion, unless prompt suggestions are turned off.
- While only the skill's own agents are running and the owner has nothing
  to run, approve or answer, the system shall end the reply with one plain
  waiting line and no `Next:` line.
- When a user looks up a missing prompt suggestion, the system shall name the
  causes and the checks in `docs/troubleshooting.md`.

## Acceptance criteria

### NEXT-SUGGEST-AC01: The offer goes above the Next line, in every skill

- **Given** the Finish sections of the spec, status, fix, init and security
  skills, and the "run alone" text of the done, implement, plan, review and
  verify skills, and their portable copies
- **When** a skill ends a reply with the next step and an offer to run it
- **Then** each says the offer (and any question) goes above the `Next:`
  line and the `Next:` line stays the last line of the reply
- **And** the five internal skills, run alone (not from `/specone:spec`),
  say to show the one next step from `specone next --json` as the spec
  skill's **Tell the human the next step** says: the whole rule (the `Next:`
  line form, the offer above it, the human-only steps), not only its
  human-only part
- **And** the done skill's "Without subagents or hooks" section (both
  copies) names the knowledge-curator agent file as the file to follow,
  with knowledge.md
- **And** a test checks each of the ten texts in both copies: the offer
  sentence names its place above the `Next:` line, no text tells the agent
  to ask or offer after it, and each internal skill points to the whole rule

### NEXT-SUGGEST-AC02: The security skill's last step is a command

- **Given** the security skill's Finish and its portable copy, after step 6
  made the branch `fix/secure-<YYYYMMDD>` and no open item is left (step 9)
- **When** the skill writes its last line
- **Then** the advice "Look over each spec branch and the changes on
  `fix/secure-<YYYYMMDD>`" (with each spec branch named) is above the
  `Next:` line
- **And** the `Next:` line is
  ``Next: `! git add -u && git add <new files> && git commit -m "fix: security fixes <YYYYMMDD>"` ``
  in Claude Code and the same command without `! ` in other tools, with the
  branch's real date and `<new files>` the files the fix round created (such
  as its regression tests), each named; with no new file the
  `git add <new files> && ` part is left out; it never uses `git add -A` or
  `git add .`, so an untracked secret file is never staged
- **And** the test in `plugin/cli/tests/test_skill_secure.py` that checks
  this line (SKILL-SECURE-AC01, SECURE-VIA-SPEC-AC03) checks the new text
- **And** the open-items case stays as SECURITY-HARDEN-AC07 says

### NEXT-SUGGEST-AC03: Every Next example is one typeable command

- **Given** every Markdown file under `plugin/skills/` and
  `plugin/integrations/`, and the portable copies `specone init` writes
- **When** the test reads every literal `Next:` example: a line, or a code
  span, that starts with `Next: ` (with the space) and is not the rule's
  template `Next: <text>`
- **Then** the command is one line inside one code span; it has no
  condition word (`if`, `first`, `after`, `then`, whole words, any case); no
  word in it starts with `/` or `~` and holds a second `/`, and none holds
  `${`; and inside a fenced block or an indented reply example the `Next:`
  line is the last non-empty line
- **And** the `Next:` rule in each skill's **Tell the human the next step**
  (and its copy) lists `then` with the other condition words
- **And** the test fails with the file, line and broken rule, and is fed one
  bad example of each rule in a test fixture to show it catches it

### NEXT-SUGGEST-AC04: Owner steps with copied Claude Code skills run from the prompt

- **Given** a project with `.claude/skills/specone-spec/` and a spec waiting
  for approval, one waiting for a developer review, and one with an open
  blocker
- **When** `specone next --json` runs
- **Then** `owner_command` is `! ` followed by the step's `cli_command` (for
  approval `! .specone/bin/specone approve <ID>` when the project has the
  launcher, `! specone approve <ID>` when it has none; for a blocker the
  waive `cli_command`); in a project without copied Claude Code skills it
  stays the slash command (`/specone:approve ...`, `/specone:waive ...`), and
  every other field and step is unchanged
- **And** `plugin/skills/spec/review-and-approval.md` (and its copy) says to
  show `owner_command` when it is set, else `cli_command`, with no special
  rule for a skill named `specone-spec`; docs/cli-json.md (its
  `owner_command` table and the paragraph that says it is null with copied
  Claude Code skills) and the `owner_command` description in
  `docs/schemas/next-1.schema.json` document the new value
- **And** `.specone/knowledge/apps/cli/patterns.md` says skills
  show the owner the slash command in the plugin, `! <launcher> ...` with
  copied Claude Code skills, and the bare command in other tools

### NEXT-SUGGEST-AC05: The plugin's mod offers the Next command

- **Given** the Claude Code plugin, whose `plugin/hooks/hooks.json` adds
  `"modules": ["./next-suggest.js"]` next to its unchanged settings hooks,
  in a session where `$.session.surfaces()` includes `terminal`
- **When** a main-loop turn ends with an answer (`turn.complete` with no
  `agentId` and `reason` `answer`) whose last non-empty line is `Next: `
  followed by one code span
- **Then** the mod calls `$.prompt.suggest({ text })` with that code span's
  text, without the backticks, and passes the turn on unchanged
- **And** until the next main-loop turn ends, its `prompt.suggest` hook
  rewrites Claude Code's own suggestion (`e.origin.kind` `suggestion`) to
  that text and passes other plugins' suggestions unchanged; every main-loop
  turn end (aborted, refused or failed ones too) first clears the text, so
  after a reply with no `Next:` last line Claude Code's own suggestion shows
  as before
- **And** it suggests and rewrites nothing when prompt suggestions are off
  the way Claude Code reads it: `$.env.get('CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION')`
  is `false` or `0`, or, with that variable unset, the merged settings from
  `$.settings.read()` have `promptSuggestionEnabled` `false`; it also does
  nothing when the surfaces do not include `terminal` (`claude -p`, the Agent SDK, the VS
  Code extension, the Desktop app), or when the turn was aborted, refused or
  ended in an error
- **And** it offers (and rewrites to) the command only when it has a known
  form: a `/specone:<name>` skill command, `$specone-<name>`, or `! `
  followed by a specone CLI command (`specone ...` or
  `.specone/bin/specone ...`) or the security skill's
  `git add -u ... && git commit -m "fix: security fixes ..."` command (AC02);
  any other text, such as `! rm -rf ~` or `! curl ... | sh`, gives no
  suggestion. The form check is a second regular expression literal in the
  file, also valid Python `re` syntax, and a Python test checks that it takes
  each known form and refuses those two and a plain sentence
- **And** each hook catches its own errors and then passes the event on
  unchanged; the file uses only the mods API (no import, no package)

### NEXT-SUGGEST-AC06: The mod is checked without a new dependency

- **Given** `plugin/hooks/next-suggest.js`
- **When** the tests and `make plugin-check` run
- **Then** the line parser is one regular expression literal in the file
  whose source is also valid Python `re` syntax; a Python test reads it from
  the file and checks that it takes the command from
  ``Next: `/specone:spec ABC` `` and ``Next: `! .specone/bin/specone approve ABC` ``
  as last lines (also with trailing spaces or a blank line after), and finds
  nothing for a `Next:` line that is not last, a `Next:` line without a code
  span, or two code spans
- **And** the Python test checks the file's text for the guards of AC05
  (`promptSuggestionEnabled`, `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION`,
  `terminal`, `agentId`, `answer`) and that hooks.json names the module
- **And** `make plugin-check` (`claude plugin validate ./plugin --strict`)
  passes, and its `hooks:` line lists `turn.complete` and `prompt.suggest`
- **And** CONTRIBUTING's release steps list the owner's live check: a
  terminal session with the plugin, at least 5 replies ending with a `Next:`
  line, the suggestion equal to the command in each (the Expected outcome's
  last row)

### NEXT-SUGGEST-AC07: Troubleshooting names why a suggestion is missing

- **Given** docs/troubleshooting.md, docs/guide.md, docs/install.md and
  README.md
- **When** a person looks up a missing prompt suggestion
- **Then** docs/troubleshooting.md has a section "Prompt suggestion missing"
  that says: check **Prompt suggestions** in `/config`; in a session that
  fetches no feature flags (Amazon Bedrock, Google Cloud's Agent Platform,
  Microsoft Foundry, a Claude apps gateway, or `DISABLE_TELEMETRY` or
  `DO_NOT_TRACK` set), Claude Code's own suggestions are off by default and
  `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=true` in your own shell turns them
  on, while specone's suggestion still shows; the first session after an install or
  upgrade can have none; Claude Code skips a suggestion in plan mode, after an
  error, with a cold prompt cache and in agent-team teammates' sessions; the
  notice "Showing fewer prompt suggestions" goes away when you use one; the
  VS Code extension and the Desktop app show no specone suggestion; the
  `Next:` line is still the command to type; it also names the two causes
  of no specone suggestion at all: Claude Code older than 2.1.287, which
  runs no mods, and `allowManagedModsOnly` or `disableAllHooks`
- **And** docs/install.md and README.md name the mod's 2.1.287 minimum
- **And** it never tells a person to write the variable into a project's
  `.claude/settings.json` (it would turn suggestions on for every teammate)
- **And** docs/guide.md and docs/install.md each link that section, and a
  test checks the section, the two links and that no doc puts the variable
  in project settings

### NEXT-SUGGEST-AC08: A reply that only waits for running agents has no Next line

- **Given** the skills that start background agents (the spec skill's Build
  and its step skills plan, implement, review, verify and done; fix;
  security; init when it starts agents), and their portable copies
- **When** a reply hands back while only the skill's own agents are still
  running and the owner has nothing to run, approve or answer
- **Then** the reply ends with one plain line that says it is waiting for
  its agents and will go on by itself, and it has no `Next:` line
- **And** the plugin's mod offers nothing for that reply (its last line is
  not a `Next:` line, so the stored text is cleared as AC05 says); a
  `Next:` line comes back only with a real step for the owner: a command
  that does something, an approval or an answer
- **And** a test checks each of those skill texts in both copies: it names
  the waiting case and says to end with the plain waiting line and no
  `Next:` line; and the mod's parser (AC06) finds no command in a sample
  waiting reply

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by NEXT-SUGGEST`
  History line in each spec (docs/spec-format.md, the owner decision of
  2026-12-25), written by the build, with no AC rewrite:
  - SKILL-SECURE-AC01 and SECURE-VIA-SPEC-AC03: the last step after fixes is
    a commit command; the advice and the spec branches go above it (AC02).
  - OWNER-COMMANDS-AC03: `owner_command` is `! <cli_command>`, not null,
    with copied Claude Code skills (AC04).
  - OWNER-COMMANDS-AC04 and HUMAN-COMMANDS-AC02: with copied Claude Code
    skills, the owner's step is shown as `! .specone/bin/specone ...` (AC04).
  - OWNER-NEXT-AC02: an `owner_command` is still shown as it is; it can now
    be `! <cli_command>` (AC04).
  - NEXT-HINT-AC01 and NEXT-ONE-STEP-AC03: the owner's human command in
    Claude Code is the slash form in the plugin and `! <launcher> ...` with
    copied Claude Code skills; `then` is also a condition word; the offer
    goes above the `Next:` line; a reply that only waits for the skill's
    own running agents ends with no `Next:` line (AC01, AC03, AC04, AC08).
  - HOST-SUPERPOWERS-AC04: hooks.json may also hold `modules`, and
    plugin/hooks also holds next-suggest.js (AC05); the shape test in
    plugin/cli/tests/test_host_superpowers.py allows both.
  - PLUGIN-BASE-AC06: the shared `finish-command` and `finish-step` blocks
    put the offer above the `Next:` line, and a skill run alone never offers
    a human-only step (AC01).
  - HUMAN-NEXT-STEP-AC03: a reply that only waits for the skill's own
    running agents ends with one plain waiting line and no `Next:` line
    (AC08).
- Checked, not amended: SKILL-SPEC-REVIEW-AC02 (it already shows
  `owner_command`, else `cli_command`); UPDATE-NOTICE-AC03 (the update line
  stays above `Next:`).
- Overlap kept disjoint: E2E-FIXES-AC04 also changes `specone next`. It owns
  the skill choice for other tools' folders, the `in a terminal:` text line
  and the `merge_driver_missing` warning; this spec changes only
  `owner_command` with copied Claude Code skills. INSTALL-DIST also edits
  docs/troubleshooting.md, docs/install.md and CONTRIBUTING's release steps
  (`make install-check`); this spec adds only its own troubleshooting
  section, one link per page and one release-step line.
- The mod adds no package and no build step. It needs a Claude Code version
  with mods (v2.1.287 or later); an older version does not run it, and the
  `Next:` line works as before.
- Codex, Copilot and other tools have no mods; nothing changes for them but
  the skill text. Under `allowManagedModsOnly` or `disableAllHooks` Claude
  Code does not load the mod, and the rest of the plugin works.
- The mod respects only an explicit off (the variable or the setting). In a
  session where Claude Code's own suggestions are off by default (no feature
  flags) it still offers the `Next:` command; the user turns that off with
  the same setting.
- The mod acts only in the terminal (also under Remote Control, whose
  session runs in the terminal). The VS Code extension and the Desktop app
  get no specone suggestion; the live check covers only the terminal.
- The mod never submits a prompt, never runs a command and never writes a
  setting; it only proposes text the user may take.
- A "specone CLI command" in AC05 is one the shell runs as it is: its
  arguments use plain path and option characters or quoted text (`'...'`,
  or `"..."` with no `$`, backtick, `\` or `!`). A command with `<`, `>`,
  `|`, `&`, `;` or `$` outside quotes is refused, so a template with
  placeholders, such as the blocker `owner_command`
  `! <launcher> findings waive <ID> F1 --type <type> --reason <text>` from
  AC04, gets no suggestion: the owner fills in the values first, and the
  `Next:` line still shows it.
- No change to what `specone next` picks as the next step.
- The five route skills (spec, done, implement, review, verify) stay at or
  under the SKILL-TRIM-AC01 limit; text that does not fit goes to the
  on-demand parts with a pointer in SKILL.md (as SECURITY-HARDEN does).
  Built after SECURITY-HARDEN, which uses most of the room and builds the
  security Finish block first.
- The plugin docs (code.claude.com/docs/en/plugins/mods/reference, checked
  2026-12-25) say a mod is declared by `"modules": ["./<file>.js"]` in
  `hooks/hooks.json`, next to settings hooks under `hooks`; the build reads
  the current docs again before writing the file (CLAUDE.md rule 8).

## Glossary

- **`Next:` line:** the last line of a reply that hands control back: `Next:`
  and the one command the user types, in a code span.
- **Prompt suggestion:** the grey text Claude Code shows in the empty prompt
  after a turn; Tab or the right arrow takes it.
- **Mod:** a plugin's JavaScript file that Claude Code runs on events, here
  `turn.complete` and `prompt.suggest`
  (https://code.claude.com/docs/en/plugins/mods/overview).
- **Copied Claude Code skills:** the skills `specone init` writes to
  `.claude/skills/specone-*/` for a project without the plugin.
- **Launcher:** `.specone/bin/specone`, the project's way to run the CLI.

## Open questions

- [x] AC02's commit command uses `git add -A`, which also takes new files (the
  regression tests). The skill's clean-tree check runs before any fix, so
  only the fixes are taken. Recommended: keep it. Replaced on 2026-12-25 by
  the F3 amend: `git add -u` plus the named new files, never `git add -A`.
- [x] Should the mod also act in the Desktop app's Code tab? Recommended: no for
  v0.33 (terminal only, as the live check covers); revisit after a Desktop
  live check.

## History

- 2026-12-25: Drafted from the owner's report that the grey suggestion
  rarely shows the `Next:` command, and the owner's approval of a plugin mod
  and the `! <launcher>` form for copied Claude Code skills.
- 2026-12-25: Spec review applied: the env variable decides before the
  setting, as in Claude Code; every main-loop turn end clears the stored
  text; a precise definition of a literal `Next:` example; `then` in the
  skills' rule; the schema and cli-json paragraph in AC04; the no-flag
  sessions named in AC07; the explicit-off and terminal-only constraints;
  the CONTRIBUTING overlap with INSTALL-DIST.
- 2026-12-25: AC04 (internal skills follow the full rule) folded into AC01
  to stay within the 7-AC limit; later ACs renumbered (none approved).
- 2026-12-25: Consistency review applied: HOST-SUPERPOWERS-AC04 amend and
  the shape test in code:, the SKILL-TRIM limit constraint and build after
  SECURITY-HARDEN, AC02 only for the no-open-item case, the mods docs
  check.
- 2026-12-25: Owner answered the open questions: keep git add -A; mod in the terminal only for v0.33.
- 2026-12-25: NEXT-SUGGEST-AC08 amended: Owner-reported bug (2026-12-25, real use): while a build's own background agents are still running, the spec skill ends each reply with `Next: /specone:spec API-AUTH`; the prompt suggestion fills it, the owner runs it, and it does nothing ("Running /specone:spec API-AUTH again before then won't start anything new"), again and again. New AC08: a reply that only waits for the skill's own running agents ends with a plain waiting line and no Next: line, and the mod offers nothing for it. Also names the PLUGIN-BASE-AC06 amend in Constraints (review finding F7).
- 2026-12-25: NEXT-SUGGEST-AC02, NEXT-SUGGEST-AC05 amended: Owner decision (2026-12-25): fix F2 and F3 in v0.33 inside NEXT-SUGGEST. F2: the mod/prompt fill offers only known command forms (a `/specone:<name>` skill command, `$specone-<name>`, or `! ` followed by a specone CLI command or the security `git add ... && git commit` command), never an arbitrary `! <shell>`. F3: the security skill's commit command must not stage untracked secret files: stage only tracked changes plus the files the fix round created, named explicitly (`git add -u && git add <new files> && git commit -m ...`), never `git add -A`. AC02 and AC05 changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-next-suggest.md.
- 2026-12-25: Reopened (fix, gap audit): "Prompt suggestion missing" in
  docs/troubleshooting.md also names the two causes the Constraints give
  (Claude Code older than 2.1.287, which runs no mods, and
  `allowManagedModsOnly` or `disableAllHooks`); docs/install.md and the
  README name the mod's 2.1.287 minimum next to specone's own; the done
  skill's "Without subagents or hooks" names the agent file as the file to
  follow with that section. ACs unchanged.
- 2026-12-26: NEXT-SUGGEST-AC01, NEXT-SUGGEST-AC04, NEXT-SUGGEST-AC07 amended: review fixes F14 F15: AC04 names .specone/knowledge/apps/cli/patterns.md (KNOWLEDGE-FRESH-AC03 merged rules-guard.md into it); AC07 adds README.md, the two no-mod causes and the 2.1.287 minimum in docs/install.md and README.md; AC01 adds the done skill's "Without subagents or hooks" agent-file wording. All already built and tested by the 2026-12-25 reopen fix
- 2026-12-26: Done (full lane); change note changes/2026-12-26-next-suggest.md.
- 2026-12-27: Amended by OWNER-INPUT-AC03: NEXT-SUGGEST-AC05: answers and answer templates in a `Next:` code span are offered as well as known commands. AC text unchanged.
