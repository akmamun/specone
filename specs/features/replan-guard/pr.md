feat(REPLAN-GUARD): Replan guard: sensitive files and a cap ask the owner; replans are remembered

## What changed

Skill text only. The full-lane implement step asks the owner instead of an automatic replan for sensitive files (specone, CI, agent instruction files, the spec's own folder, Makefile, package and lock files, test files), a file already replanned, a fourth replan, several files at once, or a path that is not plain. The plan step records each automatic replan under `## Auto-replans` in `design.md`; an owner-approved file goes in with `owner approved: <file>: <answer>` and adds no line. Portable copies regenerated.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REPLAN-GUARD-AC01 | Sensitive files ask the owner | plugin/cli/tests/test_replan_guard.py |
| REPLAN-GUARD-AC02 | Once per file and a cap of three | plugin/cli/tests/test_replan_guard.py |
| REPLAN-GUARD-AC03 | design.md records each automatic replan | plugin/cli/tests/test_replan_guard.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T14:47:14Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T16:09:48Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 3 major, 7 minor, 2 nit.
- By lens: security 5, spec-compliance 7.
- 12 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-replan-guard.md](changes/2026-12-12-replan-guard.md)
