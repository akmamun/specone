feat(KNOWLEDGE-FRESH): knowledge stays true after a feature is done

## What changed

- `specone validate` warns `knowledge_source_moved` when a cited line no longer shows any of the entry's terms, and names the nearest line that does.
- `specone validate` warns `patterns_over_budget` (`[knowledge] patterns_token_budget`, default 8,000) and `pattern_heading_bad`; pattern files no longer get `file_over_budget`.
- The done step's curator returns `replace` and `drop` items for entries that cite a changed file; the done step applies them, only to `.md` files in the app's knowledge folder.
- This repository's 71 per-spec pattern files are merged into each app's `patterns.md` and removed; every moved citation is fixed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| KNOWLEDGE-FRESH-AC01 | A moved citation is a warning with the new line | test_knowledge_fresh_moved.py |
| KNOWLEDGE-FRESH-AC02 | The done step updates the entries a spec touched | test_knowledge_fresh_text.py |
| KNOWLEDGE-FRESH-AC03 | The per-spec pattern files are merged once in this build | test_knowledge_fresh_repo.py, test_next_suggest_owner.py |
| KNOWLEDGE-FRESH-AC04 | Pattern files are checked for size and headings | test_knowledge_fresh_budget.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=KNOWLEDGE-FRESH | 2 | 2026-12-25T13:38:10Z (1.9 s) |
| green | make -C ../.. test-spec SPEC=KNOWLEDGE-FRESH | 0 | 2026-12-25T13:48:41Z (5.2 s) |

## Review

Review: 8 findings; by severity: blocker 0, major 1, minor 7, nit 0; by lens: security 1, spec-compliance 1, task 6; open 0, fixed 8, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-knowledge-fresh.md](changes/2026-12-25-knowledge-fresh.md)
