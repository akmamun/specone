feat(AUDIT-MAJOR): flag major-version security upgrades

## What changed

- `specone audit --json` sets `upgrade_major` (true, false or null) on every advisory and `packages[]` row: a major jump when the first version number changes, or both start with `0` and the second changes. The text output adds `(major)` to such upgrade lines. The schema (`specone.audit/1`) requires the field and `docs/cli-json.md` describes it; SARIF is unchanged.
- `/specone:security` asks about a major upgrade in its own message, after the other upgrade questions, with no suggested answer and a warning to check the release notes or changelog first. It reads the flag from the CLI.
- New `docs/security.md` (linked from `docs/README.md`): what the audit checks, what `upgrade_major` means, and a hardened GitHub Actions recipe that runs the audit on every pull request and uploads the SARIF report.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-MAJOR-AC01 | Major jumps are marked | `plugin/cli/tests/test_audit.py` |
| AUDIT-MAJOR-AC02 | The security skill asks major upgrades separately | `plugin/cli/tests/test_skill_secure.py`, `plugin/cli/tests/test_skill_contract.py` |
| AUDIT-MAJOR-AC03 | CI recipe in docs/security.md | `plugin/cli/tests/test_audit.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 (only the three changed test modules failed, on assertions) |
| green | `make -C ../.. test` | 0 (114 modules, 3481 tests) |
| red (review fix F4) | `make -C ../.. test` | 2 (only the new F4 test failed) |
| green (review fixes) | `make -C ../.. test` | 0 (114 modules, 3482 tests) |

Verify: `make check` exit 0.

## Review

Findings: 2 major, 3 minor, 2 nit (spec-compliance 4, security 3). Fixed: 7; open: 0; waived: 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-audit-major.md](changes/2026-12-19-audit-major.md)
