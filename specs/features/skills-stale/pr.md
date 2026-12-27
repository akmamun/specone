feat(SKILLS-STALE): specone next says when a project's skill copies are older than the CLI

## What changed

`specone next` names the specone skill copies in a recorded AI tool's skills folder that are older than the running CLI, with the `specone init` command that updates them. The line shows right above the next step (below the update notice), and `specone next --json` has `skills_outdated` (`count`, `folders`, `text`, or null). It reuses init's own plan, so current copies, links, edited copies, foreign links and plugin-provided Claude Code skills show nothing, and a read error shows nothing. The status and spec skills show the line directly before `Next:`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SKILLS-STALE-AC01 | next names old skill copies and the fix | plugin/cli/tests/test_skills_stale.py |
| SKILLS-STALE-AC02 | No line when the copies follow the CLI | plugin/cli/tests/test_skills_stale.py |

## Red and green

- Red: `make -C ../.. test-spec SPEC=SKILLS-STALE`, exit 2, 2.5 s (2026-12-25).
- Green: `make -C ../.. test-spec SPEC=SKILLS-STALE`, exit 0, 2.7 s (2026-12-25).

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-26-skills-stale.md](changes/2026-12-26-skills-stale.md)
