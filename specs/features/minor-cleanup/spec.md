---
id: MINOR-CLEANUP
title: Close open minor review findings from v0.34 and earlier
status: active
owner: akmamun
app: cli
code: [README.md, docs/cli-json.md, docs/index.md, docs/schemas/init-1.schema.json, docs/security.md, evals/agent/runner.py, plugin/cli/src/specone/guard.py, plugin/cli/src/specone/init.py, plugin/cli/src/specone/map.py, plugin/cli/src/specone/owner.py, plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/templates/skills/specone-spec/reopen.md, plugin/skills/spec/reopen.md, review/src/specone_review/checks.py, review/src/specone_review/prompts.py, review/src/specone_review/run.py, review/src/specone_review/secrets.py, review/src/specone_review/summary.py, scripts/tool_live.py]
tests: []
depends_on: [GUARD-SHELL, SECRET-MASK, OWNER-INPUT, HUMAN-ONLY, SHARED-TREE]
last_reviewed: 2026-12-28
---

# Close open minor review findings from v0.34 and earlier

## Purpose

Several specs reached `done` in v0.34 and earlier with minor or nit review
findings still open. Each one was checked again in the current code. This
spec closes the ones that are still real:

- two guard gaps: a PowerShell word that hides code as a comment, and init
  writing through a file link;
- two strict guard rules that no AC names yet;
- a review blind spot after a private key line with no end line;
- a `map --fill` slip when specs live at the project root;
- owner refusals in Codex and Copilot CLI that skip the `!` form;
- small doc and skill fixes, a live-check git step that trusts the caller's
  git settings, and two
  knowledge file slips (a file over its token budget, a stale citation).

Findings that are fixed, closed by a later AC, or accepted by the owner
stay out (Constraints).

## Users and scenarios

- An owner reads a refusal from the guard in Codex or Copilot CLI and wants
  the exact line to type.
- An agent runs a command the guard must read; a crafted word must not hide
  code from it.
- `specone init` runs in a project where a planned file is a link.
- The review Action reviews a pull request whose diff has a private key
  BEGIN line with no END line.
- A project keeps its specs at the root (`specs_dir = "."`) and runs
  `specone map --fill`.
- A maintainer runs the Codex live check from inside a git hook or with
  `GIT_DIR` set.

## Requirements

- When a PowerShell word is a lone `=` followed by `#` and no `$name` comes
  right before it, the system shall read the text after it as code.
- When `specone init` would write a planned file whose last path part is a
  link, the system shall not write through the link.
- When the review Action masks the rest of a text after a private key line
  with no end line, the system shall say so in the review summary.
- When `specs_dir` is the project root and `specone map --fill` runs, the
  system shall leave out other specs' `state.json` and `metrics.json`.
- When `specone guard --host codex|copilot` refuses `--force` or a `gh`
  approval, the system shall name the `! ` form the owner types.

## Acceptance criteria

### MINOR-CLEANUP-AC01: The guard's two strict readings are written down

- **Given** the guard on any OS and `docs/security.md` "What the hook does
  not stop"
- **When** a Bash or PowerShell call has a word that ends in a code name
  (GUARD-SHELL Glossary), or a wrapper option is followed by more words
- **Then** the code-name exemption of GUARD-SHELL-AC06 does not apply when
  a file named by the whole word, or by its part after `=`, exists from the
  call's working folder (fail closed). For example, with a file named
  `uses process.env`, `cat 'uses process.env'` is refused with the
  secret-file reason. Without that file it is allowed.
- **And** after a wrapper (GUARD-SHELL-AC01), any shell word (`sh`, `bash`,
  `zsh`, `dash`, `ksh`) right after an option word is read as a shell, also
  after the wrapped program's own words (fail closed). For example,
  `echo 'specone approve X' | sudo -E foo -x bash` is refused with the
  human-only reason.
