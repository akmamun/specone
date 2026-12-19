fix(TEST-CLEANUP): robust temp folder cleanup in the test suite

## What changed

- Tests run git with background work off (gc, maintenance, file-system monitor).
- `rmtree_force()` retries once on "directory not empty" and names leftover files on a second failure.
- `test_dist.py` temp git repos and the direct git calls in three test files use the shared helpers.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| TEST-CLEANUP-AC01 | Temporary git projects are removed reliably | `plugin/cli/tests/test_test_cleanup.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 |
| green | `make -C ../.. test` | 0 |

## Review

Spec-compliance: 3 minor, all fixed. Security: no findings. Open 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-test-cleanup.md](changes/2026-12-19-test-cleanup.md)
