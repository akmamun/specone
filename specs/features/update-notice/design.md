# Design: UPDATE-NOTICE

## Host plan

None.

## Approach

A new module `update.py` decides whether the check is on, reads or refreshes a small cache in the user cache folder with one `urllib.request` call (2-second timeout), compares versions as three numbers and builds the notice text for the install type, found from where the running CLI lives. `run_next` adds `update` to its data and the notice line above the next step in its text. help, status and the spec skill's Finish show `update.text` right before `Next:`.

## Files to change

- plugin/cli/src/specone/update.py (UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03, UPDATE-NOTICE-AC04)
- plugin/cli/src/specone/context.py (UPDATE-NOTICE-AC03)
- plugin/skills/help/SKILL.md, plugin/skills/status/SKILL.md, plugin/skills/spec/SKILL.md (UPDATE-NOTICE-AC03)
- docs/schemas/next-1.schema.json, docs/cli-json.md, docs/install.md, README.md (UPDATE-NOTICE-AC03)

## Tasks

- [ ] 1. CLI: tests then the check, cache, version compare and notice text (UPDATE-NOTICE-AC01, UPDATE-NOTICE-AC02, UPDATE-NOTICE-AC03, UPDATE-NOTICE-AC04). reuse: plugin/cli/src/specone/context.py:1715 (run_next)
- [ ] 2. Skills and docs: tests then the notice line in help, status and spec, schema and docs (UPDATE-NOTICE-AC03). new pattern: a notice line above the Next line
