# Change note: Knowledge stays true after a feature is done (KNOWLEDGE-FRESH)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/knowledge-fresh/spec.md`
- Commit range: 3eca73295cf46909e9ec878e321dbef74493eb08..HEAD
- Review: 8 findings; by severity: blocker 0, major 1, minor 7, nit 0; by lens: security 1, spec-compliance 1, task 6; open 0, fixed 8, waived 0.

## What changed

- `specone validate` now warns `knowledge_source_moved` when a knowledge entry cites a line that no longer shows any of the entry's backticked terms (3 lines either way). The message names the nearest line that holds one, or says no line does.
- `specone validate` warns `patterns_over_budget` when an app's pattern files hold more than `[knowledge] patterns_token_budget` tokens (default 8,000), and `pattern_heading_bad` for a pattern heading with odd backticks or over 80 characters. Pattern files no longer get `file_over_budget` from `specone context`.
- The done step's knowledge curator now also returns `replace` and `drop` items for entries that cite a file the spec changed, and the done step applies them. It only edits `.md` files inside the app's knowledge folder.
- This repository's per-spec pattern files (70 in the cli app, 1 in the action app) are merged into each app's `patterns.md` and removed; every moved citation is re-cited or dropped.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| KNOWLEDGE-FRESH-AC01 | new | plugin/cli/tests/test_knowledge_fresh_moved.py |
| KNOWLEDGE-FRESH-AC02 | new | plugin/cli/tests/test_knowledge_fresh_text.py |
| KNOWLEDGE-FRESH-AC03 | new | plugin/cli/tests/test_knowledge_fresh_repo.py, plugin/cli/tests/test_next_suggest_owner.py |
| KNOWLEDGE-FRESH-AC04 | new | plugin/cli/tests/test_knowledge_fresh_budget.py |

## Decisions made during the work

- Owner, 2026-12-25: the one-off merge may merge, shorten and drop entries that only restate an approved spec AC, since dropping only superseded and repeated entries could not reach the 8,000-token budget (AC03 re-approved).
- No waivers and no forced moves.

## Follow-ups

- none
