---
id: HOST-FILE-TOOLS
title: Host hooks also check file tools, and say when they are off
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/guard.py
  - plugin/cli/src/specone/init.py
  - docs/cli-json.md
  - docs/install.md
  - docs/schemas/init-1.schema.json
  - docs/security.md
tests: []
depends_on: [OWNER-INPUT, SECRET-GUARD, HUMAN-ONLY, GUARD-SELF]
last_reviewed: 2026-12-27
---

# Host hooks also check file tools, and say when they are off

## Purpose

In v0.34, `specone init` adds the specone guard hook to Codex, Copilot CLI
and Gemini CLI (OWNER-INPUT-AC06). The hook runs only before shell
commands. The v0.34 security audit (AT-03, AT-04) showed that each tool's
own file tools skip it: Codex `apply_patch`, Copilot CLI `edit`, `create`
and `view`, and Gemini CLI `write_file`, `replace` and `read_file`. So an
agent can write `state.json` or read `.env` there with no refusal. The
audit also showed the hook fails without a word: when the launcher is
missing, Codex and Gemini get exit 127, and when the launcher cannot find
the CLI it exits 2, which Codex and Gemini read as "block this call". This
spec adds the file tools each tool's docs confirm, makes a hook that
cannot run say so and never block, and fixes the docs.

## Users and scenarios

- A Gemini CLI agent calls `write_file` on `specs/features/x/state.json`;
  the hook refuses it, as the shell hook refuses `echo > state.json`.
- A Codex agent sends an `apply_patch` that updates `state.json`; it is
  refused.
- A Copilot CLI agent calls `view` on `.env`; it is refused, when Copilot's
  docs confirm the path field.
- A developer clones a project whose launcher is not in git and starts
  Codex; each shell call writes a one-line warning to stderr that the
  guard did not run, and the call goes on.

## Requirements

- When a host's docs confirm a file tool and its fields, the system shall
  hook that tool and run the guard's file checks on it.
- When the hook cannot start the guard, the system shall warn on stderr
  and let the call go on, never block it.
- When a person reads the docs, the system shall show per host which tools
  are checked and which are not guarded.

## Acceptance criteria

### HOST-FILE-TOOLS-AC01: Codex `apply_patch` is checked

- **Given** `specone init --tools codex` and `specone guard --host codex`
- **When** Codex sends `PreToolUse` for `apply_patch` (the Codex hooks docs,
  checked 2026-12-27: matchable as `apply_patch`, input in
  `tool_input.command`)
- **Then** init's hook matcher also matches `apply_patch`, and the guard
  reads each `*** Add File:`, `*** Update File:`, `*** Delete File:` and
  `*** Move to:` path in the patch as a Write or Edit of that path
- **And** a patch on a proof file or a GUARD-SELF guarded file, or naming
  a secret file, is refused with the Claude Code reasons; a patch to
  `.specone/config.toml` is refused when an added or removed line is in its
  `[secrets]` table, or when the hunk does not show which table it is in,
  and always when an added or removed line is a TOML table line (such as
  `[secrets]`); the `@@` anchor line is not used to find the table
- **And** a patch that updates `.codex/hooks.json` or `.gemini/settings.json`
  is refused with the GUARD-SELF-AC02 reason when a removed line holds
  `guard --host`, and so is a Delete File of either file while it holds
  the hook
- **And** header paths are resolved against `cwd`, as Claude Code
  `file_path` is; a patch with no file header the guard can read gives no
  output, and `docs/security.md` says so
- **And** each patch is read twice, as written and with spaces around the
  `***` header markers trimmed (such as `***  Update File: state.json`),
  and is refused when either reading is refused
- **And** a patch on `src/app.py` gives no output

### HOST-FILE-TOOLS-AC02: Gemini CLI file tools are checked

- **Given** `specone init --tools gemini` and `specone guard --host gemini`
- **When** Gemini CLI sends `BeforeTool` for `write_file`, `replace`,
  `read_file`, `glob` or `grep_search` (the Gemini CLI file-system tool
  docs, checked 2026-12-27: `file_path`; `pattern` and `path` for the
  search tools)
