feat(AUDIT-TRANSITIVE): audit pnpm, yarn, PDM and Pipfile trees; Go parents

## What changed

- `specone audit` walks `pnpm-lock.yaml` (v6+), `yarn.lock` (v1, berry) and `pdm.lock` with parents (`via`); `Pipfile.lock` entries are checked with `via: []`.
- Go: `go mod graph` runs offline (30 s, no shell, no proxy/VCS/user env/toolchain switch) to name the parents of `// indirect` modules; `go_graph_unavailable` warns when it cannot. Checked modules never change.
- Only npm v1, pnpm below v6 and no lockfile stay direct-only.
- Security skill: each lockfile, override per manager, yes/no question for packages with no named parent.
- One shared PEP 508 parser and one yarn parser; crafted lockfiles stay bounded.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| AUDIT-TRANSITIVE-AC02 | Direct-only cases and Go warning | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC03 | Skill names parents and overrides | `plugin/cli/tests/test_skill_secure.py` |
| AUDIT-TRANSITIVE-AC04 | pnpm, yarn and PDM parents | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC05 | Pipfile.lock flat | `plugin/cli/tests/test_audit.py` |
| AUDIT-TRANSITIVE-AC06 | Go parents from go mod graph | `plugin/cli/tests/test_audit.py`, `plugin/cli/tests/test_go_audit.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 |
| green | `make -C ../.. test` | 0 |

## Review

25 findings this spec in total (2 major, 19 minor, 4 nit; spec-compliance 17, security 8): 23 fixed, 1 accepted by the owner (earlier round), 1 nit open (F21, Go graph output read whole before the line limit). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-audit-transitive-lockfiles.md](changes/2026-12-19-audit-transitive-lockfiles.md)
