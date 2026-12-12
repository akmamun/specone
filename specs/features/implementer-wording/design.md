# Design: Implementer: lane scope, replan route, no second way, focused tests, turn cap (IMPLEMENTER-WORDING)

## Host plan

None.

## Approach

Text-only edits in the agent files and `when-stuck.md`. Each rule lives in one file (skill-trim pattern), so SKILL.md does not grow. Portable copies come only from `make skills`. Tests are text tests in the existing `test_skill_*.py` files, one subTest per copy.

- AC02/AC03 go in `when-stuck.md` **Agent results**, where every `blocked` is handled. Rejected: a new step in SKILL.md (route size ceiling, rule in two places).
- AC05 is fixed at 80 in each agent file. Rejected: derive it from config (needs CLI code; spec non-goal).
- Risk: four tests of other specs (SKILL-DONE, SKILL-PLAN, SKILL-REVIEW, SKILL-SPEC-REVIEW) assert `maxTurns` 60. Their AC text has no number; only the asserted value changes.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/agents/implementer.md | description; step 1 design.md only when `design.file`; lane scope; blocked `file` -> plan step revises; `pattern` blocked; step 4 focused tests; maxTurns 80 | IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04, IMPLEMENTER-WORDING-AC05 |
| plugin/agents/test-writer.md | maxTurns 80; no Makefile target | IMPLEMENTER-WORDING-AC04, IMPLEMENTER-WORDING-AC05 |
| plugin/agents/architect.md | maxTurns 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/agents/knowledge-curator.md | maxTurns 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/agents/reviewer-security.md | maxTurns 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/agents/reviewer-spec-compliance.md | maxTurns 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/agents/spec-reviewer.md | maxTurns 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/skills/implement/when-stuck.md | Agent results: full-lane `blocked`+`file` -> `replan` once, no question; repeat or no `file` -> ask; `pattern` -> ask | IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03 |
| plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md | generated (`make skills`) | IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03 |
| plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md | generated | IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04, IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-plan/references/architect.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-security.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-security/references/reviewer-security.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-spec-compliance.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-verify/references/reviewer-spec-compliance.md | generated | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/src/specone/templates/skills/specone-spec/references/spec-reviewer.md | generated | IMPLEMENTER-WORDING-AC05 |
| docs/decisions/0027-bounded-agents-and-handoff.md | Amendment (2026-12-12, IMPLEMENTER-WORDING): full-lane `blocked`+`file` -> `replan` once; maxTurns 80 | IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC05 |
| specs/features/skill-implement/spec.md | History line only (AC text unchanged) | IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC05 |
| plugin/cli/tests/test_skill_implement.py | new tests; AC07 maxTurns 60 -> 80 | IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04, IMPLEMENTER-WORDING-AC05 |
| plugin/cli/tests/test_skill_done.py | asserted maxTurns 60 -> 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/tests/test_skill_plan.py | asserted maxTurns 60 -> 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/tests/test_skill_review.py | asserted maxTurns 60 -> 80 | IMPLEMENTER-WORDING-AC05 |
| plugin/cli/tests/test_skill_spec_review.py | asserted maxTurns 60 -> 80 | IMPLEMENTER-WORDING-AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `unittest` | python >=3.11 | stack.md |
| Claude Code subagent front matter `maxTurns` (plugin agents) | current Claude Code docs, read 2026-12-12 | https://code.claude.com/docs/en/sub-agents |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for AC01-AC04: implementer.md text (design.file, lane scope, description, plan step revises, `"pattern"`, trace[].tests, run once as it is, no "whole suite"); implementer.md and test-writer.md name no Makefile target; when-stuck.md replan-once text; one subTest per copy (covers: IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04; reuse: agent_fields (plugin/cli/tests/test_skill_implement.py:138), with_parts (plugin/cli/tests/flow_support.py:266), copy subTests (plugin/cli/tests/test_skill_review.py:1294))
- [ ] 1.2 Write failing tests for AC05: every plugin/agents/*.md and its references copies have maxTurns 80; change the asserted 60 to 80 at test_skill_implement.py:818, test_skill_done.py:501, test_skill_plan.py:362, test_skill_review.py:815, test_skill_spec_review.py:782 (covers: IMPLEMENTER-WORDING-AC05; reuse: agent_fields (plugin/cli/tests/test_skill_implement.py:138))
- [ ] 2.1 Edit implementer.md: description, step 1, Files rule by lane, blocked `file` route, `pattern` blocked, step 4 focused tests (covers: IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04; reuse: skill-trim rule-in-one-file (plugin/cli/tests/flow_support.py:266))
- [ ] 2.2 Edit when-stuck.md Agent results: replan once for full-lane `blocked`+`file`, else ask (covers: IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03; reuse: existing `replan` wording in plugin/skills/implement/full-lane.md:57)
- [ ] 2.3 Set maxTurns 80 in all 7 agent files (covers: IMPLEMENTER-WORDING-AC05; reuse: existing front matter field (plugin/agents/implementer.md:6))
- [ ] 2.4 Regenerate portable copies with `make skills` (covers: IMPLEMENTER-WORDING-AC01, IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC03, IMPLEMENTER-WORDING-AC04, IMPLEMENTER-WORDING-AC05; reuse: skills target (Makefile:79))
- [ ] 2.5 Add the D0027 amendment and the SKILL-IMPLEMENT History line (covers: IMPLEMENTER-WORDING-AC02, IMPLEMENTER-WORDING-AC05; reuse: Amendment section form (docs/decisions/0027-bounded-agents-and-handoff.md:46))
