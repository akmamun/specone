feat(CLI-APPROVE): Approval and state-aware guards

## What changed

`specone approve A B C --by <name>` approves several specs in one command
(CLI-APPROVE-AC06). Each ID is approved or refused on its own, in order; a
refused or unknown ID never stops the others. One line per ID; exit 0 only
when all were approved. `--json` prints `results`, one single-ID result per
ID. A repeated ID, an empty `--by` or `--pr` with several IDs exits 2 before
anything is approved. One ID or none works as before; `/specone:approve`
still takes one ID.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-APPROVE-AC01 | Approve a spec | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_hardening.py` |
| CLI-APPROVE-AC02 | ACs changed after approval | `plugin/cli/tests/test_approve.py` |
| CLI-APPROVE-AC03 | Untested ACs in late states | `plugin/cli/tests/test_approve.py` |
| CLI-APPROVE-AC04 | Forced override | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_workflow.py` |
| CLI-APPROVE-AC05 | Developer review request closed on approval | `plugin/cli/tests/test_approve.py`, `plugin/cli/tests/test_skill_spec.py` |
| CLI-APPROVE-AC06 | Several specs in one command | `plugin/cli/tests/test_approve_many.py` |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T07:07:43Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T07:52:49Z |

## Review

- By severity: minor 1, nit 1
- By lens: spec-compliance 2
- Open 1, fixed 1, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-cli-approve.md](changes/2026-12-22-cli-approve.md)
