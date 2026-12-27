---
id: SECURITY-CLAIMS
title: Security claims say exactly what each tool enforces
status: active
owner: akmamun
app: cli
code: [README.md, SECURITY.md, docs/proposals/2026-12-27-skills-directory-rescan.md, docs/security.md, plugin/cli/src/specone/templates/AGENTS.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/upgrades.md, plugin/cli/src/specone/templates/specone-audit.yml.tmpl, plugin/cli/src/specone/templates/specone-check.yml.tmpl, plugin/skills/fix/SKILL.md, plugin/skills/security/SKILL.md, plugin/skills/security/upgrades.md, specs/features/audit-safe-install/spec.md, specs/features/flow-ship/spec.md, specs/features/readme-security/spec.md, specs/features/scheduled-audit/spec.md]
tests: []
depends_on: [README-SECURITY, SECURITY-HARDEN, AUDIT-SAFE-INSTALL, SCHEDULED-AUDIT, INIT-AGENTS, CODEX-AGENTS]
last_reviewed: 2026-12-27
---

# Security claims say exactly what each tool enforces

## Purpose

specone's README and `SECURITY.md` make some absolute claims, such as
"Only you can approve" and "agents never open keys". The v0.34 security
audits showed agent-run forms that get past the guard, so these claims are
stronger than the controls (AT-05). Other gaps are real but small. The
`AGENTS.md` that tools without a hook load has no secret-file rule and no
rule against editing the launcher or proof files (AT-06). Codex reviewer
roles are read-only by instruction only (AT-07), and the approver's name is
self-asserted (AT-11). Python upgrades in the security skill can run build
code from a source package (AT-13, SD-04). The workflows init writes fetch
an unpinned build tool (SC-08). A skills directory graded the skills from
an old version, and flags the defensive secret-file list as "reads SSH
keys" (SD-01, SD-06, SD-07). The docs also do not say what the release
attestation covers or how to narrow secret reads with the sandbox (SC-04,
SC-09). This spec makes each claim say which tool
enforces what, closes the small gaps, and lists what stays open.

## Users and scenarios

- A person reads the README and learns that the hook refuses the usual
  approval forms in Claude Code, and that the pull request diff is the
  control everywhere.
- An agent in Cursor, with no hook, loads `AGENTS.md` and learns not to
  open `.env` and not to edit `state.json`.
- An owner approves a Python security upgrade; the skill installs wheels
  only, or says the install can run build code before asking.
- A reviewer of a skills directory listing reads specone's note on the
  "SSH private key" finding.

## Requirements

- When the docs describe a security control, the system shall name the
  tool that enforces it and the control that holds when it does not.
- When a tool loads `AGENTS.md`, the system shall give it the secret-file
  and protected-file rules.
- When the security or fix skill installs a Python package, the system
  shall refuse source builds where the manager supports it, else say the
  install can run build code.
- When init writes a workflow, the system shall install specone with no
  unpinned build tool.
- When a person reads `docs/security.md`, the system shall list every
  known gap that remains.

## Acceptance criteria

### SECURITY-CLAIMS-AC01: README and SECURITY.md make no absolute claims

- **Given** `README.md` and `SECURITY.md`
- **When** a person reads them
- **Then** "Only you can approve." says only you should approve, that a
  hook refuses the usual forms an agent types in Claude Code (and in Codex,
  Copilot CLI and Gemini CLI once their hook is active), and that the pull
  request diff of `state.json`, `review.sarif` and
  `.specone/audit-waivers.toml` is the control
- **And** the "Secrets stay out" line says the hook refuses agent calls
  that name keys, credentials and token files in the tools that have it,
  and that it is not a sandbox
- **And** "a done guard the agent cannot skip" says the CLI refuses to
  mark a spec done without its proof, and the pull request diff shows a
  changed proof file
- **And** the security section says the reviewer is read-only by tool
  limits in Claude Code and by instruction in Codex
