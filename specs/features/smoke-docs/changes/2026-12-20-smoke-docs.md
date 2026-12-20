# Change note: Smoke job checks its output, repo link check and two docs sections (SMOKE-DOCS)

- Type: feature
- Date: 2026-12-20
- Spec: `specs/features/smoke-docs/spec.md`
- Commit range: 065c31b..HEAD

## What changed

- The review Action's CI smoke job fails unless the Action set real outputs: whole-number finding and blocker counts, an empty `sarif-file` (`mode: analyze` writes no SARIF) and the analyze artifact as a JSON object. The outputs reach the check through `env:`; no new action or package.
- A test checks every relative link in the repo's tracked Markdown (inline links, images and reference definitions; the eval fixtures are skipped) and names each broken one. One broken link in `docs/research/review-product-research.md` was fixed.
- `docs/guide.md` explains `.specone/state/`: local working files, listed in `.specone/.gitignore`, safe to delete because the proof lives in each spec's `state.json`.
- The README has a `## Why spec-driven` section, based on the standard spec-driven development points, linked from the **Why:** line.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SMOKE-DOCS-AC01 | new | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC02 | new | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC03 | new | `plugin/cli/tests/test_smoke_docs.py` |
| SMOKE-DOCS-AC04 | new | `plugin/cli/tests/test_smoke_docs.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-20: build the three small items from the proposals audit and the README section as one spec; ship with the next release.
- The README section keeps the approved heading `## Why spec-driven` and follows the core points of spec-driven development (the "what" before the "how", work in steps instead of one prompt).
- `plugin/cli/tests/test_ci_tool_check.py` gained a `raw` option on `steps` (review F1); it is not in the approved `tests:` list, which only a new approval can change.
- The first real CI run of PR #143 showed that `mode: analyze` never writes SARIF; the owner chose to check the analyze artifact instead, and re-approved AC01.
- Review: 4 findings (1 major, 3 minor), all fixed; no waivers and no forced moves.
