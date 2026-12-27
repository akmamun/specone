feat(SECURITY-CLAIMS): Security claims say exactly what each tool enforces

## What changed

README and `SECURITY.md` no longer make absolute claims: each control names
the tool that enforces it, and the pull request diff of `state.json`,
`review.sarif` and `.specone/audit-waivers.toml` is the control everywhere.
The `AGENTS.md` template gets secret-file and protected-file rules. The
security and fix skills install Python packages from wheels only where pip
and uv allow it, and Poetry, PDM and Pipenv installs say first that they can
run build code. The workflows init writes install a hash-pinned build backend
first. `docs/security.md` lists the known gaps, shows a Claude Code sandbox
snippet and a release check, and adds a note for skill scanners. A draft
rescan request waits for the owner in `docs/proposals/`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURITY-CLAIMS-AC01 | README and SECURITY.md make no absolute claims | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC02 | AGENTS.md has secret-file and protected-file rules | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC03 | Python installs refuse source builds or say they may build | `plugin/cli/tests/test_security_claims.py`, `plugin/cli/tests/test_audit_safe_install.py` |
| SECURITY-CLAIMS-AC04 | Workflows init writes install specone with pinned build tools | `plugin/cli/tests/test_security_claims.py`, `plugin/cli/tests/test_scheduled_audit.py` |
| SECURITY-CLAIMS-AC05 | docs/security.md lists every known gap | `plugin/cli/tests/test_security_claims.py` |
| SECURITY-CLAIMS-AC06 | A note for skill scanners, and a draft rescan request | `plugin/cli/tests/test_security_claims.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SECURITY-CLAIMS` | 2 | 2026-12-27T14:14:29Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-CLAIMS` | 0 | 2026-12-27T15:52:11Z |
| verify | `make -C ../.. check` | 0 | 2026-12-27T15:55:57Z |

## Review

Review: 7 findings; by severity: blocker 0, major 1, minor 3, nit 3; by lens: security 3, spec-compliance 4; open 0, fixed 7, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-security-claims.md](changes/2026-12-27-security-claims.md)
