# Change note: Audit transitive dependencies from lockfiles, more lockfiles and Go parents (AUDIT-TRANSITIVE)

- Type: feature
- Date: 2026-12-19
- Spec: `specs/features/audit-transitive/spec.md`
- Commit range: main..feat/audit-transitive
- Earlier note: [2026-12-19-audit-transitive.md](2026-12-19-audit-transitive.md)

## What changed

- `specone audit` now walks `pnpm-lock.yaml` (v6 and later), `yarn.lock` (v1 and berry) and `pdm.lock` with parents (`via`), and checks every registry entry of `Pipfile.lock` with `via: []`.
- For Go, `go mod graph` runs offline (no proxy, VCS, workspace, user env file or toolchain switch; 30 s) to name the direct modules that pull in each `// indirect` one. Without the tool, or when the graph cannot be listed, one `go_graph_unavailable` warning and `via: []`; the checked modules never change.
- Only npm v1 locks, pnpm below v6 and apps without a lockfile stay direct-only.
- The security skill names each lockfile, the override per package manager (pnpm, yarn, PDM, Pipenv, Go) and asks a yes/no question when a package has no named parent.
- PDM requested extras come from the app's `pyproject.toml`; one PEP 508 parser and one yarn parser are shared with stack detection.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC02 | changed | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC03 | changed | `plugin/cli/tests/test_skill_secure.py` |
| AUDIT-TRANSITIVE-AC04 | new | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC05 | new | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC06 | new | `plugin/cli/tests/test_audit.py`, `plugin/cli/tests/test_go_audit.py` |

## Decisions made during the work

- Owner, 2026-12-19: pnpm, yarn, PDM with parents; Pipfile.lock flat; Go parents via `go mod graph`; pnpm overrides in `pnpm-workspace.yaml` when present; warn when `go` is missing.
- Owner, 2026-12-19: Constraints lines for PDM extras from `pyproject.toml` and an oversized Go graph counted as unavailable; Go hardening and the 200-character reason cut added the same way.
- Review round 1: 12 findings (2 major duplicated parsers, minors on work bounds, Go env, tests), all fixed. Round 2: 3 minors fixed; one nit left open (F21: `go mod graph` output is read whole before the line limit; bounded by the 30 s limit).

## Follow-ups

- F21 (nit): read `go mod graph` output with a byte limit.
