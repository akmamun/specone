# Change note: Implementer: lane scope, replan route, no second way, focused tests, turn cap (IMPLEMENTER-WORDING)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/implementer-wording/spec.md`
- Commit range: 6e893cb..HEAD

## What changed

The implementer agent reads `design.md` only when `specone context`
returns one, so the quick lane is no longer sent to a file it never has; in
the quick lane any non-test file the task needs may change, while the full
lane keeps its Files to change lock. A full-lane implementer that needs a
file outside the plan returns `blocked` with `file`, and the implement step
now replans once without asking you; a second time, or a `blocked` without
`file`, is still asked. When a `patterns` entry covers the need but does not
fit, the implementer stops with `"pattern": "<entry heading>"` instead of
writing a second way. While coding, the implementer runs only the test
files of its ACs (the full suite still runs in the green run and verify).
Every agent's `maxTurns` is now 80, above the 60-call tool budget, so an
agent reaches its handoff before the host stops it. The portable skill
copies were regenerated with `make skills`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| IMPLEMENTER-WORDING-AC01: Implementer scope by lane | new | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC02: One route for a file outside the plan | new | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC03: No second way | new | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC04: Focused tests while coding | new | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC05: Turn cap above the tool-call budget | new | plugin/cli/tests/test_skill_implement.py, test_skill_done.py, test_skill_plan.py, test_skill_review.py, test_skill_spec_review.py |

## Decisions made during the work

- D0027 amendment (owner-approved with this spec): a full-lane `blocked`
  naming a file outside the plan goes to `replan` once without a question;
  agents' `maxTurns` is 80. D0027's status line names both amendments.
- SKILL-IMPLEMENT gets a History line; its AC text is unchanged (precedent).
  Four tests of other specs (SKILL-DONE, SKILL-PLAN, SKILL-REVIEW,
  SKILL-SPEC-REVIEW) assert 80 instead of 60; their AC text names no number.
- No waivers and no forced moves.

## Follow-ups (owner decisions, end-of-batch round)

- SKILL-IMPLEMENT-AC04's text still says every `blocked` is shown to the
  user (F1).
- "Replan once per file" is not recorded anywhere, so it relies on the
  session's memory (F3).
- The no-question replan can bring any file into scope, including config,
  CI or package files, with no limit (F4, security).
