---
id: GUARD-SELF
title: The guard protects its own launcher and hook files
status: draft
owner: akmamun
app: cli
code: []
tests: []
depends_on: [HUMAN-ONLY, SECURITY-HARDEN, OWNER-COMMANDS, OWNER-INPUT, GUARD-GAPS-TWO]
last_reviewed: 2026-12-27
---

# The guard protects its own launcher and hook files

## Purpose

The specone guard refuses an agent's writes to the proof files
(`state.json`, `review.sarif`, `.specone/audit-waivers.toml`). It does not
protect the files that make up the guard itself. The v0.34 security audit
(AT-01, AT-10) showed three gaps. An agent can rewrite the project launcher
`.specone/bin/specone`; the Codex, Copilot CLI and Gemini CLI hooks run that
file, so they stop refusing anything. The owner's own `/specone:approve`
and `/specone:waive` also run that file, so agent code runs inside the
owner's step. An agent can delete the specone hook from `.codex/hooks.json`
or `.gemini/settings.json`. And an agent can roll a proof file back with
`git checkout <rev> -- <file>` or patch it with `git apply`. This spec closes
these gaps, and keeps `specone init` able to write the files.

## Users and scenarios

- An agent in any session tries to rewrite or delete the launcher; the
  guard refuses it, so the host hooks keep working.
- An agent edits `.gemini/settings.json` to change a model setting; the
  edit goes through. An edit that removes the specone hook is refused.
- An agent runs `git checkout main~3 -- specs/features/x/state.json` to
  bring back an older approval; the guard refuses it.
- The owner types `/specone:approve` in a project whose launcher was
  changed; the step runs in the plugin's own CLI and warns the owner.
- The owner runs `specone init` again; it rewrites the launcher and hooks
  as before.

## Requirements

- When an agent writes the launcher or the specone-owned hook file, the
  system shall refuse it like a proof-file write.
- When an agent's change to a shared hook file would remove or alter the
  specone hook, the system shall refuse it.
- When an agent restores or patches a proof file from git, the system
  shall refuse it.
- When an owner step finds a launcher that differs from the one specone
  writes, the system shall run the step itself and warn.
- When the person or an agent runs `specone init`, the system shall still
  write these files.

## Acceptance criteria

### GUARD-SELF-AC01: Agents cannot write the launcher or the specone hook file

- **Given** the guard, in Claude Code and with `--host codex|copilot|gemini`
- **When** an agent writes `.specone/bin/specone`, `.specone/bin/specone.cmd`
  or `.github/hooks/specone.json` (any letter case): with Edit, Write,
  MultiEdit or NotebookEdit, or with a shell or PowerShell write form the
  guard already refuses on proof files (HUMAN-ONLY-AC06,
  GUARD-GAPS-TWO-AC03, SECURITY-HARDEN-AC02), such as `rm` and `mv`, and
  also `chmod` (new, for these files only)
- **Then** the guard refuses it with a reason saying only `specone init`
  writes this file, and the owner may run `specone init` to rewrite it
- **And** reading these files (Read, `cat`) and `git add`, `git diff` and
  `git commit` stay allowed

### GUARD-SELF-AC02: Shared hook files keep the specone hook

- **Given** `.codex/hooks.json` or `.gemini/settings.json`, which also hold
  the user's own settings, with the specone hook in it
- **When** an agent changes the file
- **Then** the guard refuses an Edit or MultiEdit whose old text holds the
  specone guard command (`guard --host`), or whose new text adds or
  changes an entry in the same hook event as the specone hook; a Write
  whose result does not hold the specone hook entry (event, matcher and
  command) exactly as now, or adds another entry to that event; and any
  shell or PowerShell write to the file (the guard cannot see the result)
- **And** an Edit or Write that leaves that hook event unchanged is
  allowed, for example a change of another key in `.gemini/settings.json`;
  a test that changes the specone entry's matcher is refused
- **And** a file without the specone hook is not checked

### GUARD-SELF-AC03: Proof files cannot be restored or patched from git

- **Given** the guard and a proof file or a file of AC01 (a guarded file)
- **When** an agent runs `git checkout <rev> [--] <path>` (with or without
  `--`), or `git restore` with `--source <rev>`, `-s <rev>` or
  `--source=<rev>` in any position, on a `<path>`
  where a path is a guarded file, a glob that matches one, or a folder
  that holds one (such as `specs/` or `.`)
- **Then** the guard refuses it with the proof-file reason
- **And** `git show <rev>:<path> > <guarded file>` is refused by the
  existing redirect rule, and a test shows it
- **And** `git checkout -- <path>` and `git restore <path>` with no revision
  (dropping local changes) stay allowed
- **And** `git apply`, `git am` and `patch` are refused when the patch
  text in the command (a heredoc or here-string), or a named patch file
  inside the project of at most 1 MB, has a `diff --git`, `---` or `+++`
  header naming a guarded file; a patch the guard cannot read is allowed,
  and the docs say so

### GUARD-SELF-AC04: Owner steps run only the launcher specone writes

- **Given** `specone owner approve` or `specone owner waive` in a project
  with `.specone/bin/specone`, on macOS or Linux
