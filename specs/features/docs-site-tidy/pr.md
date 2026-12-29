feat(DOCS-SITE-TIDY): A shorter README and an easier docs site

## What changed

- DOCS-SITE-TIDY-AC07: the Guide menu lists one page per task: Build a feature, Fix a bug, Existing projects, Review pull requests and Project knowledge, then How it works and Spec format.
- DOCS-SITE-TIDY-AC05: the README keeps a "What you can do" table with one row per task, a link and a command.
- DOCS-SITE-TIDY-AC06: the home page has a "Choose a task" table that links the same pages.
- "Review pull requests" now says what the review Action sends to the LLM provider (the spec, its changed code, the linked tests and a stack summary) and when a run can pass `budget-usd` by one call.

Known limits:

- Not tested: the published site in a browser or on a phone after this change. The tests read `mkdocs.yml` and the pages.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-SITE-TIDY-AC01 | The README drops "What's new" and merges three small sections | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC02 | The README Commands section keeps only the table and pinned lines | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC03 | The README security check is short; its details move to docs/security.md | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_readme_security.py` |
| DOCS-SITE-TIDY-AC04 | The README quick start and "Why spec-driven" are shorter | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC05 | The README is at most 1,200 words and keeps every pinned line | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC06 | The site home page shows what, install and first command | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC07 | The menu starts with "Get started", with short labels and 5 top-level items | `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC08 | Built-in Material features, callouts and an edit link are on | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC09 | Existing callouts become admonitions | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC10 | Quick start output blocks are titled "CLI output" | `plugin/cli/tests/test_docs_site_more.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC11 | The Install tools table fits a phone | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_remove_unused.py` |
| DOCS-SITE-TIDY-AC12 | The docs site still builds strictly | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC13 | The README example and "How it works" are short | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC14 | The other README sections are short and end in one link list | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DOCS-SITE-TIDY` | 2 | 2026-12-29T12:41:31Z (9.0 s) |
| green | `make -C ../.. test-spec SPEC=DOCS-SITE-TIDY` | 0 | 2026-12-29T12:44:08Z (2.4 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 14 findings; by severity: blocker 0, major 1, minor 6, nit 7; by lens: security 5, spec-compliance 9; open 0, fixed 14, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-docs-site-tidy.md](changes/2026-12-29-docs-site-tidy.md)
