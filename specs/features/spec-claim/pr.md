feat(SPEC-CLAIM): share build activity across linked worktrees

## What changed

Specone tracks build activity across linked Git worktrees.
Status and next show the folder, branch, tool and time. A warning
identifies a build elsewhere. Explicit takeover records the previous
owner and writes a handoff note. Stalled builds remain visible.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SPEC-CLAIM-AC01 | The active build is recorded and shown | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC02 | A parallel build is warned about | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC03 | A stalled build is shown | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC04 | A takeover is recorded | `plugin/cli/tests/test_claims.py` |

## Red and green

- red at 2026-12-17T01:10:07Z ran `make -C ../.. test` with exit 2 in 151.411s.
- green at 2026-12-17T01:14:28Z ran `make -C ../.. test` with exit 2 in 160.175s.
- green at 2026-12-17T01:17:40Z ran `make -C ../.. test` with exit 0 in 149.12s.
- verify at 2026-12-17T01:20:31Z ran `make -C ../.. check` with exit 0 in 180.504s.

The initial green attempt identified missing optional fields in the recorded-run schema.

## Review

No findings.

## Waivers

None.

## Change note

[Build activity](changes/2026-12-17-spec-claim.md)
