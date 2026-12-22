# Design: COMMAND-CONSISTENCY

## Host plan

None.

## Approach

The CLI keeps one `command` per step and names the user's form through the existing `skill_ref`; init, the no-config error, the upgrade reason and the stale re-approve step use it, with `specone init` in a terminal as the second form. `--help` gets three groups. Each portable skill copy carries one rule that turns every form into its tool's form. The help skill ends with one `Next:` line; done, verify, spec and status reuse the context call they already make instead of repeating CLI calls. README and docs/install.md say the same update and suggestion sentences.

## Files to change

- plugin/cli/src/specone/cli.py, init.py, project.py, context.py, state.py (AC02, AC03, AC04)
- plugin/cli/src/specone/tools.py (AC02: the portable rule)
- plugin/skills/help, done, verify, spec, status, fix, init, security skill files (AC01, AC02, AC05)
- README.md, docs/install.md, docs/cli-json.md, plugin/cli/ARCHITECTURE.md (AC03, AC04)

## Tasks

- [ ] 1. CLI: tests then one skill form per tool, CLI messages and three help groups (COMMAND-CONSISTENCY-AC02, COMMAND-CONSISTENCY-AC03, COMMAND-CONSISTENCY-AC04). reuse: plugin/cli/src/specone/project.py:126 (skill_ref)
- [ ] 2. Skills and docs: tests then the help Next line, the portable rule, the docs sentences and fewer CLI calls (COMMAND-CONSISTENCY-AC01, COMMAND-CONSISTENCY-AC02, COMMAND-CONSISTENCY-AC04, COMMAND-CONSISTENCY-AC05). reuse: plugin/cli/src/specone/tools.py:384 (PORTABLE_RULE)
