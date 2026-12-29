---
id: GUARD-SELF
title: The guard protects its own launcher and hook files
status: active
owner: akmamun
app: cli
code: [docs/cli-json.md, docs/schemas/init-1.schema.json, docs/security.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/guard.py, plugin/cli/src/specone/init.py, plugin/cli/src/specone/owner.py, CHANGELOG.md, plugin/cli/src/specone/secrets.py]
tests: []
depends_on: [HUMAN-ONLY, SECURITY-HARDEN, OWNER-COMMANDS, OWNER-INPUT, GUARD-GAPS-TWO]
last_reviewed: 2026-12-29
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
- If an agent's write would make a shared hook file too large to read or
  hide the specone hook text, then the system shall refuse it.
- When an owner step runs the project launcher, the system shall run the
  same text it checked.
- When an agent removes, moves or overwrites a folder that holds a shared
  hook file with the specone hook, the system shall refuse it.
- When `specone init` finds a launcher an older specone wrote for the same
  CLI, the system shall rewrite it; when it finds any other launcher that
  differs from the one it writes now, the system shall leave it and warn.

## Acceptance criteria

### GUARD-SELF-AC01: Agents cannot write the launcher or the specone hook file

- **Given** the guard, in Claude Code and with `--host codex|copilot|gemini`
- **When** an agent writes `.specone/bin/specone`, `.specone/bin/specone.cmd`
  or `.github/hooks/specone.json` (any letter case): with Edit, Write,
  MultiEdit or NotebookEdit, or with a shell or PowerShell write form the
  guard already refuses on proof files (HUMAN-ONLY-AC06,
  GUARD-GAPS-TWO-AC03, SECURITY-HARDEN-AC02), such as `rm` and `mv`, and
  also `chmod` (new, for these files only); the same holds for any file
  at any depth below `.specone/bin/` (Python loads modules from the
  launcher's folder first) and for a glob that matches such a file
- **And** a shell or PowerShell write form (such as `rm`, `mv`, `cp -r`,
  `ln`) whose target or move source is a folder that holds such a file, or
  a glob that matches one (`.specone`, `.github/hooks`, `.github`, `.`), is
  refused the same way; a test shows `mv .specone .x` and `rm -rf .specone`
  are refused
- **And** when `cp`, `mv`, `ln`, `install` or `git mv` puts named files or
  folders into a folder, only the paths it makes there count as its target
  (`cp a.json .` writes `./a.json`), so an ordinary copy is allowed. It stays
  refused when such a path is a guarded file or a folder that holds one; when
  a source is `.` or `..`, or ends in `/`, `/.` or `/..`; and when a source
  holds a variable, a command or a glob that can match such a name. A test
  shows `cp a.json .`, `mv src/a.py .`, `cp -r ../x .` and `cp *.json .` are
  allowed, and `cp -r payload/. .`, `cp -r payload/ .`,
  `cp -r payload/.specone .`, `cp -r payload/* .`, `cp "$F" .` and
  `cp -r -t .github x/hooks` are refused
- **Then** the guard refuses it with a reason saying only `specone init`
  writes this file (naming the `.specone/bin/` folder rule), and the owner
  may run `specone init` to rewrite it
- **And** a shell or PowerShell command over `MAX_COMMAND` (64,000)
  characters is not split: it is refused when its text, in any letter case
  and with `\` read as `/`, holds `.specone`, `specone.json`,
  `.codex/hooks.json`, `.gemini/settings.json` or a proof-file name,
  whatever the command does (also a read, and also when a shared hook file
  lacks the specone hook)
- **And** reading these files (Read, `cat`) and `git add`, `git diff` and
  `git commit` stay allowed, except in a command over `MAX_COMMAND`
  characters, which the rule above refuses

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
- **And** removing only the user's own entries from that hook event is
  allowed; an Edit or MultiEdit whose old text is not in the file, or a
  result that is not JSON, counts as a change and is refused
- **And** a shared hook file counts as holding the specone hook, so every
  change to it is refused, when it is over `MAX_HOOK_FILE` (8 MiB) and its
  bytes hold `guard --host`, or when it cannot be read or parsed and its
  text holds `guard --host` and `specone`
- **And** an Edit, MultiEdit or Write to a file that holds the specone hook
  is refused when its result would be over `MAX_HOOK_FILE` bytes in UTF-8,
  or when its result still holds the specone hook entry but no longer
  holds the plain texts `guard --host` and `specone` (for example written
  with JSON `\u` escapes),
  so a later change cannot pass as a change to a file without the hook
  (review F18); a test pads a file past 8 MiB and one escapes the command,
  and both are refused
- **And** a shell or PowerShell write form (such as `rm`, `mv`, `cp -r`,
  `ln`, `git rm`, `git mv`) is refused with the reason above when its
  target or move source is a folder with a shared hook file below it, or a
  glob that matches such a folder (`.codex`, `.gemini`, `.`). This applies
  only when that file exists and holds the specone hook, by the rules
  above (over `MAX_HOOK_FILE`, or unreadable or unparseable, with the hook
  text). The folder may be named in any letter case, with `./`, a trailing
  `/`, or `\` read as `/`. A test shows `rm -rf .gemini`, `mv .codex x`
  and `rm -rf ./.Gemini/` are refused, and `rm -rf .gemini` is allowed when
  the file lacks the specone hook (review F21). `chmod` on such a folder
  is a known gap, as F28 (Constraints). The rule of AC01 for a copy or move
  into a folder holds here too: with a `.codex/hooks.json` that holds the
  specone hook, `cp a.json .` is allowed and `cp -r payload/.codex .` and
  `cp hooks.json .codex/` are refused
- **And** otherwise a file without the specone hook is not checked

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
- **And** the step reads the launcher's bytes once, compares that text,
  and runs that same text, never the file again: this CLI's Python, with
  `-I` (no current folder or user site on the module path), runs the
  compared text with `__file__` set to the launcher's path, the owner
  words on stdin as today (review F14); a test replaces the launcher with
  one that writes a marker right after the comparison and shows the marker
  is never written and the approval is recorded
- **And** the processes the launcher starts also run without the current
  folder on the module path: the step sets `PYTHONSAFEPATH=1` in their
  environment (no launcher template change); a test in `module` mode with
  a `specone/` package at the project root that writes a marker shows the
  marker is never written and the approval is recorded, and the delegated
  step still works in `relative`, `plugin`, `absolute` and `module` mode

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

### GUARD-SELF-AC07: init rewrites a launcher an older specone wrote

- **Given** a project with `.specone/bin/specone`, for example after a
  specone upgrade, when the launcher's text no longer equals the one
  `specone init` writes now
- **When** `specone init` runs
- **Then** init rewrites the launcher (mode 0755, reported as updated; with
  `--dry-run` listed as updated and not written) when its MODE and TARGET
  equal the ones init chooses now and its text equals a launcher specone
  shipped: the text with the JSON value on its `MODE = ` line and on its
  `TARGET = ` line put back as `{{MODE}}` and `{{TARGET}}`, and the version
  between `@v` and `#subdirectory` (every place) put back as
  `{{VERSION}}`, has the
  SHA-256 of a `launcher.tmpl` text in specone's history (v0.1.0 to now,
  kept as a list in the CLI)
