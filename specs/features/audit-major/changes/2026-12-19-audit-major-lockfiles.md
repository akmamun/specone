# Change note: Major-version upgrades and a CI recipe for the audit (AUDIT-MAJOR)

- Type: feature
- Date: 2026-12-19
- Spec: `specs/features/audit-major/spec.md`
- Commit range: main..feat/audit-major

## What changed

- `docs/security.md` names every lockfile whose dependencies the audit reads (npm v2/v3, pnpm v6+, yarn, uv, Poetry, PDM, Pipfile) and says Go names the parents of `// indirect` modules with `go mod graph` when the `go` tool is installed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-MAJOR-AC03 | changed | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner, 2026-12-19: AC03 defers to the extended AUDIT-TRANSITIVE lockfile list.
- The AC03 test now compares flattened text (facts, not layout), so a line break inside a phrase no longer fails it.
- Review: no findings.

## Follow-ups

-
