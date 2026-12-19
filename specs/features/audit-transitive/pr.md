feat(AUDIT-TRANSITIVE): audit transitive dependencies from lockfiles

## What changed

- `specone audit` checks every locked registry package an app's direct dependencies pull in, for npm v2/v3 `package-lock.json`, `uv.lock` and `poetry.lock`; advisories and `packages[]` rows have `transitive` and `via`, and the text output adds `(via ...)`.
- Other lockfiles stay direct-only; Go `// indirect` modules are `transitive: true` with `via: []`.
- `/specone:security` names the parent and asks: upgrade a parent (suggested) or pin with the manager's override (npm `overrides`, uv `constraint-dependencies`, Poetry `poetry add`); Go keeps `go get`.
- Non-registry and workspace entries are never sent to OSV; an unreadable or oversized tree leaves the app direct-only with a `lock_tree_unreadable` warning.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC01 | Locked packages are checked and their parents named | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC02 | Other lockfiles and Go | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC03 | The security skill offers parent upgrade, then override | `plugin/cli/tests/test_skill_secure.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 136 s |
| green | `make -C ../.. test` | 0 | 161 s |

## Review

8 minor and 2 nits (spec-compliance 7, security 3) over two rounds; 9 fixed, 1 open (F8, spec wording fixed in Constraints; its cited file did not change, so it stays open for the owner to accept). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-audit-transitive.md](changes/2026-12-19-audit-transitive.md)
