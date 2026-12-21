---
id: DESC-TRIM
title: Shorter agent and internal-skill descriptions
status: active
owner: akmamun
app: cli
code:
  - plugin/agents/architect.md
  - plugin/agents/implementer.md
  - plugin/agents/knowledge-curator.md
  - plugin/agents/reviewer-security.md
  - plugin/agents/reviewer-spec-compliance.md
  - plugin/agents/spec-reviewer.md
  - plugin/agents/test-writer.md
  - plugin/skills/done/SKILL.md
  - plugin/skills/implement/SKILL.md
  - plugin/skills/plan/SKILL.md
  - plugin/skills/review/SKILL.md
  - plugin/skills/verify/SKILL.md
  - plugin/cli/src/specone/templates/skills/
tests: []
depends_on: [PLUGIN-BASE, IMPLEMENTER-WORDING]
last_reviewed: 2026-12-19
---

# Shorter agent and internal-skill descriptions

## Purpose

Claude Code loads the description of every agent and skill into each session, so it knows what it can start. The 7 specone agents and the 5 internal build steps have long descriptions, about 4,100 characters together, that repeat rules already written in their bodies. The official docs ask for short descriptions with the detail in the body. This spec cuts those 12 descriptions to at most 2,200 characters in total, about 475 tokens less in every session. For the 5 skills it also leaves more of the skill listing budget, which the skills docs cap at about 1% of the context window, for the commands users type.

## Users and scenarios

- Every Claude Code session with specone installed loads less text before any work starts.

## Requirements

- When Claude Code lists specone's agents and internal steps, the system shall give each one a short description that names who starts it.

## Acceptance criteria

### DESC-TRIM-AC01: Short agent descriptions

- **Given** the 7 files in `plugin/agents/`
- **When** their front matter is read
- **Then** each `description` is one line of at most 200 characters whose last sentence starts with `Used by ` and names every skill that starts the agent (table below); the implementer's still names the quick-lane and full-lane file scope (IMPLEMENTER-WORDING-AC01)

### DESC-TRIM-AC02: Short internal-step descriptions

- **Given** the internal-step skills `done`, `implement`, `plan`, `review` and `verify`
- **When** their front matter is read
- **Then** each `description` is one line of at most 160 characters that starts with `Internal step of /specone:spec.` and ends with `Not for direct use.`; the 12 descriptions of AC01 and AC02 together are at most 2,200 characters; `user-invocable: false` stays

## Constraints and non-goals

- Only `description` lines change; no rule, step or wording in a body changes. Every existing test that reads these files passes without edits to its assertions.
- Each description is a single physical line, is not empty, and has no colon followed by a space.
- After the edit, `make skills` is run: every portable `SKILL.md` and every `references/` copy of an agent file equals what `make skills` renders from its source (the portable copies say `specone-spec` where the source says `/specone:spec`).
- Callers named in `Used by` (from the skills that start each agent): architect: plan; implementer: implement; knowledge-curator: init, done; reviewer-security: review, security; reviewer-spec-compliance: implement, review, verify; spec-reviewer: spec; test-writer: implement, fix.
- The "Find the CLI" block stays in every skill: PLUGIN-BASE-AC06 requires identical copies, and each skill must work alone.
- Rejected option: removing the "When to use" sections of `fix`, `security` and `review` (they hold rules or facts the description lacks, and tests pin them).
- The six user commands (`spec`, `fix`, `help`, `init`, `security`, `status`) keep their descriptions: they decide when Claude offers a command.
- Source: skills and agents audit against the official Claude Code docs (skills, sub-agents, plugins reference), 2026-12-19.

## Glossary

- **Description:** the `description` line in an agent's or skill's front matter, which Claude Code shows in its listing.
- **Front matter:** the `key: value` lines between the `---` marks at the top of a file.
- **Internal step:** a skill with `user-invocable: false` that `/specone:spec` runs; users do not type it.
- **Portable copy:** the `specone-<skill>` folder that `make skills` generates for other tools, with agent files under `references/`.

## Open questions

## History

- 2026-12-19: Created.
- 2026-12-19: Done (full lane); change note changes/2026-12-19-desc-trim.md.
- 2026-12-21: The `help` description changed by GUARD-GAPS-AC03; it names no other tool (owner approval of GUARD-GAPS, D0057).
