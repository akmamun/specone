# Troubleshooting

Common problems when setting up or upgrading specone, and their fixes.
Installing is covered in [install.md](install.md).

## "specone needs Python 3.11 or newer"

The Python and git versions specone needs are in [install.md](install.md).
It needs no other Python packages.
Install a current Python from https://www.python.org/downloads/ (or
`uv python install 3.13`), then run the command again. Check with
`python3 --version` (on Windows, `py -3 --version`).

## `specone: command not found` after `uv tool install`

uv puts tools in a folder that may not be on your `PATH` yet. Run
`uv tool update-shell`, open a new terminal, and check with `specone
--version`. With pipx, run `pipx ensurepath`.

## The Claude Code commands are missing or old after an update

Claude Code loads a plugin when it starts, so restart Claude Code after any
update. Update with `claude plugin marketplace update specone`, then
`claude plugin update specone@specone`, then restart
([install.md](install.md#upgrade)). A pinned install (`#dist-v...`) gets no
updates; move it to `#dist` as install.md says. The commands
are named `/specone:<name>` (with a colon); see "`/specone:fix`,
`specone-fix` or `specone fix`?" below.

## "source doesn't match its extraKnownMarketplaces entry"

Claude Code refuses an install when the `specone` marketplace is already
known from another source, such as a `#dist-v...` tag or a
`https://github.com/...` address. Install from the source it already has,
or remove the marketplace first with
`claude plugin marketplace remove specone`, then run the install line
again ([install.md](install.md#quick-install)).

## A project install stays on an older release

A project install (`--scope project`) is updated only from inside that
project: run `claude plugin marketplace update specone`, then
`claude plugin update specone@specone --scope project` there, then restart.
If the project's `.claude/settings.json` names a `#dist-v...` source, it
gets no updates. In that project, run
`claude plugin marketplace remove specone`, then
`claude plugin marketplace add visieai/specone#dist --scope project` and
`claude plugin install specone@specone --scope project`. Commit
`.claude/settings.json`.

## `specone next` says "specone was upgraded"

Spec records written before 0.6 use the old names `po_review` (state) and
`po_finding` (metrics kind). Run `specone init` once in the project: it
updates them to `spec_review` and `spec_finding` and lists what it
changed (`migrated`). Commit the updated `state.json` and `metrics.json`
files.

## "skill folder(s) exist and differ from specone's"

`specone init --tools <tool>` never overwrites a skill folder that differs
from the bundled one on its own, because it may hold your changes. The
warning names the exact command that replaces it, for example
`.specone/bin/specone init --tools codex --replace-skills`: each conflicting
`specone-*` folder is moved whole to `.specone/backup/skills/<time>/` and the
current skill is copied in, so nothing is lost. Init lists `backup/` in
`.specone/.gitignore`, so backups are never committed. Delete the backup when
you no longer need it. Add `--dry-run` first to see what would change. Or remove
the folder by hand (after saving your changes) and run init again.

A link, a plain file or a tool folder outside the project is never replaced;
the warning says why and what to do by hand.

## The test command fails before any test runs

specone records red and green runs from your app's own test command. If
that command cannot start (a missing setting in your local environment
file, a missing service, an import error), specone sees a collection error,
not a failing test, and does not count the run. Run the test command by
hand first and fix the setup; specone never reads secret files for you.

## `/specone:fix`, `specone-fix` or `specone fix`?

One specone, three ways to call it. In Claude Code chat it is `/specone:fix`
(Claude Code names plugin commands `/<plugin>:<name>`). In other AI tools
you ask for the skill `specone-fix`. In a terminal, `specone <command>` is
the CLI the agent runs for you; there is no `specone fix` there, because a
fix needs the agent. See [where you type what](https://github.com/visieai/specone/blob/main/README.md#where-you-type-what).

## My approve command went to the chat

In Codex or another AI tool, you typed `.specone/bin/specone approve` into the
prompt and the agent answered "still awaiting approval". This happens because the
prompt sends plain text to the agent as a chat message, so the command never ran. The
agent may not run it for you either: approval is your act.

Start the line with `!`, as in `! .specone/bin/specone approve`. The local
Codex CLI and Copilot CLI run a prompt line that starts with `!` as a shell
command. In Claude Code, the local Codex CLI and Copilot CLI, `!` must be
the very first character of the prompt line, with no space before it, or the
line goes to the chat as a message. Copy only the code span the skill shows
after `Next:`. In a tool
without that shell mode, or in Windows PowerShell or cmd, run the command in
a terminal without the `!`. In bash or zsh a leading `!` reverses the exit status.

In the local Codex CLI, use [`/copy`](https://developers.openai.com/codex/cli/slash-commands)
to select the command as a quote from the latest response. Paste just the
command, starting with `!`. Specone cannot prefill the Codex input box.
If the shell reports success or "already approved", do not approve again.
If Codex is idle, send `continue` once. On its next turn the active skill
checks the same spec and runs the current step unless a decision is due.

## Done is refused: `done_uncommitted`

Since v0.10.0, a spec reaches done only with every feature file committed,
and verify runs and reviews made with uncommitted changes do not count.
Commit your work, then run verify (and, when the refusal names the review,
the review step) again on the committed code: `/specone:spec <ID>` does
both. The spec's own folder and `.specone/` never count, except
`.specone/config.toml`, whose commands drive the runs. If the refusal says
the state is unknown, check that `git status` works in the project and that
`GIT_DIR` and `GIT_WORK_TREE` are not set. Then retry.

## Done is refused: `done_test_missing`

Since v0.10.0, done needs a configured test command. Set `test` in the
spec's front matter, or `test` or `check` for the app in
`.specone/config.toml`, then run verify again. `check` is the command your
CI runs, for example `check = "make check"` (it runs from the app's folder).

## "is a human-only command" or "written only by the specone CLI"

In Claude Code, the specone plugin's hook stops an agent from three
things. It cannot run `specone approve` (also with `--pr`),
`specone findings waive`, `specone audit
waive`, `specone owner`, `specone state merge` (git's merge driver for
`state.json`: run `git merge` and git calls it), `specone upgrade` or any specone command
with `--force`. It cannot approve a pull request with
`gh pr review --approve` or `gh api`. It cannot edit a spec's `state.json`,
its `review.sarif` or `.specone/audit-waivers.toml` by hand. These are your decisions. Run the command the
agent shows you yourself: in Claude Code the slash command (for example
`/specone:approve CHECKOUT` or `/specone:waive`, which
only a person can start), or the CLI command in a terminal. The hook is a
safety net, not a sandbox: a script that calls the CLI itself is not
caught (see [what the hook does not stop](security.md#stored-waivers)).

The hook reads the command as bash would: brace lists (`{--force,}`) and
`$'...'` escapes are expanded, and `specone.cmd`, `.exe`, `.bat` and `.py`,
in any letter case, count as the CLI. A specone command it cannot read
safely is refused as `a command too complex to check` (more than 256 words
from brace lists, or an escape it cannot place) or `a command too long to
check`. Run such a command yourself, written out plainly.

## Approving from a pull request

`specone approve <ID> --pr <n>` records nothing when it refuses; the
refusal code says why:

- `pr_not_for_spec`: the pull request does not change the spec's folder.
  Give the number of the spec's own pull request.
- `no_approving_review`: no approving review of the head commit. Ask a
  reviewer to approve the latest commit on GitHub.
- `reviewer_not_allowed`: the reviewer lacks write, maintain or admin
  access, or is the pull request's author. Ask another teammate to review.
- `head_differs`: the pull request's `spec.md` has other ACs than your
  local copy. Pull or check out the pull request's branch, then run it
  again.
- `gh_missing`: install the GitHub CLI (`gh`), or approve without `--pr`:
  `/specone:approve <ID>` in Claude Code, `specone approve <ID>` in a terminal.
- `gh_not_logged_in`: run `gh auth login`.
- `gh_bad_output`: `gh` gave an answer specone could not read. Update `gh`
  and run it again.

## Skill folders and init warnings

- Running `init` again changes nothing that is already in place
  (`unchanged`). A skill folder that differs from specone's (your edit, or
  a copy from an older specone) is a `conflict` and is left as it is
  ([above](#skill-folders-exist-and-differ-from-specones)).
- `init` only touches `specone-*` entries. Spec Kit's `speckit-*` skills,
  Superpowers and your own skills stay as they are.
- Cursor, Copilot, Cline and OpenCode also read `.claude/skills/`. With
  `claude` plus one of them, each skill shows twice there; init warns
  `skills_duplicated`.
- In a git repository init warns `tools_ignored` when a `.gitignore` rule
  hides the skills, `.specone` or `AGENTS.md`.
- When your project already has an `AGENTS.md`, init adds the specone
  section at the end and changes nothing else in it. Keep the line
  `<!-- specone -->`, so a later init knows the section is there. When init
  cannot change the file safely (for example, it is a link), it prints the
  section for you to add.
- A linked skill is specone's own file. To customize one, replace the link
  with a copy first.

## Prompt suggestion missing

The `Next:` step can show as gray text in the Claude Code prompt. When it
does not:

- Check that **Prompt suggestions** is on in `/config`.
- specone's suggestion comes from a plugin mod. Claude Code older than
  2.1.287 runs no mods, and `allowManagedModsOnly` or `disableAllHooks` in
  your settings stops it from loading. The rest of specone still works.
- Some sessions fetch no feature flags: Amazon Bedrock, Google Cloud's
  Agent Platform, Microsoft Foundry, a Claude apps gateway, or
  `DISABLE_TELEMETRY` or `DO_NOT_TRACK` set. There, Claude Code's own
  suggestions are off by default. specone's suggestion still shows. To turn
  Claude Code's on too, set `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=true` in
  your own shell before you start `claude`. Do not put it in a project's
  `.claude/settings.json`: that turns it on for every teammate.
- The first session after an install or upgrade can have none.
- Claude Code skips a suggestion in plan mode, after an error, with a cold
  prompt cache and in agent-team teammates' sessions.
- The notice "Showing fewer prompt suggestions" goes away when you use one.
- The VS Code extension and the Desktop app show no specone suggestion.

The `Next:` line is still the command to type.

## Is my email stored?

When you approve a spec, specone records the approver name in the spec's
`state.json`, which you commit. The name is your git `user.name`, or the
name you pass with `--by` to approve under another name. It also records `user.name` and `user.email`
from your git config. Every git commit already carries the same
email, so this shows nothing new. To keep your email private, use GitHub's
noreply address in git (`git config user.email
<id>+<user>@users.noreply.github.com`); specone then stores that one.
Free text (`--note`, waiver reasons, questions, knowledge summaries) is
stored and committed as typed; only secret values are masked.

## Everyday situations

### Remove specone from a project

First uninstall the plugin or the CLI
([install.md](install.md#remove); for a project install, run the plugin
uninstall with `--scope project` inside the project). Then, in the project:

- delete `.specone/` (config, knowledge, launcher, local state and reports);
- delete the skill folders `.claude/skills/specone-*/`,
  `.agents/skills/specone-*/` and `.cline/skills/specone-*/`;
- delete the Codex role files `.codex/agents/specone-*.toml`, the Copilot
  CLI hook file `.github/hooks/specone.json` (unless you added hooks of
  your own to it: then delete only specone's), and the workflows
  `.github/workflows/specone-audit.yml` and
  `.github/workflows/specone-check.yml`;
- in `.codex/hooks.json` and `.gemini/settings.json`, delete only the hook
  entry whose command has `guard --host`; keep your own hooks and
  settings. If specone created the file and nothing else is in it, delete
  it. A hook left behind warns on each call it checks;
- in `CLAUDE.md` (or `.claude/CLAUDE.md`), delete only the block from
  `<!-- specone:rule -->` to `<!-- /specone:rule -->`; if specone created
  the file, delete it;
- in an `AGENTS.md` you already had, delete only the `## specone` section
  (init puts it between `<!-- specone -->` and `<!-- /specone -->`); if
  specone created the file, delete it;
- in `.claude/settings.json`, delete only the specone deny rules (the ones
  that keep secret files out of reach) and, if you do not want it,
  `promptSuggestionEnabled`; keep your own settings;
- in `.gitattributes`, delete only the `merge=specone-state` line; if
  specone created the file, delete it; then run
  `git config --local --remove-section merge.specone-state`.

Keep `specs/features/` (the specs and their proof: approvals and test runs)
unless you want them gone.

### Cancel a spec

`specone state set <ID> cancelled`. `cancelled` is final: to build the idea
later, write a new spec with a new ID.

### Rename or split a spec

Before approval, rename the folder and the ID (in the front matter and the
AC IDs) by hand. After approval, cancel it and write new specs. An approved
AC ID is never reused or renumbered.

### Reopen a done spec

`specone state set <ID> draft`, change the spec, then re-approve it: move
it to `spec_review` (`specone state set <ID> spec_review`) and run
`specone approve <ID>`, or let `/specone:spec <ID>` take it through the
spec review and your approval. Then build again.

### Continue on another machine

Commit and push on the first machine, pull on the second, then run
`specone next <ID>`. The state and runs live in the committed `state.json`;
handoff notes in `.specone/state/` are local and do not travel.

### Update after a re-tagged release

A release tag moved to a new commit is not picked up by an update.
Uninstall and install the plugin again, and for the CLI run
`uv tool uninstall specone`, then the `uv tool install` line again (steps:
[install.md](install.md#remove) and
[install.md](install.md#quick-install)). Then restart Claude Code.

## `specone audit` lists every package as `private registry` or warns `registry_unrecorded`

Your lockfile resolves packages from a host that is not a public registry,
often a company proxy (Artifactory, Nexus) that mirrors npm or PyPI. specone
never sends such packages to OSV. If the proxy only mirrors public packages,
name its host in `.specone/config.toml`:

```toml
[audit]
public_registries = ["npm.acme.example"]
```

Only the host name: no `https://`, path, port or `@`.

The same goes for a `registry_unrecorded` warning: your project config
names a registry or index that is not public, and your lockfile does not
record where each package came from, so specone sends none of them. When
that index is a trusted public one (for example `download.pytorch.org`)
or a company proxy, add its host to `public_registries`: the packages with
no recorded source are then sent again. Naming packages in
`private_packages` alone does not do that; while the config names the
non-public index, every unrecorded package stays withheld. So when some
packages are truly private, add the index host to `public_registries` and
list those names in `private_packages`, which are then never sent:

```toml
[audit]
private_packages = ["@acme/*", "acme-core"]
```

## Something else

Run `specone next --json` and `specone validate --json`: each problem comes
with the fix to take. If that does not help, open an issue with the output
of `specone --version` and the command you ran.
