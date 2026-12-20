# Design: Smoke job checks its output, repo link check and two docs sections (SMOKE-DOCS)

## Host plan

None.

## Approach

All tests go in plugin/cli/tests/test_smoke_docs.py. They read files as plain text, with no YAML library. AC01: give the `./review` step `id: review` and add one step after it. That step passes `steps.review.outputs.*` through `env:` and runs a `python3 -c` check: the two counts are whole numbers, and `sarif-file` (joined to `GITHUB_WORKSPACE` when relative) is a file that parses as JSON with a non-empty `runs` list. AC02: a stdlib regex scanner over `git ls-files '*.md'`, skipping `evals/seeds/`, fenced blocks and inline code. AC03 and AC04: text edits.
- Rejected: a link-check action or package (adds a dependency, against the spec). A separate checker script under scripts/ (no AC needs it). Shell-only JSON checks (no JSON parser in the shell).
- Risk: `python3` must be on PATH on the ubuntu and macos runners.

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | `id: review` on the `./review` step; new check step after it | SMOKE-DOCS-AC01 |
| docs/research/review-product-research.md | `[local:cli-json]: docs/cli-json.md` becomes `../cli-json.md` | SMOKE-DOCS-AC02 |
| docs/guide.md | `.specone/state/` entry in "The files" | SMOKE-DOCS-AC03 |
| README.md | `## Why spec-driven` before "How specone fits with other spec tools"; `**Why:**` line links `#why-spec-driven` | SMOKE-DOCS-AC04 |
| plugin/cli/tests/test_smoke_docs.py | New: tests for all ACs | SMOKE-DOCS-AC01, SMOKE-DOCS-AC02, SMOKE-DOCS-AC03, SMOKE-DOCS-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (re, json, subprocess, pathlib, unittest) | >=3.11 | stack.md |
| GitHub Actions step outputs `steps.<id>.outputs.<name>` | as used in repo | code in review/action.yml:81 |
| Action outputs findings-count, blockers-count, sarif-file; input sarif | as defined in repo | code in review/action.yml:50, review/action.yml:79-99 |
| git ls-files | as used in tests | code in plugin/cli/tests/git_support.py:131 |

## New dependencies

None.

## Tasks

### Phase 1: failing tests

- [x] 1.1 Write failing tests in test_smoke_docs.py: the smoke job has a step `id`; a later step reads the three outputs through `env:` only, checks whole numbers, the SARIF file and `runs`, and exits non-zero (covers: SMOKE-DOCS-AC01; reuse: job_block, steps (plugin/cli/tests/test_ci_tool_check.py:17, :37))
- [x] 1.2 Write failing tests for the link scanner: inline links and images, reference definitions, fences, inline code, titles, skipped targets, `#`/`?` stripping, failure when git fails or lists nothing, and the repo passes (covers: SMOKE-DOCS-AC02; reuse: git_env (plugin/cli/tests/git_support.py:23); new pattern: no Markdown link parser exists)
- [x] 1.3 Write failing tests for the guide's `.specone/state/` text and the README heading order, the at-most-8-bullet count and the `#why-spec-driven` link (covers: SMOKE-DOCS-AC03, SMOKE-DOCS-AC04; reuse: REPO-relative read as in plugin/cli/tests/test_dist.py:659)
- [x] 1.4 Fix: change the AC01 tests so the check passes with an empty `sarif-file` and a JSON-object analyze artifact under `RUNNER_TEMP`, and fails on a non-empty `sarif-file` or a missing, invalid or non-object artifact (covers: SMOKE-DOCS-AC01; reuse: the step runner in plugin/cli/tests/test_smoke_docs.py)

### Phase 2: changes

- [x] 2.1 Add `id: review` and the output-check step to review-smoke in ci.yml; keep its trigger and `fail-on: never` (covers: SMOKE-DOCS-AC01; new pattern: first step-output check in CI)
- [x] 2.2 Fix the broken reference link in docs/research/review-product-research.md (covers: SMOKE-DOCS-AC02; new pattern: a one-path text fix)
- [x] 2.3 Add the `.specone/state/` entry to docs/guide.md, and the Why spec-driven section and anchor link to README.md (covers: SMOKE-DOCS-AC03, SMOKE-DOCS-AC04; new pattern: docs text only)
- [x] 2.4 Fix: the check step requires an empty `sarif-file` and the analyze artifact `$RUNNER_TEMP/specone-review-artifact/artifact.json` as a JSON object, in place of the SARIF file (covers: SMOKE-DOCS-AC01; reuse: the check step in .github/workflows/ci.yml)
