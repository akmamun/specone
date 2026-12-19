---
id: AUDIT-TRANSITIVE
title: Audit transitive dependencies from lockfiles
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/stack/locks.py
  - plugin/cli/src/specone/audit.py
  - docs/schemas/audit-1.schema.json
  - docs/cli-json.md
  - plugin/skills/security/SKILL.md
  - plugin/cli/src/specone/templates/skills/specone-security/SKILL.md
  - docs/security.md
tests: []
depends_on: [CLI-AUDIT, AUDIT-MAJOR, SKILL-SECURE]
last_reviewed: 2026-12-19
---

# Audit transitive dependencies from lockfiles

## Purpose

`specone audit` checks only the packages a project names itself. A vulnerable package that one of them pulls in is never checked. This spec reads the dependency tree from npm and Python lockfiles and checks every locked package. It names the direct dependency that pulls each one in. `/specone:security` then offers the standard fixes: upgrade that parent first, or pin the fixed version with the package manager's override.

## Users and scenarios

- A developer runs `/specone:security` on a Node project. A vulnerable package deep in `package-lock.json` is reported as "pulled in by `express`". The developer can upgrade `express` or pin the fixed version in `overrides`.
- A Python project locked with `uv.lock` or `poetry.lock` gets the same for its locked packages.

## Requirements

- When an app has a `package-lock.json` (v2 or v3), `uv.lock` or `poetry.lock`, the system shall check every locked registry package its direct dependencies pull in, and name those direct dependencies.
- When the security skill proposes a fix for a transitive package, the system shall offer upgrading a parent first and the package manager's override second.

## Acceptance criteria

### AUDIT-TRANSITIVE-AC01: Locked packages are checked and their parents named

- **Given** an app whose `package-lock.json` (v2 or v3), `uv.lock` or `poetry.lock` locks a registry package that none of its manifests names, reached through one or more of its direct dependencies, and also locks a non-registry entry (a git, path or URL source)
- **When** `specone audit --json` runs
- **Then** the registry package's version is sent to OSV with the direct ones, and the non-registry entry is not sent
- **And** each advisory and each `packages[]` row has `transitive` (`true` for such a package, `false` for a direct dependency) and `via` (the sorted names of the direct dependencies whose locked tree contains it; `[]` for a direct dependency)
- **And** for a transitive package, `apps[].source` is the lockfile's path from the project root and `apps[].line` is null
- **And** `checked` counts the transitive versions too
- **And** the text output adds `(via <names>)` to the advisory line of a transitive package
- **And** the line "checked direct dependencies only" is left out when every npm and Python app has one of these lockfiles

### AUDIT-TRANSITIVE-AC02: Other lockfiles and Go

- **Given** an npm or Python app with only `pnpm-lock.yaml`, `yarn.lock`, `pdm.lock`, `Pipfile.lock`, an npm v1 `package-lock.json`, or no lockfile, and a Go app whose `go.mod` has a `// indirect` `require` line
- **When** `specone audit --json` runs
- **Then** only the npm or Python app's direct dependencies are checked, as before, and their rows have `transitive: false` and `via: []`
- **And** the Go app's `require` lines are all checked, as before; a `// indirect` module's rows have `transitive: true` and `via: []` (go.mod names no parent), the others `transitive: false` and `via: []`
- **And** the line "checked direct dependencies only" is printed by today's rule

### AUDIT-TRANSITIVE-AC03: The security skill offers parent upgrade, then override

- **Given** the `/specone:security` skill text and its portable copy `specone-security` (both the same)
- **When** it reports advisories and proposes a fix for a row with `transitive: true` and a non-empty `via`
- **Then** its report step says transitive packages are checked for npm v2/v3 `package-lock.json`, `uv.lock` and `poetry.lock`, and only direct dependencies for other npm and Python lockfiles; it shows `(via <names>)` on each transitive advisory
- **And** it says the package is pulled in by the names in `via`, and never installs it as a new direct dependency except as Poetry's second choice below
- **And** it asks one question for that package with two choices. First: upgrade a parent in `via` to a version the owner picks after checking that parent's release notes; the owner types the parent and version, and it runs the same upgrade command as for a direct package. Second: pin the fixed version with the detected manager's override: npm, `"overrides": {"<package>": "<upgrade_to>"}` in `package.json`, then `npm install`; uv, `constraint-dependencies = ["<package>>=<upgrade_to>"]` under `[tool.uv]` in `pyproject.toml`, then `uv lock`; Poetry has no override, so `poetry add "<package>>=<upgrade_to>"`
- **And** the 14-day release-age exception applies to both choices; the suggested answer is the first choice, and with `upgrade_major: true` the AUDIT-MAJOR rules apply (own message, no suggested answer)
- **And** after the owner's choice it changes only that and runs only that command
- **And** a Go row (`via: []`) keeps today's fix: `go get <module>@<upgrade_to>`, then `go mod tidy`

