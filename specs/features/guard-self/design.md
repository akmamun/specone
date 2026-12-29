# Design: The guard protects its own launcher and hook files (GUARD-SELF)

## Host plan

None.

## Approach

All guard changes stay in `guard.py`'s single linear pass; the owner-step change stays in `owner.py`.

- AC01: a new `_self_file(path, cwd)` matches `.specone/bin/specone`, `.specone/bin/specone.cmd` and `.github/hooks/specone.json` by their last three path parts, in any case, globs and brace lists included, links followed. `_proof_file` (the match every write check already uses: Edit/Write/MultiEdit/NotebookEdit paths, shell and PowerShell write targets) also returns such a path. Two forms count only for these files, marked with a prefix that `_proof_file` reads: `chmod` file arguments and the sources of `mv`/`git mv`. `proof_file_reason` names `specone init` for them.
- AC02: a new `hook_file_write(tool, tool_input, cwd)` check in `hook_main`: for `.codex/hooks.json` and `.gemini/settings.json` that hold the specone hook (a handler command with `guard --host` and `specone`), an Edit/MultiEdit whose old text holds `guard --host` is refused; otherwise the edit (or Write) is applied to the file's text (`_after_write`) and the hook events that hold the specone hook must be equal before and after. Any shell or PowerShell write to such a file is refused (`_bash_writes` with its own match). New reason `hook_file_reason`.
- AC03: `_write_targets`' git branch also returns the paths of `git checkout <rev> [--] <path>` and `git restore --source/-s` (any position), marked so `_proof_file` checks them as "a guarded file, a glob that matches one, or a folder that holds one" against the project's guarded files (found from `cwd`). `git apply`, `git am` and `patch` read the command's own text (heredoc, here-string) and named patch files inside the project of at most 1 MB for `diff --git`/`---`/`+++` headers naming a guarded file.
- AC04: `owner._delegate` runs the launcher only when its text equals `init.render_launcher(init.choose_launcher(root, init.default_cli_bin(), os.environ))`; otherwise it writes the warning line on stderr and returns None, so the step runs in this process.
- AC05: no guard change is needed for `specone init` (it names no guarded file); tests prove it. The `guard_hook_not_added` message and report line say the owner adds the hook.
- AC06: docs.
- AC02 (F18): `hook_file_write` also refuses a result over `MAX_HOOK_FILE` UTF-8 bytes, and a result that keeps the specone entry but lacks the plain texts `guard --host` and `specone`.
- AC04 (F14): `_delegate` reads the launcher once and runs that text with `sys.executable -I -c`, `__file__` set to the launcher path, and `PYTHONSAFEPATH=1` in the child environment.
- AC02 (F21): `hook_file_write` also reads `_folder_targets`; a marked folder counts when a shared hook file below it (`.codex/hooks.json`, `.gemini/settings.json`) exists and holds the hook (`_holds_hook`).
- AC01 (F26): `_copy_targets` and `_target_folder` skip the value of `-S`/`--suffix` (and of a bundle ending in a value letter) before reading `-t`.
- AC07: `_launcher_file` normalizes an existing launcher (MODE, TARGET, version put back as placeholders) and rewrites it when its SHA-256 is in `SHIPPED_LAUNCHERS` and MODE and TARGET equal init's choice; any other differing launcher is kept with a `launcher_kept` warning. Each shipped template is a test fixture.
- AC01, AC02 (amended 2026-12-29): a strict allowlist. `_clear_copies` reads the raw call once and lists the `cp`, `mv`, `ln`, `git mv` (and PowerShell copy and move) commands made of plain words and a few options without a value, in a call with no nested string, wrapper (but a plain `sudo`) or earlier link; brace names are expanded, and the steps of a loop are read twice. `_folder_targets` marks only their target as CLEAR, with the names they make; `_made_file` first applies the folder rule and drops the hit when no such name is, holds or links to a guarded file (also one of another project the copy lands in). Every other command keeps the folder rule as it was, so the change only turns a refusal into an allow; the one exception is a clear copy that hits a guarded file of another project, which is refused now.

