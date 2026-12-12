# Design: Replan guard (REPLAN-GUARD)

## Host plan

None.

## Approach

Skill text only. One rule block, "Replan guard", lives in `when-stuck.md` Agent results (the one place every `blocked` is handled); `full-lane.md`'s changed-file route points to it instead of repeating it (one pattern). The plan step's revision rule in `plan/SKILL.md` step 6 adds the file to `## Auto-replans` in `design.md` when the reason came from an automatic replan. Portable copies come from `make skills`.

Rejected: a CLI change to `specone handoff` (the owner chose `design.md`, which is committed); repeating the sensitive-file list in two skill files.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/skills/implement/when-stuck.md | Replan guard: sensitive files, once per file, cap of three, read `## Auto-replans` | REPLAN-GUARD-AC01, REPLAN-GUARD-AC02 |
| plugin/skills/implement/full-lane.md | changed-file route applies the Replan guard first | REPLAN-GUARD-AC01, REPLAN-GUARD-AC02 |
| plugin/skills/plan/SKILL.md | revision for an automatic replan adds `- <file>` under `## Auto-replans` | REPLAN-GUARD-AC03 |
| plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md | generated | REPLAN-GUARD-AC01, REPLAN-GUARD-AC02 |
| plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md | generated | REPLAN-GUARD-AC01, REPLAN-GUARD-AC02 |
| plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md | generated | REPLAN-GUARD-AC03 |
| specs/features/implementer-wording/spec.md | History line (AC text unchanged) | REPLAN-GUARD-AC01 |
| docs/decisions/0027-bounded-agents-and-handoff.md | one line in the 2026-12-12 amendment | REPLAN-GUARD-AC01 |
| plugin/cli/tests/test_replan_guard.py | New: text tests, one subTest per copy | REPLAN-GUARD-AC01, REPLAN-GUARD-AC02, REPLAN-GUARD-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `unittest`, `re` | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests: when-stuck.md names every sensitive kind from AC01 (`.specone/`, `.github/`, `Makefile`, each package/lock name, the full-lane test-file definition) and asks instead of `replan`; full-lane.md's changed-file route points to the guard; the once-per-file and cap-of-three rule reads `## Auto-replans` with a missing list as zero; plan/SKILL.md adds `- <file>` under `## Auto-replans` only for an automatic replan, path without `./`; one subTest per copy (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02, REPLAN-GUARD-AC03; reuse: copy subTests (plugin/cli/tests/test_skill_wording.py))
- [x] 2.1 when-stuck.md: Replan guard block in Agent results (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02; reuse: existing Agent results bullet (plugin/skills/implement/when-stuck.md:43))
- [x] 2.2 full-lane.md: the changed-file route applies the Replan guard before `replan` (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02; reuse: the route text (plugin/skills/implement/full-lane.md:57))
- [x] 2.3 plan/SKILL.md step 6: record the automatic replan under `## Auto-replans` (covers: REPLAN-GUARD-AC03; reuse: revision rule (plugin/skills/plan/SKILL.md:133))
- [x] 2.4 History line in IMPLEMENTER-WORDING and one line in the D0027 2026-12-12 amendment; `make skills` (covers: REPLAN-GUARD-AC01; reuse: generator (Makefile:79))
- [x] 3.1 Write failing tests for the task-review fixes: the guard names `.claude/`, `.agents/`, `AGENTS.md`, `CLAUDE.md` and the spec's own folder; names compared without regard to case; a plain relative path has no `.` or `..` part; more than one file outside the plan at once is asked; when the owner approves, implement returns `replan` with `owner approved: <file>: <answer>`; full-lane keeps undo-and-restart for a changed test file with no question and applies the guard before `replan`; plan step 6 adds exactly the one file, adds no line for `owner approved:`, and creates `## Auto-replans` when missing (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02, REPLAN-GUARD-AC03; reuse: copy subTests (plugin/cli/tests/test_replan_guard.py))
- [x] 3.2 when-stuck.md: the new sensitive kinds, case and path rules, several files at once, the owner-approved route (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02; reuse: Replan guard block (plugin/skills/implement/when-stuck.md:48))
- [x] 3.3 full-lane.md: changed test file keeps undo-and-restart without a question; several changed files are asked (covers: REPLAN-GUARD-AC01, REPLAN-GUARD-AC02; reuse: route text (plugin/skills/implement/full-lane.md:52))
- [x] 3.4 plan/SKILL.md step 6: exactly one file, the `owner approved:` reason adds no line, create the heading when missing; `make skills` (covers: REPLAN-GUARD-AC03; reuse: revision rule (plugin/skills/plan/SKILL.md:133))
- [x] 3.5 Write a failing test: the Replan guard asks for a `file` with a colon or starting with `owner approved` (covers: REPLAN-GUARD-AC01; reuse: copy subTests (plugin/cli/tests/test_replan_guard.py))
- [x] 3.6 when-stuck.md: add the colon and `owner approved` cases to the plain relative path rule; `make skills` (covers: REPLAN-GUARD-AC01; reuse: Replan guard block (plugin/skills/implement/when-stuck.md:58))
