---
id: CODEX-ROLE-UPGRADE
title: init upgrades Codex role files an older specone wrote
status: active
owner: akmamun
app: cli
code: [CHANGELOG.md, docs/cli-json.md, docs/schemas/init-1.schema.json, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/codex_agents.py, plugin/cli/src/specone/init.py]
tests: []
depends_on: [CODEX-AGENTS]
last_reviewed: 2026-12-28
---

# init upgrades Codex role files an older specone wrote

## Purpose

`specone init --tools codex` writes seven Codex role files under
`.codex/agents/` (CODEX-AGENTS). Today init never changes such a file once it
exists. When a new specone release changes a role's text, a file the older
release wrote, and nobody edited, counts as "existing file differs". It stays
stale and init warns about it on every run. This spec lets init rewrite a
role file that is exactly what an older specone release wrote, the same way
init already upgrades an older launcher (GUARD-SELF-AC07). Any other role
file is kept as today.

## Users and scenarios

- An owner upgrades specone and runs `specone init` again. The unedited role
  files from the older release are rewritten to the new text, with no warning.
- An owner who edited a role file runs `specone init` again. The file is kept,
  and init warns as it does today.

## Requirements

- When init finds a role file whose text equals a role text an older specone
  release wrote for that role, the system shall rewrite it with the current
  text.
- When a role file differs from the current text in any other way, the system
  shall keep it unchanged and warn, as today.

## Acceptance criteria

### CODEX-ROLE-UPGRADE-AC01: init rewrites an unedited older role file

- **Given** a project with Codex selected and a regular file
  `.codex/agents/specone-<role>.toml` whose text differs from the text init
  renders now for that role, whose exact bytes have a SHA-256 in the CLI's
  list of shipped texts for that same role, and for which none of AC02's
  keep cases holds
- **When** `specone init` runs
- **Then** init rewrites the file with the current text; its `codex_agents`
  row has action `update`, the text report has the line
  `updated .codex/agents/specone-<role>.toml`, and the `git add` command
  init prints names it
- **And** with `--dry-run` the row has action `update`, the text report has
  the line `would update .codex/agents/specone-<role>.toml`, and nothing is
  written
- **And** `docs/cli-json.md` and `docs/schemas/init-1.schema.json` list the
  `update` action, and the `codex_agent_not_added` description says the
  target differs and is not an older shipped text for that role

### CODEX-ROLE-UPGRADE-AC02: every other differing role file is kept (fail closed)

- **Given** a project with Codex selected and a role file that differs from
  the text init renders now
- **When** `specone init` runs, with or without `--dry-run`
- **Then** init leaves the file unchanged, with action `not_added` and the
  `codex_agent_not_added` warning as today, when any of these holds:
  - (a) its SHA-256 is not in the list for that role (an edited file, or
    another role's shipped text);
  - (b) init cannot read it;
  - (c) it is a symlink or not a regular file;
  - (d) `.codex` or `.codex/agents` is not a real folder;
  - (e) its role name is defined in another file;
  - (f) init cannot render the current text for that role (its bundled role
    instructions are missing).
- **And** a rewrite happens only on a positive match; any error while reading
  or hashing the file keeps it unchanged
- **And** init hashes the file again right before it writes; when the hash
  no longer matches (the file was edited after the plan), the file is kept
  with the warning and init still exits 0

### CODEX-ROLE-UPGRADE-AC03: the shipped list covers every released role text

- **Given** the list of shipped role texts in the CLI, one SHA-256 per role
  for each released version that changed that role, starting at v0.34.0
- **When** the test suite runs
- **Then** one test checks that the list holds the SHA-256 of each role text
  the current CLI renders, so a release that changes a role cannot ship
  without its new hash
- **And** the seven role files that release v0.34.0 writes (rendered from
  the v0.34.0 release commit, not from later batch changes) are kept as test
  fixtures, and a test
  shows each one hashes to a listed value for its role and is rewritten by
  init; a test with one line edited in a fixture shows the file unchanged and
  the warning

## Constraints and non-goals

- Amends this approved AC, by an `Amended by CODEX-ROLE-UPGRADE` History line
  in CODEX-AGENTS, with no AC text change (D0034):
  - CODEX-AGENTS-AC01: "Preserve user edits and unrelated files, warn on
    conflicts, never duplicate roles, never write during preview and leave
    non-Codex installs unchanged." This stays true. A role file that equals
    an older shipped role text is no longer kept with a conflict warning:
    init rewrites it (AC01). The report's actions grow from `create`,
    `unchanged` and `not_added` to also include `update`.
- The v0.34.0 fixtures are LF files; the repo's `* text=auto eol=lf` rule
  in `.gitattributes` keeps their bytes the same on every OS checkout.
- The match is on the file's exact bytes, with no normalization. A file with
  other line endings or a trailing edit is treated as edited and kept. This
  is the safe default.
- The list lives in the CLI next to the role code, like `SHIPPED_LAUNCHERS`
  in `init.py`. It is updated by hand in the release that changes a role.
- A rewrite that cannot be written stops init with exit 1 and
  `cannot write <path>`, as for any other planned file; a role file that
  became a symlink after planning is refused the same way (today's rule).
- Init never deletes a role file, and it does not remove roles a later
  release stops shipping. This spec changes nothing for other tools or for
  the guard hooks in `.codex/hooks.json`.
- No new dependency, no new command and no new flag. `--replace-skills` does
  not apply to role files.

## Glossary

- Role file: one `.codex/agents/specone-<role>.toml` file init writes for a
  Codex helper role.
- Shipped role text: the exact text a released specone wrote for one role.
- SHA-256: a fixed-length fingerprint of a file's bytes; two files with the
  same fingerprint have the same text.

## Open questions

## Spec review

- 2026-12-28: fresh spec-reviewer pass, 6 findings applied: AC01's match
  condition moved to the Given and AC02's keep cases excluded; exact report
  lines quoted; `codex_agent_not_added` doc wording added; fixture line
  endings tied to `.gitattributes`; re-hash before write keeps a file edited
  after the plan (fail closed, the reviewer's recommended default); AC02's
  keep cases split into a list.

## History

- 2026-12-28: Created.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-codex-role-upgrade.md.
- 2026-12-28: Owner accepted: an unreadable `.toml` in `.codex/agents` keeps every role file (fail closed), though AC02's keep list does not name it; tested; AC text unchanged.
