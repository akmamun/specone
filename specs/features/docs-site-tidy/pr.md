feat(DOCS-SITE-TIDY): A shorter README and an easier docs site

## What changed

- The README is about half as long: 1,195 words, down from 2,480 (cap
  1,200). The stale "What's new in v0.32" section is gone, and the small
  settings, security and privacy sections are merged into one "Security
  and privacy" section. The Commands section keeps only the table and the
  pinned lines, the security check is a few lines with a link, and the
  quick start, example, "How it works" and "Why spec-driven" are shorter.
  The README ends in one "Learn more" link list.
- Each fact cut from the README now lives on the docs page that owns it
  (`docs/security.md`, `docs/install.md`, `docs/guide.md`,
  `docs/concepts.md`, `docs/commands.md`, `docs/quickstart.md`).
- The docs site home page shows what specone is, how to install it and the
  first command, instead of a list of links that repeats the menu.
- The menu has 5 top-level items, starts with "Get started", and uses
  short labels (Home, Get started, Guide, Reference, More).
- Built-in MkDocs Material features are on: edit link, footer navigation,
  back to top, search suggestions and highlighting, and a table of
  contents that follows the page. No plugin or package was added.
- Existing callouts are admonitions; Quick start output blocks are titled
  "CLI output" instead of showing an internal file path; the Install tools
  table fits a phone. The site still builds with `mkdocs build --strict`.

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

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DOCS-SITE-TIDY` | 2 | 1.7 s (2026-12-27T17:12:17Z, 04ad4d1a) |
| green | `make -C ../.. test-spec SPEC=DOCS-SITE-TIDY` | 0 | 1.1 s (2026-12-27T17:21:01Z, 4c0c837b) |
| green (full suite, last) | `make -C ../.. test` | 0 | 393 s (2026-12-28T00:51:28Z, e83e8519) |
| verify | `make -C ../.. check` | 0 | 664 s (2026-12-28T01:01:05Z, a9cb7393) |

## Review

Review: 3 findings; by severity: blocker 0, major 1, minor 1, nit 1; by lens: security 1, spec-compliance 2; open 1, fixed 2, waived 0.

- F3 nit `README.md:156` readme-proof-claim-caveat-moved: open.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-docs-site-tidy.md](changes/2026-12-28-docs-site-tidy.md)
