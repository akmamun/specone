fix(AUDIT-MAJOR): skip the SARIF upload on Dependabot pull requests

## What changed

- The CI recipe in `docs/security.md` skips the SARIF upload on pull requests opened by Dependabot (read-only token); the audit still runs.
- `docs/security.md` lists what the audit checks per lockfile type (transitive packages for npm v2/v3 `package-lock.json`, `uv.lock` and `poetry.lock`, from AUDIT-TRANSITIVE in the same release).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-MAJOR-AC03 | CI recipe in docs/security.md (reworded) | `plugin/cli/tests/test_audit.py` |
| AUDIT-MAJOR-AC04 | The recipe skips the upload on Dependabot pull requests | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 158 s |
| green | `make -C ../.. test` | 0 | 170 s |

## Review

Spec-compliance: 2 minor, 1 nit (test checks tied to line layout, missing lockfile qualifiers, a Constraints line against AC03), all fixed. Security: no findings. Open 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-audit-major-dependabot.md](changes/2026-12-19-audit-major-dependabot.md)
