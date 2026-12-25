# Change note: specone next says when a project's skill copies are older than the CLI (SKILLS-STALE)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/skills-stale/spec.md`
- Commit range: 3eca73295cf46909e9ec878e321dbef74493eb08..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## What changed

`specone next` now says when the specone skill copies in a recorded AI tool's skills folder are older than the running CLI, for example `2 specone skill copies in .agents/skills are older than this specone (0.33.0): update them with `.specone/bin/specone init``. The line shows right above the next step, below the update notice when there is one, and the JSON has `skills_outdated` (`count`, `folders`, `text`, or null). It uses init's own plan, so it shows nothing for current copies, links to this CLI's skills, edited copies (init reports those), links that point elsewhere, or Claude Code skills that the specone plugin provides. Any read error shows nothing. The status skill and the spec skill's Finish show the line directly before `Next:`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SKILLS-STALE-AC01 | new | plugin/cli/tests/test_skills_stale.py |
| SKILLS-STALE-AC02 | new | plugin/cli/tests/test_skills_stale.py |

## Decisions made during the work

- UPDATE-NOTICE-AC03 got an "Amended by SKILLS-STALE" History line (AC text unchanged): the skills line goes between the notice line and the next step.
- When two recorded tool folders resolve to one real folder, a copy counts once and `folders` names both folders (review F3).
- The spec skill's Finish line was kept short so the five route skills stay inside the SKILL-TRIM size budget.
- Waivers: none. Forced moves: none.

## Follow-ups

- None.
