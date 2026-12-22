feat(SECURE-VIA-SPEC): Security audit fixes go through the spec flow

## What changed

`/specone:security` now sends each picked code finding that a local test
can reproduce, or that changes behavior, through the `/specone:fix` flow:
its own AC, the owner's approval, red, fix, green, review, verify, on the
spec's own branch. The tree must be clean first. Only untestable fixes
(marked `Untested: <reason>`) and dependency upgrades stay on
`fix/secure-<YYYYMMDD>`, made only when needed. An unanswered owner choice
stays `Not fixed: waiting for your choice`. The report names the proof
(`Fixed by <SPEC-ID>-ACnn`) and every branch. Skill text only; no CLI
change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURE-VIA-SPEC-AC01 | Testable code findings go through the fix flow | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_review16.py`, `plugin/cli/tests/test_skill_secure.py` |
| SECURE-VIA-SPEC-AC02 | Untested fixes and upgrades stay on the audit branch | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_secure.py` |
| SECURE-VIA-SPEC-AC03 | The report names the proof | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_secure.py` |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T20:04:21Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T08:37:43Z |

## Review

- By severity: minor 1, nit 1
- By lens: spec-compliance 2
- Open 0, fixed 2, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-secure-via-spec.md](changes/2026-12-22-secure-via-spec.md)