- **And** after the rewrite, `specone owner approve` run by the same CLI in
  the same environment runs the launcher with no warning (AC04)
- **And** any other launcher that differs from the one init writes now
  (edited by hand, or written for another MODE or TARGET) is left
  unchanged, unless an existing rule rewrites it (a broken launcher, or a
  specone-written absolute launcher when specone is inside the project,
  CLI-INIT-AC05), and init warns `launcher_kept` with the file and the
  message that owner steps run without it until it matches; a launcher
  init cannot read, or one without a `MODE = ` or `TARGET = ` line, is
  kept the same way; `--dry-run` lists the warning the same way
- **And** a test renders each `launcher.tmpl` in the list (kept as test
  fixtures) with an older version and shows each normalizes to its listed
  SHA-256 and is rewritten; a test with one
  edited line shows the file unchanged and the warning; a test checks the
  list holds the current template's SHA-256
- **And** `.specone/bin/specone.cmd` keeps today's rule, and
  `docs/cli-json.md` lists the `launcher_kept` warning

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
  - CLI-INIT-AC03: "the only files ever rewritten are a broken launcher or
    a specone-written absolute launcher (CLI-INIT-AC05)" now also allows a
    launcher an older specone shipped for the same MODE and TARGET (AC07).
  - CLI-INIT-AC05: "an existing launcher whose target no longer exists is
    rewritten and reported as updated; and an existing launcher that
    specone wrote with an absolute path is rewritten to the relative form
    when specone is inside the project, and reported as updated" now also
    rewrites AC07's older launcher, and a kept launcher that differs warns
    `launcher_kept` (AC07).
- Owner decision 2026-12-27: fix AT-01 now. This supersedes the earlier
  "document only" choice for the launcher gap recorded in the OWNER-INPUT
  review.
- The guard stays best effort on command text (HUMAN-ONLY). A Python or
  other interpreter script that writes a guarded file is not caught; the
  pull request diff of these files is the control.
