feat(DOCS-SITE): Docs site on GitHub Pages

## What changed

DOCS-SITE-MORE (owner-approved, v0.33) amended DOCS-SITE-AC02. DOCS-SITE-AC02 amended: DOCS-SITE-AC02 menu list gains Quick start, Concepts, Commands, FAQ and Comparison (DOCS-SITE-MORE-AC01).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-SITE-AC01 | mkdocs.yml builds docs/ with the Material theme | `plugin/cli/tests/test_docs_site.py` |
| DOCS-SITE-AC02 | The menu shows the user pages; internal docs are left out | `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_more.py` |
| DOCS-SITE-AC03 | Site pages have no link the strict build rejects | `plugin/cli/tests/test_docs_site.py`, `plugin/cli/tests/test_docs_site_more.py` |
| DOCS-SITE-AC04 | The docs workflow builds on pull requests and deploys from main | `plugin/cli/tests/test_docs_site.py` |
| DOCS-SITE-AC05 | One pinned, hashed requirements file, watched by Dependabot | `plugin/cli/tests/test_dist.py`, `plugin/cli/tests/test_docs_site.py` |
| DOCS-SITE-AC06 | README and docs link to the site; CONTRIBUTING says how to turn Pages on | `plugin/cli/tests/test_docs_site.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DOCS-SITE` | 2 | 2026-12-24T12:10:23Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:51:24Z |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 1, nit 1; by lens: security 1, spec-compliance 1; open 1, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-docs-site.md](changes/2026-12-25-docs-site.md)
