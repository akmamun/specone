# Design: More docs site pages for new users (DOCS-SITE-MORE)

## Host plan

None.

## Approach

Pages written by hand, plus stdlib text tests, as DOCS-SITE does. The tests reuse `read`/`nav`/`anchors` (plugin/cli/tests/test_docs_site.py:51,80,116) and `link_targets` (plugin/cli/tests/test_smoke_docs.py:158). Each list a test checks is read from the source: `command_names`/`help_groups` (plugin/cli/src/specone/cli.py:232,142), `STATES`/`LANES` (state.py:54,69), `SEVERITIES` (findings.py:69), and the skill folders and their `user-invocable: false` front matter. The Quick start output blocks quote `docs/examples/quickstart-run.txt`, a recorded free CLI run.
- Rejected: a generator script or MkDocs plugin (the spec forbids both). A `.md` run file (it would become a page outside the menu). A Workflows page (non-goal).
- Risks: the recorded output may hold install hints or unregistered words, so quote only clean lines (AC07). The install.md#upgrade and #remove anchors need INSTALL-DIST merged first.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_docs_site_more.py | New: tests AC01-AC07 | DOCS-SITE-MORE-AC01..AC07 |
| plugin/cli/tests/test_docs_site.py | NAV list moved to the new menu | DOCS-SITE-MORE-AC01 |
| mkdocs.yml | nav: new menu | DOCS-SITE-MORE-AC01 |
| docs/index.md | Quick start link first, links every menu page | DOCS-SITE-MORE-AC01 |
| docs/README.md | links the 5 new pages | DOCS-SITE-MORE-AC01 |
| docs/quickstart.md | New | DOCS-SITE-MORE-AC02, DOCS-SITE-MORE-AC07 |
| docs/examples/quickstart-run.txt | New: recorded CLI run | DOCS-SITE-MORE-AC02 |
| docs/concepts.md | New | DOCS-SITE-MORE-AC03, DOCS-SITE-MORE-AC07 |
| docs/USE_CASES.md | 9 jobs, each with When/Steps/Command/More | DOCS-SITE-MORE-AC04, DOCS-SITE-MORE-AC07 |
| docs/commands.md | New | DOCS-SITE-MORE-AC05, DOCS-SITE-MORE-AC07 |
| docs/faq.md | New | DOCS-SITE-MORE-AC06, DOCS-SITE-MORE-AC07 |
| docs/comparison.md | New | DOCS-SITE-MORE-AC06, DOCS-SITE-MORE-AC07 |
| README.md | one relative link to docs/comparison.md ("How specone fits with other spec tools") | DOCS-SITE-MORE-AC06 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib unittest, re, pathlib | >=3.11 | stack.md |
| mkdocs-material (nav, toc anchors) | 9.8.2 | code in plugin/cli/tests/test_docs_site.py:329 |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in test_docs_site_more.py for AC01-AC07, and move NAV in test_docs_site.py (covers: DOCS-SITE-MORE-AC01, DOCS-SITE-MORE-AC02, DOCS-SITE-MORE-AC03, DOCS-SITE-MORE-AC04, DOCS-SITE-MORE-AC05, DOCS-SITE-MORE-AC06, DOCS-SITE-MORE-AC07; reuse: read/nav/anchors (plugin/cli/tests/test_docs_site.py:51), link_targets (plugin/cli/tests/test_smoke_docs.py:158), help_groups (plugin/cli/src/specone/cli.py:142))
- [x] 2.1 Change the mkdocs.yml nav, index.md and docs/README.md (covers: DOCS-SITE-MORE-AC01; reuse: nav layout (mkdocs.yml:57))
- [ ] 2.2 Record a free CLI run in a temp git repo into docs/examples/quickstart-run.txt, then write quickstart.md and concepts.md (covers: DOCS-SITE-MORE-AC02, DOCS-SITE-MORE-AC03, DOCS-SITE-MORE-AC07; new pattern: no recorded-output file exists yet)
- [ ] 2.3 Write commands.md, faq.md and comparison.md (read each tool's docs, give the date), change USE_CASES.md, add the README link (covers: DOCS-SITE-MORE-AC04, DOCS-SITE-MORE-AC05, DOCS-SITE-MORE-AC06, DOCS-SITE-MORE-AC07; reuse: help_groups (plugin/cli/src/specone/cli.py:142))
