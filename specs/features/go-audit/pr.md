feat(GO-AUDIT): specone audit checks Go modules

## What changed

`specone audit` queries OSV (ecosystem `Go`) for every go.mod require (direct and `// indirect`), versions from go.sum when present, sent as written. `replace => Y vZ` checks Y vZ; local replaces are not checkable; no go.sum gives `lock_missing`; odd lines give `manifest_invalid`. Go dependencies also appear in stack-deps.md. Schemas gain only additions.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GO-AUDIT-AC01 | Go module versions are checked | plugin/cli/tests/test_go_audit.py |
| GO-AUDIT-AC02 | Missing or odd versions do not fail the audit | plugin/cli/tests/test_go_audit.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-13T00:40:10Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-13T04:09:51Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 1 major, 2 minor, 5 nit.
- By lens: spec-compliance 7, security 1.
- 8 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-13-go-audit.md](changes/2026-12-13-go-audit.md)
