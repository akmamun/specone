# Change note: Skill wording: portable references, stdin rule, verify and done text, requirement check (SKILL-WORDING)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/skill-wording/spec.md`
- Commit range: 6e893cb..HEAD (stacked on IMPLEMENTER-WORDING)

## What changed

The portable `specone-fix` skill now ships `references/test-writer.md`,
because the fix skill names the agent file the way the other skills do. All
nine skills with the free-text rule now say the same thing: a fixed literal
note such as `"start"` may stay on the command line, while text from the
user, a file, an agent or a `<placeholder>` goes on stdin; the four notes
that still held a placeholder now use `--note -` with stdin. Verify names
both test commands it looked for (the spec's front matter `test` and the
app's `test`) instead of "Both are null". Done step 0 now stops before
writing anything when an open major finding exists, as the done guard
would. The spec reviewer checks that every Requirement is covered by an AC.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SKILL-WORDING-AC01: Portable references exist | new | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC02: One stdin rule | new | plugin/cli/tests/test_skill_wording.py, test_skill_review16.py, test_skill_verify.py, test_skill_review.py |
| SKILL-WORDING-AC03: Verify names both test commands | new | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC04: Done stops early on open majors | new | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC05: Requirements covered | new | plugin/cli/tests/test_skill_wording.py |

## Decisions made during the work

- Owner: AC02's "quoted option value" means the six free-text options in a
  command the agent runs (glossary). `--cmd`, `--test-command` and the
  owner-typed `--reason "<their reason>"` (HUMAN-ONLY-AC05) stay as they are.
- SKILL-DONE and SKILL-SPEC-REVIEW get a History line; AC text unchanged.
- Review fix: the placeholder regex is shared from `test_skill_review16.py`
  instead of copied (one pattern).
- No waivers and no forced moves.

## Follow-ups

- SKILL-DONE-AC01 and SKILL-SPEC-REVIEW-AC01 text still describe the old
  behavior; part of the end-of-batch AC rewrite for owner re-approval.
