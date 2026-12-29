# Design: A shorter README and an easier docs site (DOCS-SITE-TIDY)

## Host plan

None.

## Approach

Docs written by hand, plus stdlib text tests, as DOCS-SITE, DOCS-SITE-MORE and DOCS-PLAIN do. A new `test_docs_site_tidy.py` checks AC01-AC14 and reuses `read`/`nav`/`block`/`anchors`/`link_problems` (plugin/cli/tests/test_docs_site.py:55), `link_targets` (plugin/cli/tests/test_smoke_docs.py:158) and the section and code helpers of test_docs_site_more.py. The pinned tests the spec amends move with it, each with a comment naming the DOCS-SITE-TIDY AC: `NAV` and `nav()` read labels (test_docs_site.py:32), the index link test, the README-SECURITY tests read `docs/security.md` "Run the security check", `MOVES` maps (page, item) to (home page, phrase) (test_docs_plain.py:272), the Quick start source comes from an HTML comment (test_docs_site_more.py:321) and the OWNER-INPUT-AC07 test reads the per-tool list. The README starts from the drafter's trial (1,180 words) plus the APPROVE-BY-DEFAULT-AC01 command. mkdocs.yml adds only features, `edit_uri` and `admonition`, each checked against the Material docs (setup/setting-up-navigation, setting-up-the-footer, setting-up-site-search, adding-a-git-repository, reference/admonitions, reference/code-blocks; read 2026-12-27; all need 9.0.0 or older, 9.8.2 is pinned).
- Rejected: running `mkdocs` locally (a new install; CI's docs job builds strictly). A generator for the README (no AC needs one).
- Risks: a README link or anchor that the strict build or the smoke link test rejects; tests that read the old README layout. Check with the docs tests before green.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_docs_site_tidy.py | New: tests AC01-AC14 | DOCS-SITE-TIDY-AC01..AC14 |
| plugin/cli/tests/test_docs_site.py | NAV with labels; index link test (amended) | DOCS-SITE-TIDY-AC06, DOCS-SITE-TIDY-AC07 |
| plugin/cli/tests/test_docs_site_more.py | index and Quick start source tests (amended) | DOCS-SITE-TIDY-AC06, DOCS-SITE-TIDY-AC10 |
| plugin/cli/tests/test_docs_plain.py | MOVES as (page, item) -> (home page, phrase) | DOCS-SITE-TIDY-AC05 |
| plugin/cli/tests/test_readme_security.py | facts and example read from docs/security.md | DOCS-SITE-TIDY-AC03 |
| plugin/cli/tests/test_owner_input_skills.py | Owner steps list instead of a column | DOCS-SITE-TIDY-AC11 |
| README.md | trimmed to at most 1,200 words | DOCS-SITE-TIDY-AC01..AC05, AC13, AC14 |
| mkdocs.yml | nav labels, features, edit_uri, admonition | DOCS-SITE-TIDY-AC07, AC08, AC12 |
| docs/index.md | what, install, first command | DOCS-SITE-TIDY-AC06 |
| docs/quickstart.md | titled output blocks, moved quick start facts, done files | DOCS-SITE-TIDY-AC04, AC10, AC13 |
| docs/install.md | Quick install init steps, note admonition, 6-column table and owner list | DOCS-SITE-TIDY-AC04, AC09, AC11 |
| docs/security.md | Run the security check section, warning admonition | DOCS-SITE-TIDY-AC03, AC09 |
| docs/commands.md | launcher line, stopped-run line | DOCS-SITE-TIDY-AC02 |
| docs/guide.md | The idea sentence, fresh agent line | DOCS-SITE-TIDY-AC04, AC13 |
| docs/concepts.md | Approval link and frozen by hash, Red and green judge line | DOCS-SITE-TIDY-AC13, AC14 |
| docs/build-a-feature.md, docs/fix-a-bug.md, docs/existing-project.md, docs/review-pull-requests.md, docs/knowledge.md | new task pages in the Guide menu | DOCS-SITE-TIDY-AC07 |
| docs/README.md | page names as in the menu | DOCS-SITE-TIDY-AC07 |
| specs/features/docs-site/spec.md | History: Amended by DOCS-SITE-TIDY | DOCS-SITE-TIDY-AC07 |
| specs/features/docs-site-more/spec.md | History: Amended by DOCS-SITE-TIDY | DOCS-SITE-TIDY-AC06, AC10 |
| specs/features/docs-plain/spec.md | History: Amended by DOCS-SITE-TIDY | DOCS-SITE-TIDY-AC05, AC06 |
| specs/features/readme-security/spec.md | History: Amended by DOCS-SITE-TIDY | DOCS-SITE-TIDY-AC03 |
| specs/features/owner-input/spec.md | History: Amended by DOCS-SITE-TIDY | DOCS-SITE-TIDY-AC11 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib unittest, re, pathlib | >=3.11 | stack.md |
| mkdocs-material features, edit_uri, admonition, code block title | 9.8.2 (pymdown-extensions 13.1.2) | docs/requirements.txt; Material docs pages named in Approach |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in test_docs_site_tidy.py for AC01-AC14 and move the amended pinned tests (covers: DOCS-SITE-TIDY-AC01, DOCS-SITE-TIDY-AC02, DOCS-SITE-TIDY-AC03, DOCS-SITE-TIDY-AC04, DOCS-SITE-TIDY-AC05, DOCS-SITE-TIDY-AC06, DOCS-SITE-TIDY-AC07, DOCS-SITE-TIDY-AC08, DOCS-SITE-TIDY-AC09, DOCS-SITE-TIDY-AC10, DOCS-SITE-TIDY-AC11, DOCS-SITE-TIDY-AC12, DOCS-SITE-TIDY-AC13, DOCS-SITE-TIDY-AC14; reuse: read/nav/anchors/link_problems (plugin/cli/tests/test_docs_site.py:55), link_targets (plugin/cli/tests/test_smoke_docs.py:158))
- [x] 2.1 Change mkdocs.yml, docs/index.md and the admonitions (covers: DOCS-SITE-TIDY-AC06, DOCS-SITE-TIDY-AC07, DOCS-SITE-TIDY-AC08, DOCS-SITE-TIDY-AC09, DOCS-SITE-TIDY-AC12; reuse: nav layout (mkdocs.yml:62))
- [x] 2.2 Trim README.md and move each cut fact to its docs home (quickstart, install, security, commands, guide, concepts), title the Quick start blocks, split the tools table, write the History lines (covers: DOCS-SITE-TIDY-AC01, DOCS-SITE-TIDY-AC02, DOCS-SITE-TIDY-AC03, DOCS-SITE-TIDY-AC04, DOCS-SITE-TIDY-AC05, DOCS-SITE-TIDY-AC10, DOCS-SITE-TIDY-AC11, DOCS-SITE-TIDY-AC13, DOCS-SITE-TIDY-AC14; new pattern: a README trim, no helper)
- [x] 3.1 Final docs review of README.md and the changed pages for plain US English and every moved fact (covers: DOCS-SITE-TIDY-AC05, DOCS-SITE-TIDY-AC12; new pattern: a review pass, no code)
- [x] 4.1 Write the failing menu test: `NAV` lists the five task pages and "How it works" (covers: DOCS-SITE-TIDY-AC07; reuse: `NAV` (plugin/cli/tests/test_docs_site.py:33))
- [x] 4.2 Change the menu in mkdocs.yml; the home page table and docs/README.md use the menu names (covers: DOCS-SITE-TIDY-AC07, DOCS-SITE-TIDY-AC06, DOCS-SITE-TIDY-AC12; reuse: nav layout (mkdocs.yml:78))
- [x] 5.1 Write the failing tests for the two task tables, "What you can do" and "Choose a task" (covers: DOCS-SITE-TIDY-AC05, DOCS-SITE-TIDY-AC06; reuse: `table_rows` (plugin/cli/tests/test_docs_site_tidy.py:93))
- [ ] 5.2 Keep the README table with a docs link and a command per task, and the home page table with a page link per task (covers: DOCS-SITE-TIDY-AC05, DOCS-SITE-TIDY-AC06; reuse: both tables as built in task 4.2 (docs/index.md:33))
