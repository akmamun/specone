---
id: SKILLS-STALE
title: specone next says when a project's skill copies are older than the CLI
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/tools.py, plugin/cli/src/specone/context.py, plugin/skills/spec/SKILL.md, plugin/skills/status/SKILL.md, docs/schemas/next-1.schema.json, docs/cli-json.md, docs/install.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, specs/features/update-notice/spec.md]
tests: [plugin/cli/tests/]
depends_on: [INSTALL-ANY-TOOL, SKILL-UPGRADE, SKILL-CLEANUP, UPDATE-NOTICE, FIX-BATCH]
last_reviewed: 2026-12-26
---

# specone next says when a project's skill copies are older than the CLI

## Purpose

`specone init --tools <list>` copies the specone skills into each AI tool's skills folder, such as `.agents/skills/specone-*`. When the user upgrades specone and does not run `specone init` again, those copies stay old, and nothing says so: a project ran 0.28.0 skills with a 0.32.0 CLI. docs/install.md says "`specone next` tells you when", but no code does that for skills. This spec makes `specone next` show one line when skill copies differ from what the running CLI ships in a way init fixes on its own, with the one command that updates them.

## Expected outcome

| Measure | Before | After |
|---|---|---|
| Projects with old skill copies where `specone next` says so | 0 | every project whose copies init would update |
| Extra lines from `specone next` when the copies are current or linked | 0 | 0 |

How measured: CLI tests for AC01 and AC02.

## Users and scenarios

- A developer upgrades specone with uv and forgets `specone init`. The next `specone next` (and so status and the end of every spec run) shows: "3 specone skill copies in .agents/skills are older than this specone (0.33.0): update them with `specone init`".
- A project whose skills are links into a specone submodule, one link for each skill this CLI ships: the links follow the CLI, so nothing is shown. After `git submodule update --remote` adds a skill, its missing link is shown until `.specone/bin/specone init` adds it.

## Requirements

- When `specone next` runs and a recorded tool's skills folder holds an old copy, the system shall show one line with the count, the folders and the update command.
- When the copies are current, linked, edited by the user or not there at all, the system shall show nothing new.

## Glossary

- **Skill copy**: a `specone-<skill>` folder that `specone init --tools` wrote into a tool's skills folder (a copy or a link).
- **Recorded tools**: the `tools` line of `.specone/config.toml` that init writes (INSTALL-ANY-TOOL-AC03).
- **Old copy**: one of these, in a recorded tool's skills folder:
  - a copy equal to an earlier release (init plans `update`, SKILL-UPGRADE-AC01);
  - an untouched copy of a retired skill (init plans `remove`, SKILL-CLEANUP);
  - a missing copy or link of a skill this CLI ships, in a folder that already holds at least one `specone-*` copy or link that init planned (current or retired).
- **Launcher**: `.specone/bin/specone`, the script a submodule install runs.
- **Submodule install**: specone added as a git submodule inside the project; init links the skills instead of copying them.
- **Update notice**: the line `specone next` shows when a newer release is out (UPDATE-NOTICE).

## Acceptance criteria

### SKILLS-STALE-AC01: next names old skill copies and the fix

- **Given** a project with a `tools` line, and in a recorded tool's skills folder at least one old copy (Glossary)
- **When** `specone next` runs (text or `--json`, with or without a spec ID)
- **Then** its JSON has `skills_outdated` = `{"count", "folders", "text"}`: `count` is the number of old copies, each counted once by its real (resolved) path, also when two recorded tools share a folder or their folders resolve to one real folder; `folders` lists the tool skills folders that hold them (root-relative as the tools table names them, sorted, each once)
- **And** `text` is `<count> specone skill copies in <folders, comma-separated> are older than this specone (<version>): update them with `<init command>``, and with `count` 1 `1 specone skill copy in <folder> is older than this specone (<version>): update it with `<init command>``
- **And** `<init command>` is `.specone/bin/specone init` when the project has that launcher, else `specone init`; the text output shows `text` as one line directly above the next step (below the update notice line, UPDATE-NOTICE-AC03), and `action`, `command`, `cli_command`, `owner_command` and `reason` are unchanged
- **And** the status skill and the spec skill's Finish show `skills_outdated.text`, when set, directly before the `Next:` line, as they show `update.text`

### SKILLS-STALE-AC02: No line when the copies follow the CLI

- **Given** a project where `specone init` would change no skill copy without `--replace-skills`
- **When** `specone next` runs
- **Then** `skills_outdated` is null and the text output has no extra line
- **And** this holds for copies equal to this CLI's skills, for a folder with a link to this CLI's skills for each skill it ships (a submodule install), for a link that git wrote as a plain file in a clone without symlink support (it holds the same link text), for copies the user edited (init reports those as conflicts), for links that point elsewhere, for a project with no `tools` line or no skill copies, and for `claude` when `.claude/settings.json` enables the specone plugin (FIX-BATCH-AC02: the plugin provides those skills)
- **And** `specone next` writes nothing for this check; a `tools` line that is missing, not a list or names only unknown tools, or any read error during the check gives null for the whole check, no error and an unchanged exit code; with a missing or invalid release hash list, no copy counts as an earlier release (SKILL-UPGRADE-AC02)

## Constraints and non-goals

- Code: `specone next` reuses init's own plan (`tools.plan_tools` without `--replace-skills`, with the running CLI's portable skills and the shipped `skill-releases.json`) and counts its `update` and `remove` items, plus `copy` and `link` items only in a folder that already holds a planned `specone-*` entry (Glossary); a link file is left out, and `claude` is left out when FIX-BATCH-AC02 applies. No version stamp is added to the copies. Reason: a stamp would warn after every upgrade even when the skills did not change, and init leaves an unchanged copy as it is, so the line would never go away; the hash list already knows every earlier release.
- `specone init` needs no change: it already updates old copies and reports conflicts with the `--replace-skills` command (SKILL-UPGRADE-AC01, INIT-CONFLICT-HELP-AC01).
- `skills_outdated` is always present in `specone.next/1` (an object or null) and is added to docs/schemas/next-1.schema.json; docs/cli-json.md lists it; docs/install.md Upgrade says `specone next` names old skill copies.
- Speed: the check hashes only the skill copies of recorded tools; it makes no git call and no network call.
- Non-goal: edited copies are not reported here; init already names them as conflicts.
- Non-goal: the guard hook, `specone context` and other commands do not run the check.
- The two skill lines stay within the skills' text budgets; `make skills` and `make skill-releases` run after the change.
- No new dependency, no new command, no new flag.
- Standard: the line follows the update notice (UPDATE-NOTICE): one line above the next step, nothing else changes.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-25: Created (owner: add SKILLS-STALE to v0.33; a project had 0.28.0 skills with a 0.32.0 CLI and nothing warned).
- 2026-12-26: Done (full lane); change note changes/2026-12-26-skills-stale.md.
