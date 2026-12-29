# Change note: A shorter README and an easier docs site (DOCS-SITE-TIDY)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/docs-site-tidy/spec.md`
- Commit range: a156a05a..HEAD
- Review: 3 findings; by severity: blocker 0, major 1, minor 1, nit 1; by lens: security 1, spec-compliance 2; open 1, fixed 2, waived 0.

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

| AC | Status | Tests |
|---|---|---|
| DOCS-SITE-TIDY-AC01: The README drops "What's new" and merges three small sections | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC02: The README Commands section keeps only the table and pinned lines | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC03: The README security check is short; its details move to docs/security.md | new | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_readme_security.py` |
| DOCS-SITE-TIDY-AC04: The README quick start and "Why spec-driven" are shorter | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC05: The README is at most 1,200 words and keeps every pinned line | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC06: The site home page shows what, install and first command | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC07: The menu starts with "Get started", with short labels and 5 top-level items | new | `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC08: Built-in Material features, callouts and an edit link are on | new | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC09: Existing callouts become admonitions | new | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC10: Quick start output blocks are titled "CLI output" | new | `plugin/cli/tests/test_docs_site_more.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC11: The Install tools table fits a phone | new | `plugin/cli/tests/test_docs_site_tidy.py`, `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_remove_unused.py` |
| DOCS-SITE-TIDY-AC12: The docs site still builds strictly | new | `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC13: The README example and "How it works" are short | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |
| DOCS-SITE-TIDY-AC14: The other README sections are short and end in one link list | new | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_docs_site_tidy.py` |

## Decisions made during the work

- No waivers and no forced moves.
- Review F1 (major, a duplicate `non_empty` helper in the tests) and F2
  (minor, an install fact repeated) were fixed. F3 (nit, the README's
  "Why spec-driven" proof claim has its caveat on `docs/concepts.md` per
  AC13) stays open for the owner.
- Spec sync fixes, each with no behavior change: the "Node covers
  JavaScript and TypeScript" fact got its `docs/install.md` home, and
  "Learn more" keeps the issue forms note from the old Support section.
- One verify run timed out and one failed `make check`; the fix made
  the recorded-run pattern in the CLI's `patterns.md` cite only real
  paths. The next verify passed.

## Follow-ups

- F3 (nit) is open: the owner decides to keep it, change it or waive it.
