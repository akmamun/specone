---
id: SECRET-RULE-ONE
title: One source for the secret-file rule in agents and skills
status: active
owner: akmamun
app: cli
code: [CONTRIBUTING.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/tools.py, scripts/blocks/secret-files.md, scripts/dist.py, scripts/secret_rule.py]
tests: []
depends_on: [PLUGIN-BASE, SECRET-LIST, SECURITY-HARDEN, SECRET-MASK, INSTALL-ANY-TOOL]
last_reviewed: 2026-12-28
---

# One source for the secret-file rule in agents and skills

## Purpose

Every specone agent and skill tells the model never to open secret files,
and lists them: about 1 KB of text with every built-in pattern. Today a
person copies that list by hand into 18 files (7 agents in
`plugin/agents/` and 11 skills in `plugin/skills/`); `make skills` then
copies it into the portable skill folders. Each change to the list means
18 hand edits, and two branches that both touch the list conflict in 18
places. The v0.34 dist audit (item F) saw the copies differ between two
branches by 171 bytes each. Tests catch a wrong pattern list, but not the
wording around it, and they only fail after the hand edits. This spec keeps
the list in one source file. `make skills` writes it into the 18 files, and
a check fails when any copy differs, so the copies cannot drift. What the
agents and skills say does not change, and stand-alone skill folders keep
their full copy.

## Users and scenarios

- A maintainer adds a pattern to `DENYLIST`. They add it to the source
  file and to the other copies `CONTRIBUTING.md` lists (AC05), and run
  `make skills`; all 18 target files and the portable copies get it.
- A maintainer edits the list in one agent by hand. `make check` fails and
  names that file; `make skills` puts the source text back.
- A user who copies one portable `specone-*` skill folder alone still has
  the whole list in it, with no link to another file.

## Requirements

- When `make skills` runs, the system shall write the list from the source
  file into every target file, then render the portable skills as before.
- When any target file's list differs from the source file, the system
  shall fail the check and name the file.
- When the source file or a target file cannot be read as expected, the
  system shall refuse and write nothing.

## Acceptance criteria

### SECRET-RULE-ONE-AC01: One source file holds the list and matches DENYLIST

- **Given** the source file `scripts/blocks/secret-files.md`
- **When** the unit tests read it
- **Then** it holds only the list text, from `` `.env`, `.env.*`, ``
  through "the `[secrets] files` entries in `.specone/config.toml`", with
  the line breaks the copies use
- **And** its backtick-quoted patterns, before the setting phrase, are
  exactly `DENYLIST` in `plugin/cli/src/specone/secrets.py`, in order,
  however many it holds; one missing, extra or moved pattern fails the test

### SECRET-RULE-ONE-AC02: make skills writes the list into every target file

- **Given** the target files: every `plugin/agents/*.md` and every
  `plugin/skills/*/SKILL.md` except owner-only skills (front matter
  `disable-model-invocation: true`, OWNER-COMMANDS-AC02; today `approve`
  and `waive`)
- **When** `make skills` (`dist.py skills`) runs after a pattern was
  added to the source file