Rejected: protecting `.claude/settings.json` (non-goal); reading interpreter scripts (best effort).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | self files, shared hook files, git restore and patches | GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03, GUARD-SELF-AC05 |
| plugin/cli/src/specone/owner.py | run only the launcher init would write | GUARD-SELF-AC04 |
| plugin/cli/src/specone/init.py | manual-hook message names the owner; older shipped launchers rewritten, `launcher_kept` | GUARD-SELF-AC05, GUARD-SELF-AC07 |
| plugin/cli/tests/fixtures/launchers/ | New: every shipped `launcher.tmpl` text | GUARD-SELF-AC07 |
| plugin/cli/tests/test_guard_self.py | New: AC tests | GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03, GUARD-SELF-AC04, GUARD-SELF-AC05, GUARD-SELF-AC06 |
| plugin/cli/ARCHITECTURE.md | list the in-function `owner.py` → `init.py` import | GUARD-SELF-AC04 |
| docs/schemas/init-1.schema.json | `launcher_kept` warning code | GUARD-SELF-AC07 |
| plugin/cli/tests/test_owner_commands_cli.py | Python fake launchers (Amended by GUARD-SELF-AC04) | GUARD-SELF-AC04 |
| plugin/cli/tests/test_flow_trim.py | Python fake launcher (Amended by GUARD-SELF-AC04) | GUARD-SELF-AC04 |
| docs/security.md | protected files, what is still open, cloned repository | GUARD-SELF-AC06 |
| docs/cli-json.md | guard and init rows, `launcher_kept` | GUARD-SELF-AC06, GUARD-SELF-AC07 |
| specs/features/cli-init/spec.md | History lines (AC03, AC05) | GUARD-SELF-AC07 |
| specs/features/human-only/spec.md | History lines (AC06, git-restore constraint) | GUARD-SELF-AC01, GUARD-SELF-AC03 |
| specs/features/security-harden/spec.md | History lines (AC02, AC05) | GUARD-SELF-AC01, GUARD-SELF-AC06 |
| specs/features/owner-commands/spec.md | History line (AC02) | GUARD-SELF-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `re`, `shlex`, `posixpath`, `json`, `fnmatch` | python >=3.11 | stack.md |
| `specone.init.render_launcher`, `choose_launcher`, `default_cli_bin` | in repo | plugin/cli/src/specone/init.py:687 |

## New dependencies

None.

## Tasks

### 1. Failing tests (plugin/cli/tests/test_guard_self.py)

- [x] 1.1 Write failing tests for AC01 to AC03 refused and allowed forms (covers: GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03; reuse: proof_file_write (plugin/cli/src/specone/guard.py:2804))
- [x] 1.2 Write failing tests for AC04 to AC06: launcher match, init allowed, docs (covers: GUARD-SELF-AC04, GUARD-SELF-AC05, GUARD-SELF-AC06; reuse: _delegate (plugin/cli/src/specone/owner.py:372))
- [x] 1.3 Write failing tests for the amended clauses: folder writes, F18, F14, PYTHONSAFEPATH, older launchers (covers: GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC04, GUARD-SELF-AC07; reuse: OwnerLauncherAC04Test (plugin/cli/tests/test_guard_self.py:285))

### 2. Code

- [x] 2.1 Self files, chmod and move sources in `_proof_file` (covers: GUARD-SELF-AC01; reuse: _proof_file (plugin/cli/src/specone/guard.py:2004))
- [x] 2.2 Shared hook file check (covers: GUARD-SELF-AC02; reuse: _after_write (plugin/cli/src/specone/guard.py:2779))
- [x] 2.3 Git restore and patch forms (covers: GUARD-SELF-AC03; reuse: _git_mv_targets (plugin/cli/src/specone/guard.py:2157))
- [x] 2.4 Owner steps compare the launcher; init message (covers: GUARD-SELF-AC04, GUARD-SELF-AC05; reuse: render_launcher (plugin/cli/src/specone/init.py:762))
- [x] 2.5 Docs and History lines (covers: GUARD-SELF-AC06; reuse: docs/security.md "What the hook does not stop")
- [x] 2.6 Hook file result size and plain hook text (covers: GUARD-SELF-AC02; reuse: hook_file_write (plugin/cli/src/specone/guard.py:3293))
- [x] 2.7 Owner step runs the compared launcher text (covers: GUARD-SELF-AC04; reuse: _delegate (plugin/cli/src/specone/owner.py:395))
- [x] 1.4 Write failing tests for folder removal of shared hook files and a value flag before `-t` (covers: GUARD-SELF-AC01, GUARD-SELF-AC02; reuse: AmendedClausesTest (plugin/cli/tests/test_guard_self.py:535))
- [x] 2.9 Folders that hold a shared hook file; value flags before `-t` (covers: GUARD-SELF-AC01, GUARD-SELF-AC02; reuse: _self_folder (plugin/cli/src/specone/guard.py:2190))
- [x] 2.8 init rewrites older shipped launchers, warns `launcher_kept`; docs and History lines (covers: GUARD-SELF-AC07; reuse: _launcher_file (plugin/cli/src/specone/init.py:1503))
- [x] 1.5 Write failing tests for a copy or move into a folder (covers: GUARD-SELF-AC01, GUARD-SELF-AC02; reuse: FinalCase (plugin/cli/tests/test_guard_self_final.py:26))
- [x] 2.10 A clear copy into a folder counts by the paths it makes there (covers: GUARD-SELF-AC01, GUARD-SELF-AC02; reuse: _held_file (plugin/cli/src/specone/guard.py:2623))

## Auto-replans

- plugin/cli/ARCHITECTURE.md
- docs/schemas/init-1.schema.json
- plugin/cli/tests/test_owner_commands_cli.py
- plugin/cli/tests/test_flow_trim.py