- **Then** init's matcher (a regular expression) matches these tools and
  `run_shell_command`, and the guard maps them to Write, Edit, Read, Glob
  and Grep with the same checks and reasons as in Claude Code
- **And** `write_file` on `state.json`, `replace` on `review.sarif` and
  `read_file` on `.env` are refused; `read_file` on `README.md` gives no
  output
- **And** `replace` with `allow_multiple` true or `expected_replacements`
  other than 1 is checked as an Edit with `replace_all`; `grep_search`
  `include` or `include_pattern` is checked as the Grep `glob`; `glob` and
  `grep_search` use `dir_path` when `path` is missing (the docs pages
  disagree on the name)
- **And** `read_many_files` is not hooked (its fields are not in the docs
  checked) and the docs list it as not guarded

### HOST-FILE-TOOLS-AC03: Copilot CLI file tools are checked where the docs confirm them

- **Given** `specone init --tools copilot` and `specone guard --host copilot`
- **When** Copilot CLI sends `preToolUse` for `edit`, `create` or `view`
  (tool names in GitHub's hooks configuration reference, checked
  2026-12-27; that page does not name their path field)
- **Then** before writing code the build re-reads GitHub's docs and records
  in the spec's History which of the three have a documented path field
- **And** for each tool with a documented field, init's matcher matches it,
  the guard maps it to Edit, Write or Read, and a test shows `view` on
  `.env` and `create` on `state.json` refused and `view` on `README.md`
  with no output
- **And** each tool without a documented field gets no matcher, and a test
  checks the docs list it as not guarded
- **And** the `PreToolUse` (VS Code) form, which the same GitHub page says
  maps tools to Claude names with `tool_input`, gets the Claude Code
  checks for `Read`, `Write` and `Edit`; a test refuses `Read` on `.env`

### HOST-FILE-TOOLS-AC04: A hook that cannot run warns and never blocks

