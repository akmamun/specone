# Design: Docs agree with the CLI and cover everyday situations (DOCS-GAPS)

## Host plan

None.

## Approach

Plain-text doc tests in one new file, written the way test_smoke_docs.py does it (`section`, `squash`: tests check meaning, not layout). Then the doc edits, with no CLI change. AC02's second part runs `init --dry-run --json --tools claude` in-process on the one-app `python-stdlib` fixture after `git init`, and checks `created`+`updated` against the removal paths. AC04 compares `plugin/cli/src/specone/*.py` and the subpackage folders with the backticked names in ARCHITECTURE.md.
Rejected: a Markdown parser (new dep, no AC needs it); extending test_smoke_docs.py (another spec's file); a subprocess `specone` call (run_cli is the pattern).
Risk: AC01 item 7 needs the FIX-DEPS-INIT ignore line to be true; build after it.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_docs_gaps.py | New: tests for AC01-AC04 | AC01, AC02, AC03, AC04 |
| README.md | No AI tool tip: `specone init` first (:116) | AC01 |
| SECURITY.md | Network-use text only | AC01 |
| docs/security.md | Network-use text only | AC01 |
| docs/install.md | Network-use text only | AC01 |
| docs/cli-json.md | audit row (:65) network text; handoff row (:62) adds `--takeover`, `--by` | AC01 |
| plugin/cli/ARCHITECTURE.md | audit.py row (:49) network text; add `claims.py` | AC01, AC04 |
| review/README.md | sarif-file empty in `mode: analyze`; opt-in smoke job sentence | AC01 |
| review/action.yml | sarif-file description | AC01 |
| docs/guide.md | state list with `reviewing` (fix :38); `.specone/reports/` in The files; stall_hours `6 (not written)` + named at :221 | AC01 |
| docs/troubleshooting.md | New section "Everyday situations" (6 entries) | AC02 |
| docs/spec-format.md | `app` row (:30): first app's commands for red/green/verify | AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| python stdlib (unittest, re, pathlib, json) | >=3.11 | stack.md |
| init JSON `created`/`updated` | specone.init/1 | code in docs/schemas/init-1.schema.json:122 |

## New dependencies

None.

## Tasks

### 1. Failing tests

- [ ] 1.1 Write failing tests for the 8 AC01 items, one subTest each, naming every unmet item (covers: DOCS-GAPS-AC01; reuse: section (plugin/cli/tests/test_smoke_docs.py:243), squash (plugin/cli/tests/test_smoke_docs.py:257))
- [ ] 1.2 Write failing tests for the 6 entries under "Everyday situations" (covers: DOCS-GAPS-AC02; reuse: section (plugin/cli/tests/test_smoke_docs.py:243))
- [ ] 1.3 Write failing test that every init dry-run path is covered by entry 1 (`specone-*` for skills) (covers: DOCS-GAPS-AC02; reuse: run_cli (plugin/cli/tests/support.py:128), copy_fixture (plugin/cli/tests/support.py:172))
- [ ] 1.4 Write failing test for the `app` row or the paragraph under it (covers: DOCS-GAPS-AC03; reuse: squash (plugin/cli/tests/test_smoke_docs.py:257))
- [ ] 1.5 Write failing test that every module/subpackage is named in ARCHITECTURE.md, and that it fails when no module is found (covers: DOCS-GAPS-AC04; new pattern: no module-listing helper exists; pathlib glob only)

### 2. Docs

- [ ] 2.1 Edit README, SECURITY.md, docs/security.md, docs/install.md (Network use), docs/cli-json.md, the ARCHITECTURE.md audit row, review/README.md, review/action.yml and docs/guide.md for items 1-8 (covers: DOCS-GAPS-AC01; reuse: existing table rows in place (docs/cli-json.md:62))
- [ ] 2.2 Add "Everyday situations" to docs/troubleshooting.md before "Something else", linking install.md uninstall lines (covers: DOCS-GAPS-AC02; reuse: `## ` section layout (docs/troubleshooting.md:117))
- [ ] 2.3 Extend the `app` row in docs/spec-format.md (covers: DOCS-GAPS-AC03; reuse: front matter table (docs/spec-format.md:30))
- [ ] 2.4 Add the `claims.py` row to plugin/cli/ARCHITECTURE.md (covers: DOCS-GAPS-AC04; reuse: module table rows (plugin/cli/ARCHITECTURE.md:49))