- **And** `docs/security.md` "What the hook does not stop" names both
  readings in one sentence each, and says they can refuse a harmless call
  on purpose

### MINOR-CLEANUP-AC02: A lone `=#` in PowerShell argument mode is not a comment

- **Given** a PowerShell tool call (GUARD-SHELL-AC03)
- **When** a `#` comes right after a word that is only `=`
- **Then** the `#` starts a comment only when the word before that `=` is a
  `$name` variable (an assignment, such as `$x =# note`); in every other
  case the text after it is read as code (fail closed); a `$name` is `$`
  followed by letters, digits, `_` or `:` (such as `$env:X`), and any other
  form, such as `${x} =#`, is read as code
- **And** `Write-Output =# x; iex ('spec'+'one approve X')` is refused with
  the human-only reason, as the same call without `=#` is
- **And** `$x =# note` and `$x=# note` stay comments, and `--opt=#x` stays
  one word, as today (GUARD-SHELL review F40)

### MINOR-CLEANUP-AC03: The README proof bullet links its limit

- **Given** `README.md` and `docs/index.md`
- **When** a person reads the `## Why spec-driven` bullet about tests seen
  failing, then passing, and the `docs/index.md` sentence that the CLI, not
  the AI, checks each acceptance criterion
- **Then** each links `docs/concepts.md#red-and-green-runs`, which says
  the review and the owner judge whether a test really checks its AC; the
  README bullet still holds "seen failing, then passing" and the
  `docs/index.md` sentence still holds "not the AI"
- **And** the README stays within DOCS-SITE-TIDY-AC05's 1,200 words and
  keeps `## Why spec-driven` as SMOKE-DOCS-AC04 and DOCS-SITE-TIDY-AC04
  describe it (at most 5 bullets)

### MINOR-CLEANUP-AC04: The review summary names a hunk cut by an open key line

- **Given** the review Action and a diff hunk, or a file text it sends to
  the model, that holds a `-----BEGIN ... PRIVATE KEY-----` line with no end
  line
- **When** the Action builds the model request
- **Then** the text after that line is still masked as SECRET-MASK-AC01
  says (fail closed: nothing after it reaches the model)
- **And** the review summary has one note per such file:
  ``Partly reviewed: `<path>`: text after a private key line with no end
  line was masked.``
- **And** when the model request is sent but fails or times out, the
  summary still has the note for each such file, next to the failure
  message
- **And** a diff with a full key block (BEGIN and END lines), or with no
  key line, adds no such note, and a run that sends no model request (no
  API key) adds none either

### MINOR-CLEANUP-AC05: Both mask copies use the same pass table

- **Given** `mask_secret_values` in `plugin/cli/src/specone/secrets.py` and
  its copy in `review/src/specone_review/secrets.py`
- **When** a test reads both modules
- **Then** both run their masking passes, after the environment values,
  from a module-level `_MASK_PASSES` table, and the test checks that both
  tables hold the same patterns (by pattern text and flags) in the same
  order
- **And** every masking result stays the same, and the test that compares
  both copies' outputs passes

### MINOR-CLEANUP-AC06: init never writes through a file link

- **Given** a project where a file that `specone init` plans to create or
  update (other than `AGENTS.md` and `CLAUDE.md`, which have their own
  checks), the launcher `.specone/bin/specone` included, is a symlink: to a
  file inside or outside the project, or to nothing
- **When** `specone init` runs, with or without `--dry-run`
- **Then** init writes nothing through the link (fail closed): the file is
  skipped with exactly one warning that names it, the link and its target
  are unchanged, and init still exits 0; with `--dry-run` the same warning
  is shown and nothing is written
- **And** the warning is `init_path_outside` (SECRET-MASK-AC04, as today)
  when the link's target is outside the project, and `init_path_link` when
  the target is inside the project or the link leads to nothing inside it
