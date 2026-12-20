feat(SMOKE-DOCS): smoke job checks its output, repo link check and two docs sections

## What changed

- The review Action's CI smoke job fails unless the Action set real outputs: whole-number finding and blocker counts, an empty `sarif-file` (`mode: analyze` writes no SARIF) and the analyze artifact as a JSON object. The outputs reach the check through `env:`; no new action or package.
- A test checks every relative link in the repo's tracked Markdown (inline links, images and reference definitions; the eval fixtures are skipped) and names each broken one. One broken link in `docs/research/review-product-research.md` was fixed.
- `docs/guide.md` explains `.specone/state/`: local working files, listed in `.specone/.gitignore`, safe to delete because the proof lives in each spec's `state.json`.
- The README has a `## Why spec-driven` section, based on the standard spec-driven development points, linked from the **Why:** line.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SMOKE-DOCS-AC01 | The smoke job checks the Action's outputs | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC02 | Broken relative links in the repo's Markdown fail a test | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC03 | The guide explains `.specone/state/` | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC04 | The README says why spec-driven | `plugin/cli/tests/test_smoke_docs.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T12:13:57Z |
| green | `make -C ../.. test` | 0 | 2026-12-20T12:24:04Z |

## Review

3 findings (major 1, minor 2; spec-compliance 3): 3 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-smoke-docs.md](changes/2026-12-20-smoke-docs.md)
