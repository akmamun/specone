# Change note: A shorter README and an easier docs site (DOCS-SITE-TIDY)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/docs-site-tidy/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 14 findings; by severity: blocker 0, major 1, minor 6, nit 7; by lens: security 5, spec-compliance 9; open 0, fixed 14, waived 0.

## What changed

This note covers the change after the earlier note `2026-12-28-docs-site-tidy.md`.

- DOCS-SITE-TIDY-AC07: the Guide menu lists one page per task: Build a feature, Fix a bug, Existing projects, Review pull requests and Project knowledge, then How it works and Spec format.
- DOCS-SITE-TIDY-AC05: the README keeps a "What you can do" table with one row per task, a link and a command.
- DOCS-SITE-TIDY-AC06: the home page has a "Choose a task" table that links the same pages.
- "Review pull requests" now says what the review Action sends to the LLM provider (the spec, its changed code, the linked tests and a stack summary) and when a run can pass `budget-usd` by one call.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DOCS-SITE-TIDY-AC01 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC02 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC03 | unchanged | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_readme_security.py` |
| DOCS-SITE-TIDY-AC04 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC05 | changed | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC06 | changed | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC07 | changed | `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC08 | unchanged | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC09 | unchanged | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC10 | unchanged | `plugin/cli/tests/test_docs_site_more.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC11 | unchanged | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_remove_unused.py` |
| DOCS-SITE-TIDY-AC12 | unchanged | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC13 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC14 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |

## Decisions made during the work

- Approvals: akmamun approved AC07 on 2026-12-29 (12:15Z) and AC05 and AC06 on the same day (12:40Z).
- The two task tables were on the pages before the spec named them (review F6). The owner chose to amend the spec. For the red run the tables were taken out, then put back.
- All 14 findings are fixed, also F3 of the first round. Waivers: none. Forced moves: none.
- Three moves back to review were marked no behavior change: they fixed review findings in the text.
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: the published site in a browser or on a phone after this change. The tests read `mkdocs.yml` and the pages.