- Known gaps (owner decision 2026-12-28, review F27, F28), listed in
  `docs/security.md` Known gaps: patch text piped to `git apply` or
  `patch` from `echo` or `printf` is not read (AC03 reads heredocs,
  here-strings and named patch files), nor patch text on stdin from any
  other pipe; `chmod` on a shared hook file or its folder is allowed
  (AC01's `chmod` rule is for the AC01 files only), so `chmod 000` can
  stop the host from loading the hook.
- Known gaps (owner decision 2026-12-28, verify spec sync), listed in
  `docs/security.md`: `chmod` on a folder that holds an AC01 file (such as
  `.specone` or `.github/hooks`) is allowed; `chmod` on the AC01 files
  themselves and on `.specone/bin/` is refused. A two-step rollback
  (`git reset <rev> -- <file>`, then `git checkout -- <file>`) is not
  caught (AC03 covers only a restore with a revision and patches).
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
- 2026-12-28 (amend): 6 findings applied to the AC02 folder clause: its own existence test (AC01 unchanged), the fail-closed hook rules apply inside a folder, letter case and path forms, `git rm` and `git mv` refused, `chmod` on the folder a known gap, the reason named; Known gaps cover any stdin pipe.
- 2026-12-27 (amend): 10 findings applied: owner-step child processes run with `PYTHONSAFEPATH=1` (module mode); AC01 also refuses writes to a folder that holds a guarded file (`mv .specone`, `rm -rf .specone`); the over-size rule matches `.specone` and the shared hook names and overrides the read clause; F18 rule also needs plain `specone` and measures UTF-8 bytes; AC07 tests every listed template, covers unreadable launchers and `--dry-run`, and scopes the no-warning claim to the same environment.

## History

- 2026-12-27: Created, from the v0.34 security audit (AT-01, AT-10); owner
  choice "address all valid issues in v0.34" and "Fix AT-01".
- 2026-12-27: Review (security F9): AC01's guarded files also cover every file below `.specone/bin/`, since Python loads modules from the launcher's folder first; the refusal reason names that folder. Reads stay allowed. AC text unchanged.
- 2026-12-27: GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC04, GUARD-SELF-AC07 amended: Owner answer 2026-12-27: fix F18 (writes that push a shared hook file past MAX_HOOK_FILE or hide the hook text are refused, AC02), the upgrade bug (init rewrites a launcher an older specone shipped for the same MODE and TARGET, else warns launcher_kept; new AC07, amends CLI-INIT-AC03 and AC05), and F14 (the owner step runs the launcher text it compared, with -I and PYTHONSAFEPATH, AC04). AC01 and AC02 also name the fail-closed rules the code has (.specone/bin folder rule, over-size commands, over-size or unparseable hook files) and parent-folder writes.
- 2026-12-28: GUARD-SELF-AC02 amended: Owner answer 2026-12-28: AC02 also refuses removing, moving or overwriting a folder that holds a shared hook file with the specone hook (review F21), when the file exists below it; F27 (piped patch text) and F28 (chmod on a shared hook file) are known gaps, recorded in Constraints and docs/security.md. One more fix round also covers F26 (a value flag before -t).
- 2026-12-28: Verify spec sync, owner decision: Constraints list two more known gaps already in docs/security.md (chmod on a folder that holds an AC01 file; the two-step git reset then git checkout rollback). No AC changed.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-guard-self.md.
- 2026-12-28: Amended by MINOR-CLEANUP: GUARD-SELF-AC07: a launcher that is itself a symlink is not rewritten; init skips it with an `init_path_link` warning (MINOR-CLEANUP-AC06). AC text unchanged.
- 2026-12-28: Amended by GUARD-GAPS-THREE: GUARD-SELF-AC03: a restore path from a revision that starts with `:` (git pathspec magic, such as `:/` or `:(top)specs`), or any restore path with `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` set, is refused with the proof-file reason, whatever it selects (fail closed). AC text unchanged.
- 2026-12-29: Amended by GUARD-PROSE-AC07: GUARD-SELF-AC01, GUARD-SELF-AC02: the write forms also include `touch` on one of these files; the folder clauses do not apply to `touch`, except on `.specone/bin/` itself. AC text unchanged.
- 2026-12-29: Amended by AUDIT-FIXES-AC05: GUARD-SELF-AC07: the list of shipped launchers grows by the launcher that loads no module from its own folder. AC text unchanged.
- 2026-12-29: GUARD-SELF-AC01, GUARD-SELF-AC02 amended: AC01, AC02: a plain copy or move into a folder counts by the paths it makes there, so cp x . is allowed again (false refusal found before the v0.34 release)
- 2026-12-29: Amended by GUARD-CLOSE: GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03: the mode tools `chown`, `chgrp`, `setfacl`, `chflags` and `chattr` count like `chmod`; the write forms also include the output options and arguments of GUARD-CLOSE-AC02 (the folder clauses do not apply to them, except on `.specone/bin/` itself); a rollback with `--pathspec-from-file` is refused; and patches are also read from the folders the call names, with the headers `rename to`, `copy to` and `Index:` and quoted names. AC text unchanged.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-guard-self.md.
