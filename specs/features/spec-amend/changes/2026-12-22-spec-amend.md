# Change note: Change an approved AC with one command (SPEC-AMEND)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/spec-amend/spec.md`
- Commit range: ed168da3c32ddb10376c7846316854f0225dcba8..367d2145

## What changed

Changing an approved AC is now one internal step. After the agent edits an
approved AC (or adds one), the spec and fix skills run
`specone amend <ID> --note -` with the reason on stdin. It finds the changed
and added ACs from the approved hashes, adds one History line
(`- <today>: <AC IDs> amended: <reason>`, secrets masked), moves the spec
back to `spec_review` (through `draft` from `done`) and prints the approve
command. It checks every move and the spec's validation before writing
anything; with no AC changed it exits 1 and writes nothing, and an empty
reason exits 2. It never approves. After the owner approves again,
`specone next` says `/specone:spec <ID>` and the build needs a new red run,
then green. The user sees only the changed ACs and the approve command,
never `specone amend`. JSON output: `specone.amend/1`
(`docs/schemas/amend-1.schema.json`).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SPEC-AMEND-AC01 | new | `plugin/cli/tests/test_spec_amend.py` |
| SPEC-AMEND-AC02 | new | `plugin/cli/tests/test_spec_amend.py`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_spec_review.py` |

## Decisions made during the work

- Owner (v0.31): SKILL-FIX-AC02 and SKILL-SPEC-REVIEW-AC03 were amended so
  both skills edit the AC first, then run `specone amend` (SPEC-AMEND-AC02).
- Spec-review fixes (2026-12-22): amend checks every move and the spec's
  validation before any write; the reason is masked in History; the
  Constraints line on the build after approval matches AC02.
- Review: 3 minor findings, all fixed; no waivers, no forced moves.

## Follow-ups

- None.