- **Then** each target file holds the new list in place of the old one;
  each file keeps its own words before the list (such as "Never read
  secret files:") and its own text after it; every list line after the
  first gets the indent of that file's second list line
- **And** the list ends at the first "the `[secrets] files` entries in
  `.specone/config.toml`" after the list start; later mentions of
  `.specone/config.toml` in the file are never touched
- **And** the portable copies under
  `plugin/cli/src/specone/templates/skills/` (including their
  `references/` agent copies) then hold the new list, rendered as before
  (INSTALL-ANY-TOOL-AC06)
- **And** on a tree whose copies already equal the source file, `make
  skills` changes no byte of any file; the 18 copies on the starting tree
  are such copies, so users see no change

### SECRET-RULE-ONE-AC03: A copy that differs fails the check (fail closed)

- **Given** one target file whose list differs from the source file by
  one character, one pattern or one line break
- **When** `dist.py skills --check` runs, and when the unit tests run
  (`make check`, which CI runs)
- **Then** `skills --check` exits 1 and prints the target file's path; the
  unit test fails and names the same path
- **And** `make dist` refuses to build from a commit with such a file, as
  it refuses stale portable skills today
- **And** with every copy equal to the source, `skills --check` exits 0

### SECRET-RULE-ONE-AC04: A missing or unclear list refuses and writes nothing (fail closed)

- **Given** one of these cases: the source file is missing, empty or not
  valid UTF-8; a target file is not valid UTF-8; a target file has no list;
  a target file has the list start (`` `.env`, `.env.*`, ``) more than
  once; a list start has no end (AC02) after it; or a target's list is on
  one line (so it has no second line to take the indent from)
- **When** `make skills` or `dist.py skills --check` runs
- **Then** it exits 1 and names the file and the reason; `make skills`
  writes no file at all, not even the files that had no problem
- **And** a target file is never skipped: a target with no list fails; it
  does not pass as "nothing to change"

### SECRET-RULE-ONE-AC05: Contributors are told where the list lives

- **Given** `CONTRIBUTING.md` and `plugin/cli/ARCHITECTURE.md`
- **When** the unit tests read them
- **Then** each names `scripts/blocks/secret-files.md`, `make skills`
  and `DENYLIST`, and says that a list change edits `DENYLIST`, that
  file, the review Action's mirror, `docs/install.md`, `docs/security.md`
  and the `AGENTS.md` template, then runs `make skills`, and that the
  copies in agents and skills are never edited by hand

## Constraints and non-goals

- Amends PLUGIN-BASE-AC06 (frozen). Its text: "every skill contains the
  `find-cli`, `python-check` and `secret-files` blocks; [...] each copy
  matches its block word for word (line breaks aside); and the patterns in
  `secret-files` are exactly the CLI's secret-file denylist
  (CLI-PROJECT-AC03)". Its Constraints say the shared blocks "are defined
  only here" and "each skill keeps an exact copy". Change: the list part
  of `secret-files` now comes from `scripts/blocks/secret-files.md`, and
  `make skills` writes the skill copies. The spec block stays to show
  the wording, but its list part is no longer checked: the skill copies'
  list part is checked against the source file (AC01, AC03), so a list
  change never edits this frozen spec. The other shared blocks do not
  change.
- Amends SECURITY-HARDEN-AC04 (frozen). Its text: "the `shared:secret-files`
  block in every skill, the secret-file line of every agent in
  `plugin/agents/`, their portable copies under
  `plugin/cli/src/specone/templates/skills/` (made by `make skills`) and
  the "Secret files" list in `docs/install.md` [...] each names the 45
  patterns in list order, the three allowed example env files and the
  `[secrets] files` setting [...] and the block stays one exact copy in
  every skill (PLUGIN-BASE-AC06)". Change: the skill blocks and agent
  lines are also written by `make skills` from the source file and checked
  byte for byte (AC02, AC03). Its tests keep passing unchanged.
- Amends SECRET-LIST-AC09 (frozen). Its text: "the block and every agent
  line name the 34 built-in patterns in list order, the three allowed
  example env files, and "the `[secrets] files` entries in
  `.specone/config.toml`"; the block stays one exact copy in every skill
  (PLUGIN-BASE-AC06)". Change: the same as for SECURITY-HARDEN-AC04.
- Checked and not amended: SECRET-MASK-AC03 ("every SECRET-LIST mechanism
  (guard, walker, readers, review diffs, init deny rules, the skills
  block, agent lines and the `docs/install.md` list) uses the longer list
  with no other change"); this spec changes no list and no mechanism.
  INSTALL-ANY-TOOL-AC06 (portable render) is unchanged: the render runs
  after the list is written. CLI-PROJECT-AC03 (`DENYLIST`) is unchanged.
- Validated on the starting tree (v0.34 release candidate): all 18 target
  files hold the same list text, byte for byte once line indent is left
  out, each once. So no copy has drifted on this branch; the drift seen in
  the audit was between branches. The pattern list is already checked
  against `DENYLIST` by SECURITY-HARDEN-AC04's tests, and portable copies
  are already checked against their render (test_tools). What is new here:
  one source, written by the build, and a byte check that also covers the
  line breaks.
- Only the list between "`.env`, `.env.*`," and "`.specone/config.toml`" is
  generated. The words before it ("Never read secret files:", "Never open
  secret files (") and after it (the allowed example files, "not even to
  search inside them", "Test fixtures never hold real secrets") stay
  written in each file, because they differ by agent on purpose.
- No markers (HTML comments) are added to agent or skill files: the text
  the model reads stays the same. The list is found by its first and last
  words; AC04 makes every unclear case a refusal.
- `make skills` builds every new file text in memory before its first
  write; a write error exits 1 and names the file.
- The source file lives under `scripts/`, so it does not ship on the
  `dist` branch or in the plugin; only the generated copies ship.
- No runtime behavior changes: no CLI command, hook, guard rule, deny
  rule or JSON output changes, and agents and skills read the same words.
- Not in scope: the lists in `docs/install.md`, `docs/security.md`, the
  `AGENTS.md` template and the review Action's `secrets.py` mirror. They
  use other wording and line breaks and keep their own sync tests
  (SECURITY-HARDEN-AC04, SECURITY-CLAIMS-AC02, SECRET-MASK-AC03).
- Not in scope: moving the rule out of agents into one shared file that
  agents read at run time (the audit's size idea). Agents might not read
  it, and stand-alone skill folders need their own copy.
- No new dependency. Standard library only (D0003).
- Rejected option: use the PLUGIN-BASE spec block as the source (the
  build would read a frozen spec, and each list change would edit it).
- Rejected option: build the list from `DENYLIST` in code (the prompts
  say "files under `.ssh/`, `.aws/` and `secrets/`", which a plain join of
  the patterns would change).

## Glossary

- **Target file:** an agent or skill file whose secret-file list
  `make skills` writes from the source file.
- **Source file:** `scripts/blocks/secret-files.md`, the one place a
  person edits the list text.
- **DENYLIST:** the built-in tuple of secret-file patterns in
  `plugin/cli/src/specone/secrets.py` (CLI-PROJECT-AC03).
- **Portable skill:** a stand-alone `specone-*` skill folder under
  `plugin/cli/src/specone/templates/skills/`, rendered from the plugin by
  `make skills` (INSTALL-ANY-TOOL-AC06).
- **Owner-only skill:** a skill with `disable-model-invocation: true`
  (today `approve` and `waive`); it holds no secret list.
- **Setting phrase:** the closing words "the `[secrets] files` entries in
  `.specone/config.toml`", where the list ends.

## Open questions

## History

- 2026-12-28: Created.
- 2026-12-28: Spec review (inline, no subagent tool): 5 findings applied (owner-only by front matter, idempotence instead of "starting tree", list bounds only, indent rule, exact doc strings).
- 2026-12-28: Fresh spec-reviewer pass: 5 findings applied (the PLUGIN-BASE block is no longer checked against the source, the reviewer's recommended fix for the contradiction with the rejected option; AC05 and the scenario name every hand-kept copy; the list ends at the first setting phrase; AC04 adds non-UTF-8 targets and one-line lists, and writes are built in memory first; Glossary terms). AC01 no longer fixes the pattern count, since another v0.34 spec grows `DENYLIST`.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-secret-rule-one.md.
