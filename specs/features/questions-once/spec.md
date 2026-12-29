---
id: QUESTIONS-ONCE
title: Ship the question rules once, not in every skill
status: active
owner: akmamun
app: cli
code:
  - plugin/skills/
  - plugin/cli/src/specone/templates/skills/specone-done/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-done/change-note-rules.md
  - plugin/cli/src/specone/templates/skills/specone-done/knowledge.md
  - plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md
  - plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md
  - plugin/cli/src/specone/templates/skills/specone-init/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-review/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-review/findings.md
  - plugin/cli/src/specone/templates/skills/specone-security/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-security/triage.md
  - plugin/cli/src/specone/templates/skills/specone-security/upgrades.md
  - plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-spec/review-and-approval.md
  - plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-verify/failures.md
  - plugin/cli/src/specone/tools.py
tests:
  - plugin/cli/tests/test_questions_once.py
depends_on: [OWNER-INPUT]
last_reviewed: 2026-12-27
---

# Ship the question rules once, not in every skill

## Purpose

Every asking skill carries its own byte-identical `questions.md` (9 skills in
the plugin, 9 again in the portable copies): about 7 KB × 18 ≈ 126 KB of the
dist. With OWNER-INPUT merged, the dist is 2264 KB against its 2250 KB budget
(DIST-SIZE), so `make dist` fails. Keeping the rules in one file per skill tree
brings the dist back under budget, keeps the install small, and means a rule
change is made in one place.

## Users and scenarios

- A maintainer changes a question rule once, in one file, and every skill
  follows it.
- A user installs specone; the install is about 110 KB smaller.
- A skill runs on its own (`/specone:fix`, `$specone-security`) and still
  finds the question rules.

## Requirements

- When the dist is built, the system shall hold one `questions.md` in the
  plugin skills and one in the portable copies.
- When a skill asks the owner something, the system shall point it to that
  one file, and the link shall resolve wherever the skills are installed.

## Acceptance criteria

### QUESTIONS-ONCE-AC01: One question-rules file per skill tree

- **Given** `plugin/skills/` and the portable copies `make skills` writes
- **When** the files are listed
- **Then** `plugin/skills/spec/questions.md` is the only `questions.md` under
  `plugin/skills/`, and `specone-spec/questions.md` is the only one in the
  portable copies (the copy keeps its `make skills` rendering)
- **And** the rule line at the top of each asking SKILL.md and part file in
  the other skills (`fix`, `security`, `init`, `implement`, `plan`, `review`,
  `verify`, `done`) names `${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md`
  in the plugin (the documented way to share a file between a plugin's
  skills) and links `../specone-spec/questions.md` in the copies; every
  other mention of "questions.md" in those files names the same path
- **And** a test checks both trees: exactly one `questions.md`, and every
  reference to a `questions.md` in a skill file resolves to an existing file
  (with `${CLAUDE_PLUGIN_ROOT}` read as `plugin/`)

### QUESTIONS-ONCE-AC02: The link works wherever skills are installed

- **Given** the Claude Code plugin, and `specone init --tools <tool>` for
  every tool that gets copied skills
- **When** the skills are installed
- **Then** the plugin ships `skills/spec/` with every other skill, and init
  writes `specone-spec` whenever it writes any other `specone-*` skill, so
  the relative link resolves in every install
- **And** a test runs `specone init --tools codex` in a fixture and checks
  that `../specone-spec/questions.md` resolves from each copied skill folder
- **And** `claude plugin validate ./plugin --strict` (`make plugin-check`)
  still passes

### QUESTIONS-ONCE-AC03: The dist is back under its budget

- **Given** the v0.34 branch with OWNER-INPUT and this spec merged
- **When** `make dist` runs
- **Then** the dist is at or under the 2250 KB budget, with no change to
  `DIST_MAX_KB`, and the size line shows the saving since `dist-v0.33.0`
- **And** the existing DIST-SIZE tests pass unchanged

## Constraints and non-goals

- Changes CLEAR-QUESTIONS-AC01 by an `Amended by QUESTIONS-ONCE` History line
  in clear-questions/spec.md, written by the build, with no AC rewrite: the
  "same rule text in each skill folder" becomes one rule file per skill tree,
  linked from each asking file. Its test
  `test_CLEAR_QUESTIONS_AC01_one_rule_in_every_asking_skill` checks the new
  form. Owner decision 2026-12-27 (dedupe chosen over raising the budget or
  trimming the rules).
- The rule text itself does not change, only where it lives.
- Checked 2026-12-27: the Claude Code skills docs say `${CLAUDE_PLUGIN_ROOT}`
  is for "files bundled anywhere in the plugin, including resources shared
  between the plugin's skills". The Agent Skills spec says nothing about
  links that leave a skill folder; the copies rely on init always writing
  every `specone-*` skill together (AC02). The build re-reads the docs
  first (CLAUDE.md rule 8), and the release live check confirms a plugin
  skill run alone (`/specone:fix`) reads the shared file.
- Not in scope: rendering the portable copies at install time instead of
  shipping them (about 428 KB more). That is a larger change and would be its
  own proposal.
- No new dependency.

## Glossary

- **Skill tree:** the set of skill folders installed together: the plugin's
  `skills/`, or a tool's copied `specone-*` folders.

## Open questions

## History

- 2026-12-27: Created from the OWNER-INPUT merge: dist 2264 KB over the
  2250 KB budget; owner chose dedupe.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-questions-once.md.
- 2026-12-28: Amended by owner decision 2026-12-28 (docs/proposals/2026-12-28-dist-budget.md): `DIST_MAX_KB` is 2400 KB (was 2250), for the v0.34 guard code; AC text unchanged otherwise.
- 2026-12-29: design.md names `plugin/cli/src/specone/tools.py`, where the link rewrite is, not `scripts/dist.py` (review F1). The plugin's part files also say where `${CLAUDE_PLUGIN_ROOT}` is, because Claude Code fills it in only in `SKILL.md` (audit PL-07). AC text unchanged.