## Constraints and non-goals

- Owner decisions 2026-12-19: npm `package-lock.json` v2/v3 and Python `uv.lock` / `poetry.lock` only. pnpm, yarn, `pdm.lock`, `Pipfile.lock`, npm v1 locks and Go stay as they are (they need a YAML or custom parser, or running `go mod graph`); a later proposal. The skill names the parent and the override; no registry lookups to compute a parent version.
- Go checks the same modules as today (GO-AUDIT): every `go.mod` `require` line, also `// indirect`. Owner decision 2026-12-19: a `// indirect` module is marked `transitive: true` with `via: []`; its fix stays `go get`.
- `via` comes from the lockfile's own dependency lists: `packages[*].dependencies`, `optionalDependencies` and `peerDependencies` in `package-lock.json`; `[[package]].dependencies` in `uv.lock`; `[package.dependencies]` in `poetry.lock`. Development and optional dependencies are included, as in the direct audit. Names are compared as the direct audit does (PEP 503 for Python).
- Each app checks only the locked packages reachable from its own direct dependencies, so a shared root lockfile or a workspace never gives an app another app's packages. A locked package whose parent cannot be traced in a broken or partial lockfile is left out.
- Across apps, one package version has `transitive: false` when any app has it as a direct dependency; `via` is the sorted union of every app's parents.
- uv extras (owner, 2026-12-19, review): a dependency that asks for extras (`fastapi[standard]`) is also followed into that package's `[package.optional-dependencies]` lists for those extras only. The extras of an app's direct dependencies come from that app's own project or workspace entry in `uv.lock`, so one member's extras never reach another member's tree.
- Unreadable tree (owner, 2026-12-19, review): when an app's supported lockfile cannot be read, parsed or walked, that app is checked direct-only and `warnings` gets one `lock_tree_unreadable` entry naming the lockfile; the "checked direct dependencies only" line is printed.
- Work limit (owner, 2026-12-19, review): one lockfile walk visits at most 200,000 dependency edges (`LOCK_TREE_MAX_EDGES`); a larger walk is treated as an unreadable tree, so a crafted lockfile cannot hang the audit.
- npm may lock several versions of one package (nested `node_modules`); each version is its own query.
- Never sent to OSV: the project itself, a workspace member, and non-registry entries (uv `source` without `registry`; Poetry `[package.source]` of type git, directory, file or url; npm `link: true`, or a `resolved` value that is not a registry tarball). A non-registry transitive entry is not listed in `not_checkable` (that list is for direct dependencies).
- `transitive` and `via` are required fields on every advisory and `packages[]` row in `docs/schemas/audit-1.schema.json`. The change is additive; the schema name stays `specone.audit/1`. `docs/cli-json.md` describes them. The SARIF format is unchanged; a transitive advisory's location is its lockfile.
- `docs/security.md` says what the audit checks, now including transitive packages for these lockfiles.
- No new dependency (`json` and `tomllib` from the standard library). Only more package names and versions go to OSV, as the audit's privacy line already says.
- Source: item 2 of `docs/proposals/2026-12-14-security-package-updates.md`.

## Glossary

- **Direct dependency:** a package the app's own manifest names.
- **Transitive dependency:** a package that is locked only because another package needs it.
- **Lockfile:** the file a package manager writes with the exact version of every installed package.
- **Parent:** a direct dependency named in `via`.
- **Override:** a package manager setting that forces one version of a transitive package (npm `overrides`, uv `constraint-dependencies`).
- **OSV:** the public database of known vulnerabilities at osv.dev that the audit queries.

## Open questions

## History

- 2026-12-19: Created; spec review applied (10 findings); owner answers: Go `// indirect` is transitive, parent upgrade is the suggested choice.
- 2026-12-19: Constraints record the uv extras rule, the `lock_tree_unreadable` warning and the work limit (owner, review fixes; ACs unchanged).
- 2026-12-19: Done (full lane); change note changes/2026-12-19-audit-transitive.md.