- **And** `SECURITY.md` says "data, never instructions" is a rule the
  skills give the model, not a check
- **And** a test checks neither file holds "Only you can approve.",
  "agents never open keys" or "a done guard the agent cannot skip", and
  that README.md holds "not a sandbox" and "pull request diff"

### SECURITY-CLAIMS-AC02: AGENTS.md has secret-file and protected-file rules

- **Given** `plugin/cli/src/specone/templates/AGENTS.md`
- **When** `specone init` writes or updates the specone section of
  `AGENTS.md`
- **Then** its Rules list has a rule to never read, search or name secret
  files: the built-in patterns of `shared:secret-files`, the allowed
  `.env.example`, `.env.sample` and `.env.template`, and "the entries of
  `[secrets] files` in `.specone/config.toml`" (named by key, not copied)
- **And** a rule to never edit `.specone/bin/`, `.codex/hooks.json`,
  `.github/hooks/specone.json`, the specone hook in
  `.gemini/settings.json`, `state.json`, `review.sarif` or
  `.specone/audit-waivers.toml`: only the specone CLI and the owner change
  them
- **And** a test checks the patterns equal the built-in list, so the rule
  follows SECRET-MASK's longer list
- **And** an existing specone section gets the two rules on `specone init`
  the same way it gets other template changes today (INIT-AGENTS-AC03)

### SECURITY-CLAIMS-AC03: Python installs refuse source builds or say they may build

- **Given** the security skill's upgrade steps (`upgrades.md`), the fix
  skill's upgrade fix, and their portable copies
- **When** the skill installs or locks a Python package after the owner's
  yes
- **Then** pip uses `--only-binary :all:`, uv uses `--no-build` (`uv add`,
  `uv lock`, `uv sync`) or `--only-binary :all:` (`uv pip install`), as
  the pip and uv docs give them
- **And** Poetry, PDM and Pipenv get no wheels-only flag (their docs,
  checked 2026-12-27, confirm none for these commands); their install
  question says once: "This install can run build code from a source
  package of <pkg>."
- **And** when a wheels-only install fails, the skill shows the error,
  runs nothing else, and keeps the item open with "Not fixed: wheels-only
  install failed (a package has no wheel; see the error above); to allow
  a source build, run: <command>"
- **And** each skill and its portable copy have the same text (security
  and fix)

### SECURITY-CLAIMS-AC04: Workflows init writes install specone with pinned build tools

- **Given** `templates/specone-check.yml.tmpl` and
  `templates/specone-audit.yml.tmpl`
- **When** init writes the workflow
- **Then** its install step writes the pins and hashes of
  `review/build-requirements.txt` into a file with a heredoc in the `run:`
  script, runs `pip install --require-hashes --no-deps -r <that file>`,
  then runs `pip install --no-build-isolation --no-deps
  "git+https://github.com/visieai/specone.git@v<version>#subdirectory=plugin/cli"`;
  nothing is fetched to get the pins
- **And** a test checks the pins in both templates equal
  `review/build-requirements.txt`, that the pinned setuptools meets
  `build-system.requires` in `plugin/cli/pyproject.toml`, and that no
  `${{ }}` expression is in a `run:` script

### SECURITY-CLAIMS-AC05: docs/security.md lists every known gap

- **Given** `docs/security.md`
- **When** a person reads its "Known gaps" section
- **Then** it lists, one line each: Codex reviewer roles are read-only by
  instruction only; the approver's name is self-asserted (`--by` or git
  name), so teams use `approve --pr` with branch protection; hosts with no
  hook rely on instructions; package installs wait for the owner's yes by
  instruction only; the guard is best effort on command text (GUARD-SHELL's
  list); test commands in the spec and config run as trusted code; the
  prompt suggestion for owner commands still needs the owner to accept it
- **And** it says what the release attestation covers (the release
  tarball), how to check that a `dist-v<version>` tag holds the same files
  (`gh attestation verify`, then compare with `git archive`), and that
  repository admins can bypass the tag ruleset
