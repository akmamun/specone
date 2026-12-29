# Design: specone upgrade updates specone the way it was installed (UPGRADE-CMD)

## Host plan

None.

## Approach

- One new module, `self_upgrade.py` (`upgrade.py` already exists for old
  state files). It works in three parts: find the install, plan (a refusal, or
  fixed argument lists), run. Only the last part changes anything, so every
  "not sure" case ends before it.
- Order: the latest release (`update.fetch_latest`, 10 s); the install type;
  newest (exit 0); refusals (exit 1); print the plan; run.
- Plugin: `claude plugin list --json` and `claude plugin marketplace list
  --json`, read with `secrets.run_quietly`. Rows are used only when `id` is
  `specone@specone`; the marketplace must be `visieai/specone` at `dist`.
- uv or pipx: the file in `sys.prefix`, then PEP 610 `direct_url.json` of the
  running package. No `requested_revision`, another URL or another revision
  than `dist` or `vX.Y.Z` is a refusal.
- Submodule: `submodule_cli` of `init.py`, then git's own answer about
  `.gitmodules`, `.git/config`, the submodule's origin, changes and commit.
- Running: `Popen` with a full path, no shell, no input, output to a temporary
  file (a child that keeps a pipe open cannot block it), 10 minutes, then the
  process group is stopped. All modules it needs are loaded before the run.
- Before any tool starts, `PATH` loses its relative entries and those inside
  the project or the git repository around it (AC03: "so a repository cannot
  supply it"), also for the tools these tools start. A repository that holds
  the home folder does not count. On Windows cmd.exe is told not to look in the
  current folder, and git never asks for a password.
- What a submodule update fetches is git's own answer: the remote its branch
  names, with `insteadOf` applied. An `update` setting other than `checkout`
  (merge, rebase, none, a command) does not follow `dist`. A path with unusual
  characters is an unknown install.
- Guard: one `HUMAN_ONLY` entry and the owner's typed form for it. A program
  in a variable (`"$BREW" upgrade`) is refused only when the call also names
  specone.
- Help group: "used by the skills" with "(human-only)" in its text, as
  `owner`. CLI-CORE-AC05 and FINISH-TOUCHES-AC03 fix the other two groups.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/self_upgrade.py | the command | UPGRADE-CMD-AC01, UPGRADE-CMD-AC02, UPGRADE-CMD-AC03, UPGRADE-CMD-AC04 |
| plugin/cli/src/specone/guard.py | `HUMAN_ONLY` entry, typed form | UPGRADE-CMD-AC05 |
| docs/schemas/upgrade-1.schema.json, docs/cli-json.md | JSON output | UPGRADE-CMD-AC01 |
| docs/install.md, docs/commands.md, docs/security.md, docs/troubleshooting.md, SECURITY.md | how to use it, network use, the refusal | UPGRADE-CMD-AC03 |
| plugin/skills/help/SKILL.md, plugin/cli/src/specone/templates/skills/specone-help/SKILL.md, plugin/cli/src/specone/templates/skill-releases.json | human-only list | UPGRADE-CMD-AC05 |
| plugin/cli/ARCHITECTURE.md | module row and imports | UPGRADE-CMD-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `uv-receipt.toml` in the tool's environment | uv main, 2026-12-29 | https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-tool/src/lib.rs: `self.tool_dir(name).join("uv-receipt.toml")` |
| `pipx_metadata.json` in the app's environment | pipx stable, 2026-12-29 | https://pipx.pypa.io/stable/reference/metadata.html: "Every environment ... holds a `pipx_metadata.json` file" |
| `direct_url.json` (`url`, `subdirectory`, `vcs_info.requested_revision`) | PEP 610 | https://packaging.python.org/en/latest/specifications/direct-url-data-structure/; uv's fields: https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-pypi-types/src/direct_url.rs. `requested_revision` is optional: missing is a refusal |
| `claude plugin list --json`, `claude plugin marketplace list --json` | Claude Code on the owner's Mac, 2026-12-29 | run by hand: rows have `id`, `version`, `scope`, `projectPath`; `name`, `source`, `repo`, `ref` |
| `uv tool upgrade`, `pipx upgrade` with a git branch | not run | docs/install.md already gives them for `@dist`; uv's and pipx's docs do not say that a branch is read again. The command's exit code is all that is reported |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests with fake tools and a stubbed fetch (covers: UPGRADE-CMD-AC01, UPGRADE-CMD-AC02, UPGRADE-CMD-AC03, UPGRADE-CMD-AC04, UPGRADE-CMD-AC05)
- [x] 1.2 `self_upgrade.py` (covers: UPGRADE-CMD-AC01, UPGRADE-CMD-AC02, UPGRADE-CMD-AC03, UPGRADE-CMD-AC04; reuse: find_program (plugin/cli/src/specone/secrets.py:1180))
- [x] 1.3 Guard entry (covers: UPGRADE-CMD-AC05; reuse: HUMAN_ONLY (plugin/cli/src/specone/guard.py:979))
- [x] 1.4 Schema, docs and the help skill (covers: UPGRADE-CMD-AC01, UPGRADE-CMD-AC03, UPGRADE-CMD-AC05; new pattern: one row and one schema file per command)