- **When** the step starts
- **Then** it runs the launcher, as today, only when the launcher's text
  equals the text `specone init` of this CLI would write for this project
  now (the same `MODE` and `TARGET` init would choose, rendered from
  `launcher.tmpl`)
- **And** otherwise (a changed file, a launcher from another specone
  version, an unreadable file) it runs the step in this process, writes
  the same output it would write without a launcher, and first prints one
  line on stderr: "warning: .specone/bin/specone differs from the launcher
  specone writes; ran this step without it. Run `specone init` to rewrite
  it."
- **And** a test with a changed launcher that would write a marker file,
  and one with the shipped text but `TARGET` set to a project script, show
  the marker is never written and the approval is recorded

### GUARD-SELF-AC05: init still writes the launcher and the hooks

- **Given** a project with or without the launcher and the hook files
- **When** the person, or an agent's shell call, runs `specone init`
  (also `--tools codex,copilot,gemini`)
- **Then** the guard allows the call, and init writes or updates the
  launcher, `.specone/bin/specone.cmd` and the hook files as today
  (OWNER-INPUT-AC06)
- **And** when init cannot merge a hook file and prints the hook to add by
  hand, the message says the owner adds it, not the agent

### GUARD-SELF-AC06: The docs say what is protected and what is not

- **Given** `docs/security.md`, `docs/cli-json.md` and the guard help text
- **When** a person reads them
- **Then** they list the launcher and hook files among the files the guard
  protects, and say `git checkout <rev> --`, `git restore --source` and
  readable patches are refused
- **And** the sentence "an agent that rewrites the launcher turns the
  guard off there" is replaced by what is still open: a script or
  interpreter that writes the file, a patch the guard cannot read, and, in
  `relative` mode, the CLI code inside the project (such as a
  `tools/specone` submodule), which the guard does not protect
- **And** the cloned-repository paragraph says owner steps run the
  project launcher only when it matches the one specone writes, and
  otherwise run in the plugin's CLI with a warning

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by GUARD-SELF` History
  line written by the build, with no AC text change (D0034):
  - HUMAN-ONLY-AC06: "on a file named `state.json` or `review.sarif` ...
    or on `.specone/audit-waivers.toml`" now also covers the AC01 files
    and AC02's hook rule; "git commands (`git add`, `git diff`,
    `git commit`) are allowed" stays true, but AC03's restore and patch
    forms are refused.
  - HUMAN-ONLY constraint "A git command that restores an old
    `state.json` (`git checkout`, `git restore`) is not refused": now true
    only without a revision; a restore from a revision is refused (AC03).
  - SECURITY-HARDEN-AC02: "the command names `state.json` or `review.sarif`
    ..., `.specone/audit-waivers.toml` or `.specone/config.toml`" now also
    covers the AC01 files.
  - OWNER-COMMANDS-AC02: "runs, when it loads, the project launcher
    `.specone/bin/specone` when it exists" now runs it only when it matches
    (AC04).
  - SECURITY-HARDEN-AC05: "the owner steps ... run the project's
    `.specone/bin/specone` launcher when it exists" now only when it
    matches (AC06).
- Owner decision 2026-12-27: fix AT-01 now. This supersedes the earlier
  "document only" choice for the launcher gap recorded in the OWNER-INPUT
  review.
- The guard stays best effort on command text (HUMAN-ONLY). A Python or
  other interpreter script that writes a guarded file is not caught; the
  pull request diff of these files is the control.
- `.claude/settings.json` deny rules are not write-protected here; the
  Claude Code guard runs from the plugin folder, not from the project.
- An agent's `specone init` writes the launcher init chooses for this
  project, which AC04 accepts; in `relative` mode that CLI code lives in
  the project and stays an open gap (AC06).
- Windows keeps running owner steps in the plugin CLI (no delegation), as
  today.
- No new dependency. The comparison reuses init's own launcher rendering.

## Glossary

- **Launcher:** `.specone/bin/specone` (and `specone.cmd` on Windows), the
  small script `specone init` writes that finds and runs the specone CLI.
- **Guarded file:** a proof file or a file of AC01.
- **Shared hook file:** a host's hook or settings file that also holds the
  user's own entries (`.codex/hooks.json`, `.gemini/settings.json`).

## Open questions

## Spec review

- 2026-12-27: 6 findings applied: the HUMAN-ONLY git-restore constraint added to the amend list; AC04 matches only the launcher init would write for this project now (a shipped text with a changed TARGET falls back); AC02 also refuses edits that add or change entries in the specone hook event; AC03 covers `git checkout <rev> <path>` without `--`, `--source` in any position and `git show <rev>:<path> >`; AC01 names `chmod` as new; agent-run init noted in Constraints.

## History

- 2026-12-27: Created, from the v0.34 security audit (AT-01, AT-10); owner
  choice "address all valid issues in v0.34" and "Fix AT-01".
- 2026-12-27: Review (security F9): AC01's guarded files also cover every file below `.specone/bin/`, since Python loads modules from the launcher's folder first; the refusal reason names that folder. Reads stay allowed. AC text unchanged.
