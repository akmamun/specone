feat(SPEC-AMEND): Change an approved AC with one command

## What changed

New internal command `specone amend <ID> --note -` (reason on stdin). After
an approved AC is edited or added, it writes one History line with the
changed AC IDs and the masked reason, sends the spec back to `spec_review`
(through `draft` from `done`) and prints the approve command. It checks
every move and validation before any write, exits 1 when no AC changed and
2 on an empty reason, and never approves. The spec and fix skills run it in
place of the hand steps and never show it to the user. After re-approval
the build resumes at `/specone:spec <ID>` with a new red, then green run.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SPEC-AMEND-AC01 | amend records the change and asks for approval | `plugin/cli/tests/test_spec_amend.py` |
| SPEC-AMEND-AC02 | After approval the build resumes | `plugin/cli/tests/test_spec_amend.py`, `plugin/cli/tests/test_skill_fix.py`, `plugin/cli/tests/test_skill_spec_review.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T07:09:23Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T07:33:22Z |

## Review

- By severity: minor 3
- By lens: spec-compliance 2, security 1
- Open 0, fixed 3, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-spec-amend.md](changes/2026-12-22-spec-amend.md)