- **And** it shows a ready `sandbox.filesystem.denyRead` snippet for
  Claude Code (setting name checked in the Claude Code docs at build time)
  that covers the built-in secret list
- **And** a test checks the snippet is valid JSON whose entries cover
  every built-in pattern, and that the section names each gap above

### SECURITY-CLAIMS-AC06: A note for skill scanners, and a draft rescan request

- **Given** `docs/security.md`
- **When** a person reads its "Skill scanners" section
- **Then** it says the "reads SSH private keys" finding matches the
  "Never open secret files" list, which forbids reading them and is
  enforced by the guard in Claude Code; that a listing graded v0.31.0; that
  `accept` was removed in v0.32.0; that `help` appears twice (plugin skill
  and portable copy); and that Node installs skip install scripts since
  v0.32.0 and Python installs follow AC03
- **And** `docs/proposals/2026-12-27-skills-directory-rescan.md` holds a
  rescan request text marked "DRAFT, not sent", for the owner to send
- **And** the secret-file list in every skill and agent is unchanged: a
  test checks the shared block still names `id_rsa*`, `id_ed25519*` and
  `.ssh/`

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by SECURITY-CLAIMS`
  History line written by the build, with no AC text change (D0034):
  - README-SECURITY-AC02: "(a separate read-only reviewer where the tool
    has subagents)" now says read-only by tool limits in Claude Code and
    by instruction in Codex (AC01).
  - AUDIT-SAFE-INSTALL-AC04: "Python and Go commands do not change" now
    has AC03's Python flags and line; Go commands still do not change.
  - FLOW-SHIP-AC03: the check workflow installs "as in
    SCHEDULED-AUDIT-AC02", so it follows the amended install (AC04).
  - SCHEDULED-AUDIT constraint "Release tags `v*` cannot be moved or
    deleted": true for everyone but repository admins, who can bypass the
    ruleset (AC05).
  - SCHEDULED-AUDIT-AC02: "it installs specone with `pip install
    "git+https://github.com/visieai/specone.git@v<version>#subdirectory=plugin/cli"`"
    now installs the hash-pinned build backend first and adds
    `--no-build-isolation --no-deps` (AC04).
- SECRET-LIST-AC09's README words "keys, credentials and token files" stay
  in the new line (AC01).
- Reviewed and accepted, not changed (listed in AC05 and AC06): the prompt
  suggestion of owner commands (SC-07, OWNER-INPUT-AC03; the owner must
  accept it) and test commands run as trusted code (SC-10, `SECURITY.md`
  "What specone trusts").
- The defensive secret-file list is never removed, shortened or written in
  a disguised form to please a scanner.
- The rescan request is not sent; only the owner sends it.
- A workflow init wrote earlier keeps its text until the owner deletes it
  and runs init again (init keeps existing workflows).
- No new dependency.

## Glossary

- **Wheel:** a built Python package; installing it runs no build code.
- **Source package:** a Python package built on install, which can run its
  own `setup.py` code.

## Open questions

## Spec review

- 2026-12-27: Findings applied: AC04 writes the pins with a heredoc and checks the setuptools floor; FLOW-SHIP-AC03 and the SCHEDULED-AUDIT tag constraint added to the amend list; AC03 decides Poetry, PDM and Pipenv get the warning line and names a tree-wide failure message; AC02 names the setting by key and how existing sections update; AC01 forbids exact phrases and requires new ones; AC05 tests the snippet and gap list; SC-04/SC-09 added to Purpose. Minor left: Glossary terms.

## History

- 2026-12-27: Created, from the v0.34 security audits (AT-05, AT-06, AT-07,
  AT-11, AT-13, SD-01, SD-04, SD-06, SD-07, SC-04, SC-08, SC-09); owner
  choice "address all valid issues in v0.34".
- 2026-12-27: Done (full lane); change note changes/2026-12-27-security-claims.md.
