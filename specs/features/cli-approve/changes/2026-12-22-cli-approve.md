# Change note: Approval and state-aware guards (CLI-APPROVE)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/cli-approve/spec.md`
- Commit range: ed168da3..HEAD

## What changed

`specone approve A B C --by <name>` approves several specs in one command
(CLI-APPROVE-AC06). Each ID is approved or refused on its own, by the same
rules as a single approve, in the order given; a refused or unknown ID never
stops the others. The text prints one line per ID (`<ID>: approved by
<name>`, or `<ID>: refused` with each reason and its code); the exit code is
0 only when every ID was approved. `--json` prints one object with
`results`, the single-ID result of each ID in order. A repeated ID, an
empty `--by`, or `--pr` with more than one ID is a usage error (exit 2)
before anything is approved. One ID or none works as before, and the
owner slash command `/specone:approve` still takes one ID.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-APPROVE-AC01 | unchanged | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_hardening.py` |
| CLI-APPROVE-AC02 | unchanged | `plugin/cli/tests/test_approve.py` |
| CLI-APPROVE-AC03 | unchanged | `plugin/cli/tests/test_approve.py` |
| CLI-APPROVE-AC04 | unchanged | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_workflow.py` |
| CLI-APPROVE-AC05 | unchanged | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_skill_spec.py` |
| CLI-APPROVE-AC06 | new | `plugin/cli/tests/test_approve_many.py` |

## Decisions made during the work

- AC06 was added by the owner for v0.31 (spec History, 2026-12-22) and
  approved before the build.
- The owner slash command keeps one ID, as OWNER-COMMANDS defines it
  (`owner approve "DEMO EXTRA"` exits 2); only the plain CLI takes several.
- No review findings were waived and no move was forced.

## Follow-ups

- None.