- **And** a planned file that becomes a link after the plan, before the
  write, is opened without following it, so init stops with exit 1 and
  `cannot write <path>` and the target is unchanged
- **And** a link in a folder above the file, inside the project, is still
  followed as today (SECRET-MASK-AC04 covers links that lead outside)
- **And** a test also puts a regular file where `.gemini` and
  `.github/hooks` should be folders and checks the `guard_hook_not_added`
  warning of OWNER-INPUT-AC06 for each

### MINOR-CLEANUP-AC07: `map --fill` leaves out other specs' records at a root specs folder

- **Given** a project with `specs_dir = "."` and specs A and B, each a
  folder with a `spec.md` right below the root
- **When** A's branch changes B's `state.json` or `metrics.json` and
  `specone map --fill A --json` runs
- **Then** neither file is added to A's `code` or `tests`
- **And** other changed files are added as today, and A's own folder stays
  left out
- **And** with `specs_dir = "specs/features"`, the result is the same as
  today

### MINOR-CLEANUP-AC08: The reopen skill puts the special hand-overs first

- **Given** `plugin/skills/spec/reopen.md` and its copy
  `plugin/cli/src/specone/templates/skills/specone-spec/reopen.md`
- **When** an agent reads step 3, "Reopen for a change"
- **Then** the spec-sync "change the spec" bullet and the review "fix it
  and name it" bullet come before the general `approved` to `verifying`,
  or `done`, bullet
- **And** the text of each bullet is unchanged, and the copy differs from
  the plugin file only where it does today (the skill name in its heading)

### MINOR-CLEANUP-AC09: Host refusals for `--force` and `gh` name the `!` form

- **Given** `specone guard --host codex` or `--host copilot`
- **When** it refuses a command with `--force`, or a `gh` pull request
  approval (`gh pr review --approve` or a `gh api` approval)
- **Then** the reason asks the owner to type `! <command>` in the prompt,
  with the terminal form in brackets, as for `approve`
  (OWNER-INPUT-AC06), where `<command>` is the refused command as typed
- **And** `--host gemini` says to run the command in a terminal, and with
  no `--host` the reason is the same as today
- **And** a command longer than 500 characters (shown cut, as today) or one
  with a line break gets only the terminal form, never a cut or broken
  `! ` line

### MINOR-CLEANUP-AC10: The live check's git runs only in its temp project

- **Given** every git call the live check makes on its temp projects:
  `_git` and `_git_out` in `evals/agent/runner.py` and the
  `git status --porcelain` in `scripts/tool_live.py` (`_clean`)
- **When** the caller's environment has `GIT_*` variables, such as
  `GIT_DIR`, `GIT_WORK_TREE` or `GIT_INDEX_FILE` (as inside a git hook)
- **Then** each runs git without any of them, other than the four identity
  variables `_git` sets itself (fail closed)
- **And** a test with `GIT_DIR` pointing at another repository runs
  `_git(temp, "init")` in a temp folder and checks that the other
  repository is unchanged and the temp folder has its own `.git`; after a
  commit there, `_git_out(temp, "rev-parse", "HEAD")` returns the temp
  repository's commit, not the other repository's

### MINOR-CLEANUP-AC12: The CLI knowledge files pass their own checks

- **Given** `.specone/knowledge/apps/cli/architecture.md` (1,502 tokens
  on 2026-12-28) and `.specone/knowledge/apps/cli/patterns.md`, whose
  "How owner-only commands run" entry cites
  `plugin/cli/src/specone/owner.py:379`
- **When** `specone context MINOR-CLEANUP --json` and `specone validate`
  run
- **Then** the context result has no `file_over_budget` warning for
  `architecture.md`: the file is at most `[knowledge] file_token_budget`
  (1,500) tokens, and it keeps every section heading it has today