- **Given** the hook command init writes for each host
- **When** the launcher is missing, cannot start, or exits non-zero (such
  as the launcher's exit 2 when it cannot find the CLI)
- **Then** the hook command prints one line on stderr, "specone guard did
  not run (.specone/bin/specone missing or failed); this call was not
  checked. Run `specone init`.", and exits 0 with no decision
- **And** the guard's own refusals still reach the host as today
- **And** a test runs each host's hook command with no launcher and with a
  launcher that exits 2, and checks exit 0 and that stderr line

### HOST-FILE-TOOLS-AC05: init says when the hook needs a launcher that is not in git

- **Given** `specone init --tools codex`, `copilot` or `gemini` in a project
  whose launcher is in `absolute` or `plugin` mode (init's printed `git add`
  line leaves the launcher out)
- **When** init writes or keeps a host hook
- **Then** its report and `--json` `warnings` hold one `guard_hook_local`
  warning: the hook works only where `specone init` ran; on other clones
  it is off, with AC04's warning, until init runs there

### HOST-FILE-TOOLS-AC06: The docs say what each host checks

- **Given** `docs/install.md`, `docs/security.md` and `docs/cli-json.md`
- **When** a person reads them
- **Then** they list, per host, the tools the hook checks and the tools that
  are not guarded (such as Codex `write_stdin`, Gemini `read_many_files`,
  Copilot `powershell` and any Copilot tool not confirmed)
- **And** they say each host's hook fails open: a missing launcher, a hook
  error, or a host timeout lets the call go on (Copilot CLI's docs say
  timeouts always fail open)
- **And** `docs/cli-json.md` names for `--host copilot` exactly the tools
  the guard maps, so it no longer says `powershell`

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by HOST-FILE-TOOLS`
  History line written by the build, with no AC text change (D0034):
  - OWNER-INPUT-AC06: "adds one specone hook that runs `<launcher> guard
    --host <tool>` before shell commands", "Codex ... matcher `Bash`" and
    "Gemini CLI ... matcher `run_shell_command`" now also cover the file
    tools of AC01 to AC03; "for Codex match `Bash`" now matches
    `apply_patch` too. The hook command now ends with AC04's fallback.
    When a host's hook file already holds an older specone hook entry,
    init replaces that entry in place (its report action is `update`), so
    a re-run gives existing projects the new matcher and fallback.
  - OWNER-INPUT-AC07: "Describe shell coverage only for active hooks" now
    also describes file-tool coverage per host (AC06).
- Not in scope: Copilot `powershell` (the hook entry has only a `bash`
  command, so Windows PowerShell calls never reach it), Codex
  `write_stdin`, Gemini `read_many_files`, and MCP or extension tools on
  any host; the docs list them as not guarded (AC06). Windows hook
  commands keep today's form.
- AC04 promises the line is written to stderr; whether each host shows a
  hook's stderr on exit 0 is up to the host.
- Each host part follows its docs at build time (CLAUDE.md rule 8); a
  field the build cannot confirm is not hooked and is listed as not
  guarded. No live host run is claimed unless `make tool-live` ran it.
- Changing a hook definition makes Codex ask for trust again (its docs);
  the docs say so, as OWNER-INPUT-AC07 already describes.
- Each file-tool call adds one hook run, about 80 ms (docs/security.md
  Performance).
- Fail-open stays on purpose: a hook that blocks every call in a fresh
  clone would stop work. The pull request diff is the control.
- The extra checks in AC01 and AC02 (table lines, the second patch
  reading, Gemini's `replace` and `grep_search` fields, `dir_path`) only
  refuse more; they close review findings F6, F8, F10, F12 and F13, ways
  around the `[secrets]` and secret-file checks.
- No new dependency.

## Glossary

- **File tool:** a host's own tool that reads, writes or searches files
  without a shell, such as Gemini CLI `write_file`.
- **Fail open:** when the hook cannot decide, the call goes on.

## Open questions

- [x] AC05: add the `absolute`-mode launcher to `git add`, or keep it out
  and warn? Owner answer 2026-12-27: keep it out of git and warn (AC05 as
  written); that launcher holds this machine's absolute CLI path.

## Spec review

- 2026-12-27: Findings applied: AC01 covers patches to shared hook files, header path resolution and unreadable patches; AC03 records which Copilot tools have a documented path field and tests both outcomes; Copilot `powershell` moved to not guarded; Not in scope line; AC04 promises stderr only. Owner answered the AC05 question. Minor left: Glossary terms, long Purpose sentences.

## History

- 2026-12-27: Created, from the v0.34 security audit (AT-03, AT-04); owner
  choice "address all valid issues in v0.34".
- 2026-12-27: Build re-read GitHub's hooks configuration reference and "Using hooks with Copilot CLI" (AC03): they list `edit`, `create` and `view` but document no argument or path field for any of them, so none is hooked and the docs list all three as not guarded. The PascalCase `PreToolUse` form maps `view`, `create` and `edit` to `Read`, `Write` and `Edit` with `tool_input`; the guard checks those.
- 2026-12-27: Amended by HOST-FILE-TOOLS: HOST-FILE-TOOLS-AC01, HOST-FILE-TOOLS-AC02 amended: Owner answer 2026-12-27 to the spec-sync question: change the spec. AC01 and AC02 now name the 6 tested behaviors (TOML table lines always refused in .specone/config.toml patches, each apply_patch read twice incl. spaced headers, Gemini replace allow_multiple/expected_replacements, grep_search include/include_pattern, dir_path fallback); Constraints name init's in-place update of an older specone hook entry (action update).
- 2026-12-27: Done (full lane); change note changes/2026-12-27-host-file-tools.md.
- 2026-12-28: Record fix by MINOR-CLEANUP (review F16): the build also amended E2E-FIXES-AC03 (a re-run that keeps a host guard hook with a launcher not in git also prints the one `guard_hook_local` warning line, HOST-FILE-TOOLS-AC05), which Constraints "Amends these approved ACs" does not list; see the E2E-FIXES History. AC text unchanged.
