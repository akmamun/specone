# Proposal: owner steps that work in Codex

## Review revision (2026-12-27)

The [revised spec](../../specs/features/owner-input/spec.md) supersedes
earlier examples below. Only visible multi-item security triage accepts
one yes. Partial answers change the named rows only. Keep persistent
waivers, no-fix choices and upgrade approvals separate. Require explicit
IDs and reasons for high, critical and unknown-severity waivers.
The local Codex CLI supports owner shell input. Hook installation alone
does not establish active protection. Confirm each other host before
claiming support.

Status: accepted (owner, 2026-12-27); built in v0.34 as OWNER-INPUT.

## Problem

Seen live in a pilot project with Codex, using `$specone-fix`:

1. **Approve line can't run from the Codex box.** The skill shows
   `Next: .specone/bin/specone approve`, the form for a separate terminal.
   When the owner types or pastes it into the Codex input box, it goes in as
   a chat message. Four times in a row, Codex replied "still awaiting
   approval". Codex runs a line starting with `!` as a shell command
   ("Prefix a line with `!` to run a local shell command", Codex
   developer-commands docs), but the skill never shows that form.
   Source: `plugin/skills/fix/SKILL.md`, step 5 ("If this skill is named
   `specone-fix`, show instead its `cli_command`").
2. **No spec ID.** The line read `specone approve` without the ID. It only
   works when exactly one spec is waiting, and step 5 itself says
   `specone approve <ID>`.
3. **Codex offered to approve for the owner.** It said: "If you want me to
   execute it on your behalf, explicitly say 'I approve all five ACs. Run the
   approval command for me.'" The skill says never to run `specone approve`.
   In Claude Code a plugin hook refuses an agent-run approve, but specone
   installs no such guard for Codex, so the approval could be recorded under
   the owner's name even though the agent ran it.
4. **Raw heading.** `### Acceptance criteria` showed as literal text in the
   Codex terminal.

Codex has no prompt-suggestion feature. Its current hooks and config docs
give no way to fill the input box, so the `Next:` line is the only hint
there.

## Proposed change

The copied skills in `.agents/skills/` are shared by Codex, Copilot, Cursor
and Gemini/Antigravity, so a skill can't tell which tool it runs in. The fix
has to work for all of them at once.

- A. One owner-command form for every tool: `! .specone/bin/specone approve
  <ID>`. Codex, Gemini CLI and Copilot CLI run a line that starts with `!` as a
  shell command (check each tool's docs before building), and Claude Code
  already uses this form. Pasted into a bash or zsh terminal it still runs
  (`!` only flips the exit status). In the CLI, `owner_ref()` in
  `context.py` returns this form whenever copied skills exist (today it does
  only for copied Claude skills), and the skills show `owner_command`
  verbatim instead of building the command themselves. That also brings in
  the spec ID. Windows PowerShell and cmd don't accept `!`, so the skill adds
  one line, "without `!` in a plain terminal", for IDE tools (Cursor) and
  Windows.
- B. Codex skills never offer to run an owner-only command for the owner.
  They show the `!` line again instead.
- C. An approve guard for each tool that has shell-command hooks. Codex
  (`PreToolUse`), Copilot CLI, Gemini CLI and Cursor each appear to offer
  one; check the current docs for each before writing anything (CLAUDE.md
  rule 8 applies by analogy). `specone init --tools ...` installs a small
  hook for each selected tool that calls one shared CLI check, so the refusal
  logic stays in the CLI (PROJECT_BRIEF section 4). The check refuses an
  agent-run `specone approve` and `findings waive`, the same check the Claude
  Code hook makes. Tools without such hooks are listed in install.md as
  "approval is honor-system", rather than guarded in a way that isn't real.
- D. Owner-facing replies in Codex skills use bold labels, not `###`
  headings.

## Measure

One live Codex run of `$specone-fix` to the approval step: the owner pastes
the shown `Next:` line once and the spec moves to `approved`; asking Codex to
"approve for me" is refused, by the hook when C ships.

## Amends

Step 5 of the fix skill (and the same owner-step text in the other Codex
skills); the approved ACs this touches are named when the spec is written.

## Addendum: one general rule, not special cases (owner, 2026-12-27)

Seen in the same pilot with Claude Code: step 5 of `/specone:security` ended
with "Answer as `<ID>: <reason>`." That isn't a `Next:` line, and the mod only
offers specone commands, so the prompt box stayed empty. The owner asked for
a proper fix, not one more special case. The general rule:

- G. **What the owner types next is always the last line.** Every reply that
  waits on the owner ends with `` Next: `<text>` ``, where `<text>` is exactly
  what to type: a command, the recommended answer (`yes`, `F1 F3`), or an
  answer template with the IDs filled in and blanks for the owner's own words
  (`F2: ; F3: ; GHSA-...: `). The only replies with no `Next:` line are a
  question shown in the picker (the picker is the input) and a wait on the
  skill's own agents (NEXT-SUGGEST-AC08). This is one rule in the shared
  finish block, not text in each step.
- H. **The mod offers any `Next:` text and limits only shell.** Plain text,
  which goes to the agent and runs nothing, is always offered. Text starting
  with `!` is offered only in a known form (today's `KNOWN_FORM`), so
  `! rm -rf ~` is still never suggested. This replaces E and F above and
  amends NEXT-SUGGEST-AC05.
- I. **One owner command for every tool.** `owner_command` is
  `! <cli_command>` (with the spec ID) whenever copied skills exist, in
  `.claude/skills/` or `.agents/skills/`. This is A in CLI form and amends
  NEXT-SUGGEST-AC04.
- J. **Tools without suggestions** (Codex, Copilot, Gemini, Cursor) still get
  the same last line to copy, and with I it runs when pasted into the box.

## Real cases (pilot transcripts, read-only, 2026-12-27)

Taken from 149 specone replies in Claude Code and 16 in Codex in one pilot
project, classified by their last line.

| # | Tool | Real last line | Today | Under G-J |
|---|---|---|---|---|
| 1 | Codex | `` Next: `.specone/bin/specone approve` `` (5 times in a row) | sent as chat, approval loop | `` Next: `! .specone/bin/specone approve` `` runs from the box (I) |
| 2 | both | `specone next --json` in the pilot: `owner_command` `/specone:approve` | slash command that Codex doesn't have | `! .specone/bin/specone approve` (I) |
| 3 | Codex | "Reply with your choices, e.g. `A: replace, B: mitigate`." | no `Next:` | `` Next: `A: replace, B: mitigate` `` (G, recommended answer) |
| 4 | Codex | "Once it succeeds, reply **done** here." | no `Next:`, asks for a terminal round trip | the `!` command itself (I) |
| 5 | Claude | "Answer as `<ID>: <reason>`." (security step 5) | no `Next:`, empty box | `` Next: `F2: ; F3: ; F4: ; GHSA-xxxx: ` `` (G, template) |
| 6 | Claude | "Want me to make changes 1 and 2 now?" (and 2 more like it) | no `Next:` | `` Next: `yes` `` (G) |
| 7 | Claude | `Next: say "yes" to open the update PR` | prose, not typeable | `` Next: `yes` `` (G) |
| 8 | Claude | `Next: /specone:fix <what is wrong>` | placeholder, no code span | `` Next: `/specone:fix ` `` (G, blank at the end) |
| 9 | Claude | `Next: the lost-sales counts.` (68 lines like it) | progress prose, no suggestion | unchanged: no code span, so the mod ignores it (H keeps the one-code-span rule) |
| 10 | Claude | `` Next: `! /Users/.../plugins/cache/specone/0.21.0/cli/bin/specone approve ABC` `` | long cache path (v0.21) | already fixed by the launcher (NEXT-SUGGEST-AC04) |

What the cases change in the design:

- Case 9 shows why H must keep "exactly one code span": 68 replies use
  `Next:` as plain progress text, and none of them should become a
  suggestion.
- Case 8 adds the "blank at the end" template form: a command with a
  trailing space, never a `<placeholder>`.
- Cases 1, 2 and 4 are the same bug (I). Cases 3 and 5 to 7 are the same rule
  (G).

### Case 11: free-text reasons confuse the owner (Claude, security step 5)

After "Answer as `<ID>: <reason>`." the owner typed only `F1`. The skill then
asked four questions in one message (one choice and three free-text
reasons), again with no `Next:` line. Typing a reason for each skipped item
is the slow part, not just the missing hint.

- K. Ask for skip reasons in the picker, one question per item (at most 4 per
  picker), with fixed choices: "Fix it too", "Later", "Accepted risk", "Not
  used / not reachable", plus the picker's own free-text "Other". The waiver
  records the chosen label, or the typed text for "Other". Without a picker
  (Codex and others), the same choices are offered as letters, with a
  `Next:` template like `F2: b, F3: b, F4: c`. **Owner decision needed:** step 5
  says reasons are the owner's typed words. A label the owner picks is the
  owner's choice, but this changes that rule.

### Case 12: one plan and one question works

After failing the per-item reason questions, the owner asked "what should I do
next". The agent answered with one numbered plan (fix these, skip those, the
tree must be clean first) and one question, "Shall I go ahead with this
plan?". The owner answered "yes go ahead" right away. This replaces K: a
skill that needs several decisions shows one recommended plan and asks one
yes-or-change question (OWNER-INPUT-AC04).