- **And** `specone validate` reports no `knowledge_source_moved` warning
  for `patterns.md`: the entry cites the `owner.py` line that holds the
  launcher text check, and its text is otherwise unchanged

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by MINOR-CLEANUP` History
  line written now, with no AC text change (D0034):
  - GUARD-SHELL-AC06: "a word matched only by the `*.env` pattern ... is
    not a secret file when ... no file of that name exists from the call's
    working folder": the exemption also does not apply when a file named by
    the whole word or its part after `=` exists (AC01; the code already
    does this).
  - GUARD-SHELL-AC01: "(also after a wrapper the guard already reads, such
    as `env`, `exec`, `sudo` or `nohup`)": a shell word right after any
    option word that follows a wrapper is read as a shell, also after the
    wrapped program's words (AC01; the code already does this).
  - HUMAN-ONLY-AC01: "or for `--force` and a `gh` approval to run the
    command as typed themselves in a terminal": with `--host codex` or
    `--host copilot`, the reason names the `! ` form first and the terminal
    form in brackets (AC09).
  - SECRET-MASK-AC04: "any other planned file whose real parent folder is
    outside the project, or which is itself a symlink to a target outside
    the project, is skipped with an `init_path_outside` warning": a planned
    file that is a symlink to a target inside the project is now skipped
    too, with `init_path_link` (AC06).
  - CLI-INIT-AC05: "an existing launcher whose target no longer exists is
    rewritten and reported as updated", and GUARD-SELF-AC07: "init rewrites
    the launcher ... when its MODE and TARGET equal the ones init chooses
    now": a launcher that is itself a symlink is not rewritten; it is
    skipped with `init_path_link` (AC06).
- Record fixes written with this draft (no AC, no code): a HOST-FILE-TOOLS
  History line names E2E-FIXES-AC03 as also amended (review F16), and an
  OWNER-INPUT History line names the in-place update of an older specone
  hook entry, action `update` (HOST-FILE-TOOLS review F17).
- Not in scope, checked 2026-12-28 in the current code:
  - HOST-FILE-TOOLS F15 (`_has_guard_hook` unused): fixed; `guard.py` now
    calls it.
  - CODEX-AGENTS F6 (hook folder rule not in an AC): closed by the
    OWNER-INPUT-AC06 And line on a hook folder that is a symlink or not a
    real folder.
  - GUARD-SELF F16 (a planted `.gitmodules` changes which launcher counts
    as expected): accepted gap in GUARD-SELF Constraints (`relative`-mode CLI
    code in the project stays open). A fail-closed fix (owner steps never
    run a `relative` launcher) would stop delegation for every project with
    specone as a submodule, so it is not cheap.
  - GUARD-SELF F27 and F28 (patch text piped to `git apply` or `patch`;
    `chmod` on a shared hook file): owner-accepted known gaps. Cheap
    fail-closed fixes exist (refuse `git apply`, `git am` or `patch` that
    read a patch from a pipe; extend AC01's `chmod` rule to the shared hook
    files), but the first also refuses `git diff | git apply`; both stay
    out unless the owner asks.
  - GUARD-SHELL F27 and F28: fixed during the GUARD-SHELL build.
- AC01 changes no guard code: both readings are already in the code; only
  the docs and tests are new. AC01 and AC02 change only how the guard reads
  text; the guard stays best
  effort on command text (HUMAN-ONLY).
- AC03 rewords the two sentences only; no other README section moves.
- AC04 adds a note only; the mask and the model request stay as
  SECRET-MASK-AC01 says.
- AC05 is a source change with no behavior change; the CLI copy moves to a
  table like the Action's.
- AC06 on Windows, where Python has no no-follow open: init checks that
  the file is not a link right before it opens it; the plan-time check is
  the main control there, and the race test runs on macOS and Linux only.
- AC06's new warning code is added to `docs/cli-json.md` and
  `docs/schemas/init-1.schema.json`.
- AC07 changes only which files `map --fill` leaves out; SHARED-TREE-AC03
  stays out of scope for `specs_dir = "."` (its Constraints). With
  `specs_dir = "."`, other specs' `review.sarif`, `pr.md` and change notes
  are still added as today; only `state.json` and `metrics.json` are left
  out.
- AC12 shortens wording only; no knowledge fact is dropped, and the
  budget and the citation check stay as they are.
- No new dependency, command or flag.
- Tests: 1-2 per Then/And clause; no repeated cases.

## Glossary

- **Fail closed:** when the guard or init cannot be sure, it takes the safe
  side: it refuses or reads more, or it writes nothing.
- **Open key line:** a `-----BEGIN ... PRIVATE KEY-----` line with no
  matching end line after it.
- **`!` form:** a line starting with `! ` that Codex CLI and Copilot CLI
  run as a shell command the owner typed.
- **Code name:** `process.env`, `import.meta.env`, `Deno.env` or `Bun.env`
  (GUARD-SHELL Glossary).
- **Hunk:** one changed block in a diff.
- **Launcher:** the `.specone/bin/specone` script init writes to run the
  CLI.
- **Wrapper:** a command that runs another command, such as `env`, `sudo`,
  `nohup` or `exec`.

## Open questions

## Spec review

- 2026-12-28: 9 findings applied (inline review, no subagent available): AC01's untestable "code does not change" moved to Constraints; AC02 defines `$name` and reads other forms as code; AC03 pins the kept phrases; AC04 adds no note without a model request; AC06 names the launcher, dangling links and `--dry-run`, and CLI-INIT-AC05 and GUARD-SELF-AC07 join the amend list; AC08 allows today's heading difference; AC09 covers multi-line commands; AC11 allows the History lines; Purpose split and "wrapper" added to the Glossary.

- 2026-12-28: fresh spec-reviewer pass, 8 findings applied: AC06 keeps
  `init_path_outside` for links that lead outside (one warning per file);
  the "Record files" Glossary entry, which clashed with SHARED-TREE's, is
  dropped; AC10 covers `_git_out` and `tool_live.py`'s `git status`; AC04
  keeps the note when the model request fails; AC06's Windows race check
  is in Constraints; AC07's kept files are stated; Glossary terms added;
  AC01's long sentences split.

## History

- 2026-12-28: Created, from the open minor and nit findings of v0.34 and
  earlier specs (GUARD-SELF, GUARD-SHELL, DOCS-SITE-TIDY, HOST-FILE-TOOLS,
  SECRET-MASK, SHARED-TREE, SYNC-AMEND, OWNER-INPUT, CODEX-AGENTS) and the
  missing `tests:` entries named in the LOOP-SPEED, GUARD-SELF and
  EVAL-REPLAY change notes.
- 2026-12-28: Owner approved adding GUARD-SHELL to AC11 and AC12 (the CLI
  `architecture.md` over its token budget and a stale `owner.py` citation in
  `patterns.md`).
- 2026-12-28: AC11 dropped by owner decision: a done spec's `tests:` front
  matter is part of its approval; trace finds those tests by AC ID.
- 2026-12-28: MINOR-CLEANUP-AC11 amended: Owner decision: AC11 dropped; a done spec's tests: front matter is part of its approval, and trace finds those tests by AC ID.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-minor-cleanup.md.
- 2026-12-28: Amended by GUARD-HINT: MINOR-CLEANUP-AC02: `=#` never starts a comment, also after a `$name` (fail closed). AC text unchanged.
- 2026-12-28: Amended by GUARD-HINT: MINOR-CLEANUP-AC09: the `! <command>` form is offered only when the refused command has no shell operator (`;`, `&&`, `||`, `|`, `&`, line break, backtick, `$(`, `<(` or `>(`); otherwise only the terminal form is shown (fail closed). AC text unchanged.
- 2026-12-28: Owner accepted review F4: the reopen.md reorder changed two phrases so the references point at the right bullet; AC08 text unchanged.
