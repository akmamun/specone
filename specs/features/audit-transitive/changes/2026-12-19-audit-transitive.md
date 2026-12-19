# Change note: Audit transitive dependencies from lockfiles (AUDIT-TRANSITIVE)

- Type: feature
- Date: 2026-12-19
- Spec: `specs/features/audit-transitive/spec.md`
- Commit range: 4374f529..HEAD

## What changed

- `specone audit` now checks every locked registry package that an app's direct dependencies pull in, for npm v2/v3 `package-lock.json`, `uv.lock` and `poetry.lock`. Each advisory and `packages[]` row has `transitive` and `via` (the direct dependencies that pull it in); the text output adds `(via ...)`.
- Other lockfiles (pnpm, yarn, `pdm.lock`, `Pipfile.lock`, npm v1) stay direct-only. Go `// indirect` modules are marked `transitive: true` with `via: []`.
- `/specone:security` says which package pulls a vulnerable one in and asks one question: upgrade a parent (suggested; the owner types the parent and version, which must be in `via` and a plain version) or pin the fixed version with the manager's override (npm `overrides`, uv `constraint-dependencies`; Poetry: `poetry add`). Go keeps `go get`.
- Git, path, URL, link and workspace entries are never sent to OSV. A lockfile that cannot be walked, or needs more than 200,000 edges, leaves that app direct-only with a `lock_tree_unreadable` warning.
- `docs/security.md` says package names from a private registry in the lockfile are sent to OSV too.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC01 | new | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC02 | new | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC03 | new | `plugin/cli/tests/test_skill_secure.py` |

## Decisions made during the work

- Owner, 2026-12-19: npm v2/v3, uv and Poetry lockfiles only; name the parent and offer the override, no registry lookups; Go `// indirect` is transitive with no `via`; the parent upgrade is the suggested choice; ship in v0.28.0.
- Owner, 2026-12-19 (review): Constraints record the uv extras rule (per workspace member), the `lock_tree_unreadable` warning and the work limit.
- Review: round 1 found 5 minor and 2 nits (silent tree errors, a repeated query filter, uv extras, an unbounded walk, private registry names, an unchecked typed parent, a docstring); round 2 found 4 minor (the walk cap checked late, behavior missing from the spec, uv extras shared across workspace members). All fixed. F8 (spec wording) stays open only because its cited file did not change after the fix; the owner may accept it.

## Follow-ups

- pnpm, yarn, `pdm.lock`, `Pipfile.lock` and Go module graphs (a later proposal).
