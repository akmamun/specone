feat(DOCS-SITE): Docs site on GitHub Pages

## What changed

DOCS-SITE-MORE (owner-approved, v0.33) amended DOCS-SITE-AC02. DOCS-SITE-AC02 amended: DOCS-SITE-AC02 menu list gains Quick start, Concepts, Commands, FAQ and Comparison (DOCS-SITE-MORE-AC01).

End review fixes are spec text only: the Constraints say the Pages concurrency group is on the deploy job only, and that the README wording (DOCS-PLAIN) and the mkdocs.yml markdown extensions and mermaid script (ARCH-DOCS-AC06) belong to other specs. No AC text changed.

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
| red | `make -C ../.. test-spec SPEC=DOCS-SITE` | 2 | 2026-12-25T11:22:58Z |
| green | `make -C ../.. test` | 0 | 2026-12-26T09:46:57Z |
| verify | `make -C ../.. check` | 0 | 2026-12-26T11:55:44Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: security 1, spec-compliance 3; open 0, fixed 3, waived 1. Waived: false-positive 1, accepted-risk 0, wont-fix 0.

## Waivers

| ID | Slug | Type | Reason | By |
|---|---|---|---|---|
| F4 | readme-wording-out-of-scope | false-positive | README wording edits belong to DOCS-PLAIN; recorded in DOCS-SITE Constraints and History | akmamun |

## Change note

[changes/2026-12-26-docs-site.md](changes/2026-12-26-docs-site.md)
