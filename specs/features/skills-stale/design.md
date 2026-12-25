# Design: SKILLS-STALE

## Host plan

None.

## Approach

A new function `tools.outdated_copies(root, names, skills_dir)` runs `plan_tools` (no `--replace-skills`) and keeps the old copies: `update` and `remove` items, and `copy`/`link` items only in a tool folder that already holds a planned `specone-*` entry; link files (`_is_link_file`) never count. Items are counted once by resolved real path. `_run_next` reads the recorded tools (init's `recorded_tools`, without `claude` when `claude_plugin_enabled`), calls it inside a broad `try` (any error gives null), builds `skills_outdated` with the launcher-aware init command, and puts its text line directly above the next step, below the update notice. The spec and status skills show `skills_outdated.text` before `Next:`.

## Files to change

- plugin/cli/src/specone/tools.py (SKILLS-STALE-AC01, SKILLS-STALE-AC02)
- plugin/cli/src/specone/context.py (SKILLS-STALE-AC01, SKILLS-STALE-AC02)
- plugin/skills/spec/SKILL.md, plugin/skills/status/SKILL.md (SKILLS-STALE-AC01)
- docs/schemas/next-1.schema.json, docs/cli-json.md, docs/install.md (SKILLS-STALE-AC01)

## Tasks

- [ ] 1. CLI: tests then the old-copy count and the `skills_outdated` field and line in `specone next` (SKILLS-STALE-AC01, SKILLS-STALE-AC02). reuse: plugin/cli/src/specone/tools.py:916 (plan_tools)
- [ ] 2. Skills and docs: tests then the line in the spec and status skills, schema, cli-json and install docs (SKILLS-STALE-AC01). reuse: plugin/skills/status/SKILL.md:98 (update.text line)
