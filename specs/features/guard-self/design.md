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

Rejected: protecting `.claude/settings.json` (non-goal); reading interpreter scripts (best effort).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | self files, shared hook files, git restore and patches | GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03, GUARD-SELF-AC05 |
| plugin/cli/src/specone/owner.py | run only the launcher init would write | GUARD-SELF-AC04 |
| plugin/cli/src/specone/init.py | manual-hook message names the owner | GUARD-SELF-AC05 |
| plugin/cli/tests/test_guard_self.py | New: AC tests | GUARD-SELF-AC01, GUARD-SELF-AC02, GUARD-SELF-AC03, GUARD-SELF-AC04, GUARD-SELF-AC05, GUARD-SELF-AC06 |
| plugin/cli/ARCHITECTURE.md | list the in-function `owner.py` → `init.py` import | GUARD-SELF-AC04 |
| docs/security.md | protected files, what is still open, cloned repository | GUARD-SELF-AC06 |
| docs/cli-json.md | guard and init rows | GUARD-SELF-AC06 |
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

### 2. Code

- [x] 2.1 Self files, chmod and move sources in `_proof_file` (covers: GUARD-SELF-AC01; reuse: _proof_file (plugin/cli/src/specone/guard.py:2004))
- [x] 2.2 Shared hook file check (covers: GUARD-SELF-AC02; reuse: _after_write (plugin/cli/src/specone/guard.py:2779))
- [x] 2.3 Git restore and patch forms (covers: GUARD-SELF-AC03; reuse: _git_mv_targets (plugin/cli/src/specone/guard.py:2157))
- [x] 2.4 Owner steps compare the launcher; init message (covers: GUARD-SELF-AC04, GUARD-SELF-AC05; reuse: render_launcher (plugin/cli/src/specone/init.py:762))
- [x] 2.5 Docs and History lines (covers: GUARD-SELF-AC06; reuse: docs/security.md "What the hook does not stop")

## Auto-replans

- plugin/cli/ARCHITECTURE.md
