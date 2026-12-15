# Design: validate warns about requirements not in the standard form (REQ-WORDING)

## Host plan

None.

## Approach

Started in the quick lane; moved to the full lane when the three doc files
took the branch to 5 files (`quick.max_files` 3). The red and green runs
of the quick-lane round still count (LANE-KEEPS-PROOF-AC01).

A new per-spec check in `validate.py`: `_requirements` splits
`## Requirements` into top-level list items with the existing
`_LIST_MARKER_RE`, joining indented continuation and nested lines with one
space. `_form_checked` skips specs with no valid `id`, `status: deprecated`,
`generated: specone adopt` (`adopt.generated_tool`), no `state.json` (the
`state_path(...).exists()` test of the status `legacy` label), a `done` or
`cancelled` state, or a state that cannot be read. `_check_requirement_form`
gives one `requirement_form` warning per item that does not match the
case-insensitive form (When/While/If/Where as a whole word, one leading
bold marker stripped, "the system shall" after it), at the item's first
line. `CheckContext` is built before the per-spec loop so the check can
read state.

Rejected:
- Reading the front matter `status` for done/cancelled: it has no such
  values (docs/spec-format.md).
- Reading `load_state` alone: it returns the draft default for a missing
  file, so legacy specs would warn.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/validate.py | `requirement_form` check and helpers; `CheckContext` built before the spec loop | REQ-WORDING-AC01, REQ-WORDING-AC02 |
| docs/cli-json.md | `requirement_form` (warning) in the validate codes | REQ-WORDING-AC01 |
| docs/spec-format.md | names the four openers and the warning | REQ-WORDING-AC01 |
| plugin/cli/ARCHITECTURE.md | `requirement_form` under Warnings | REQ-WORDING-AC01 |
| plugin/cli/tests/test_req_wording.py | New: tests for both ACs | REQ-WORDING-AC01, REQ-WORDING-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (`re`, `pathlib`, `unittest`) | python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for REQ-WORDING-AC01 and REQ-WORDING-AC02 (covers: REQ-WORDING-AC01, REQ-WORDING-AC02)
- [x] 1.2 Add the `requirement_form` check to validate.py (covers: REQ-WORDING-AC01, REQ-WORDING-AC02; reuse: `_LIST_MARKER_RE` (plugin/cli/src/specone/validate.py:65), `generated_tool` (plugin/cli/src/specone/validate.py:18))
- [x] 1.3 Document `requirement_form` and the four openers (covers: REQ-WORDING-AC01; new pattern: docs only)
