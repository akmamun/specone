---
id: REQ-WORDING
title: validate warns about requirements not in the standard form
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/validate.py, docs/cli-json.md, docs/spec-format.md, plugin/cli/ARCHITECTURE.md]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [CLI-VALIDATE, LEGACY-SPECS]
last_reviewed: 2026-12-15
---

# validate warns about requirements not in the standard form

## Purpose

docs/spec-format.md asks each requirement to read "When <trigger>, the system
shall <response>." Nothing checks it, so drafts drift from the form; on
2026-12-12 one new spec had a vague "should". This change makes
`specone validate` warn about a requirement that is not in the form.

## Glossary

- Standard form: "When/While/If/Where <trigger>, the system shall
  <response>".
- Legacy spec: a spec with no `state.json` (LEGACY-SPECS).
- Generated spec: front matter `generated: specone adopt`.
- Pipeline state: the `state` in `state.json` (CLI-STATE).

## Requirements

- When a spec that has a `state.json` and is not done or cancelled has a
  requirement not in the form "When/While/If/Where <trigger>, the system shall
  <response>", the system shall warn `requirement_form`.

## Acceptance criteria

### REQ-WORDING-AC01: A requirement in another form is warned about

- **Given** a spec with a `state.json` whose state is not `done` or
  `cancelled`, and whose Requirements section has a requirement that does not
  start with When, While, If or Where, or does not contain "the system shall"
- **When** `specone validate` runs
- **Then** it reports one `requirement_form` issue per such requirement, with
  severity `warning`, the spec ID, the file, `line` set to the 1-based line
  number of the requirement's first line, and a message that quotes that
  line; a requirement in the form gives no warning, and the exit code is the
  same as without the warning

### REQ-WORDING-AC02: Old and generated specs are left alone

- **Given** a spec with requirements in another form that is `done` or
  `cancelled` in its `state.json`, has no `state.json` (a legacy spec,
  LEGACY-SPECS), has no valid `id`, is `generated: specone adopt`, or has
  front matter `status: deprecated`
- **When** `specone validate` runs
- **Then** it gives no `requirement_form` warning for that spec

## Constraints and non-goals

- A requirement is one top-level list item in `## Requirements` (its list
  marker starts at column 0), with any
  list marker validate already accepts (`-`, `*`, `+`, `1.`, `1)`). Its
  following indented lines, nested list items included, are joined to it
  with one space before the check. Other lines are ignored.
- The check reads the section as the spec parser gives it to every
  validate check: fenced code blocks are left out, only the first
  `## Requirements` section counts, a blank line does not end a requirement,
  and lines are split as `str.splitlines()` splits them.
- The opener is a whole word ("Whenever" is not "When"); leading bold
  markers are ignored and matching ignores letter case, as for
  Given/When/Then (CLI-VALIDATE-AC03). "the system shall" must come after
  the opener. Warns: "The app should log in fast." Passes: "While offline,
  the system shall queue edits."
- A spec has a `state.json` when the file exists at its state path, the same
  test as the `legacy` label of `specone status`; the default draft state of
  a missing file does not count. `done` and `cancelled` are the pipeline
  state in that file (CLI-STATE), not the front matter `status`. When the
  state cannot be determined (no valid `id`; `state.json` a symlink,
  unreadable or invalid) there is no `requirement_form` warning.
- LEGACY-SPECS left validate unchanged; this spec is the first validate
  check to read whether a `state.json` exists. No other validate check
  changes.
- The message quotes the requirement's first line cut to 200 characters
  followed by `...`, with each control character (0x00-0x1f, 0x7f-0x9f)
  written as `\xNN`, so a spec cannot send terminal control sequences
  (security review, 2026-12-15).
- The template line `When ..., the system shall ...` stays the error
  `placeholder_text` only.
- A warning, never an error. `requirement_form` is added to the validate
  codes in docs/cli-json.md and the Warnings list in
  plugin/cli/ARCHITECTURE.md; docs/spec-format.md names the four openers.
- Non-goal: a missing or empty Requirements section is not reported; the
  section stays optional (docs/spec-format.md).
- No new dependency.

## History

- 2026-12-12: Created (owner: "add all 4").
- 2026-12-14: Amended after the consistency review against v0.24.0 (owner:
  "amend, re-approve, build"): legacy, generated and deprecated specs are
  exempt; state means `state.json`; a requirement is defined; a missing
  section is a non-goal. Needs re-approval.
- 2026-12-15: Spec sync: added the Constraint on how the quoted line is
  cut and escaped (owner: "change the spec"). Needs re-approval.
- 2026-12-15: Spec sync: top-level means the list marker starts at column 0
  (owner: "change the spec"). Needs re-approval.
- 2026-12-15: Spec sync: the check reads the section as the shared spec
  parser gives it (owner: "change the spec"). Needs re-approval.
- 2026-12-15: Done (full lane); change note changes/2026-12-15-req-wording.md.
