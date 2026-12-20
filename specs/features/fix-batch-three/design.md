# Design: Fixes for the open findings of older specs (v0.29.0) (FIX-BATCH-THREE)

## Host plan

None.

## Approach

Each fix changes the function that has the defect; no new module, layer or option.

- AC03: `_file_sha256` returns a new marker `UNREADABLE` (like `OUTSIDE`, findings.py:1204) when something exists but cannot be read (resolve/stat/read error, non-regular file); None only when nothing exists. `_valid_baseline` already rejects it (findings.py:1324).
- AC01/AC02: `_older_changed` checks the path (`OUTSIDE`, `UNREADABLE`) before the commit lookup and after the `first_seen` check (an older finding with no usable first-report time closes as today); the lookup and the tracked check use raw `secrets.git`, so empty output (no such commit, not tracked) differs from failure (None). On failure: no git program, no `.git` (as context.py:1206) or a repo with no commit closes as before; else `unknown`.
- AC04/AC07: `ac_section_text` keeps the opening fence marker as spec.py:264-270; `H2_RE` becomes `^##\s+(.*)$` plus a strip of trailing `#`.
- AC05: per-file fallback as at context.py:1158. AC06: `run_quietly` also catches ValueError. AC08: `stack_drift` diffs the app with `dependencies=()`. AC09: trimmed roles keep a modules file only under `<app folder>/modules/` (also its subfolders, as `module_files` walks it); `review` keeps today's rule. AC10: the PATH loop skips a `.bat`/`.cmd` hit.
- The 16 no-behavior items come from the spec Constraints; each row names the nearest AC.

Rejected: importing the spec parser's loop into findings.py (bigger; changes what is hashed); a `[findings]` config switch (no AC needs it); storing a new baseline field for unreadable files (the marker string is enough).

Risks: AC07 timing test on slow CI (limit is the spec's 1 second); AC10 runs on Windows CI only.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/findings.py | `_file_sha256`, `_older_changed`, `ac_section_text`, `H2_RE` | FIX-BATCH-THREE-AC01, AC02, AC03, AC04, AC07 |
| plugin/cli/src/specone/context.py | `_secret_copies` fallback; `_role_keeps` | FIX-BATCH-THREE-AC05, AC09 |
| plugin/cli/src/specone/secrets.py | `run_quietly`: ValueError; docstring (CLI-WINDOWS F5) | FIX-BATCH-THREE-AC06 |
| plugin/cli/src/specone/stack/stackmd.py | `stack_drift` ignores dependencies | FIX-BATCH-THREE-AC08 |
| plugin/cli/src/specone/templates/launcher.tmpl | `installed_cli` skips batch files | FIX-BATCH-THREE-AC10 |
| plugin/cli/src/specone/validate.py | state path resolved once (REQ-WORDING F3) | Constraints (FIX-BATCH-THREE-AC06) |
| plugin/cli/src/specone/state.py | `load_state` takes an already resolved `path` (REQ-WORDING F3) | Constraints (FIX-BATCH-THREE-AC06) |
| plugin/cli/src/specone/map.py | comment cites AC03 (CLI-WINDOWS F6) | Constraints (FIX-BATCH-THREE-AC10) |
| docs/cli-json.md | move row names the green-run conditions (NO-BEHAVIOR-CHANGE F25) | Constraints (FIX-BATCH-THREE-AC06) |
| plugin/cli/tests/test_fix_batch_three.py | New: tests for all ACs | FIX-BATCH-THREE-AC01 to AC10 |
| plugin/cli/tests/test_findings_close.py | two tests (FINDINGS-CLOSE F32, F33) | Constraints (FIX-BATCH-THREE-AC01) |
| plugin/cli/tests/support.py | `script_argv`: Python on every OS (CLI-WINDOWS F4) | Constraints (FIX-BATCH-THREE-AC10) |
| review/tests/support/real_specone.py | `SPECONE_ARGV`: Python on every OS (CLI-WINDOWS F4) | Constraints (FIX-BATCH-THREE-AC10) |
| plugin/cli/tests/test_plugin_files.py, plugin/cli/tests/test_tools.py, plugin/cli/tests/git_support.py | shell-launcher tests keep running the script as given (`as_given`), since `script_argv` now starts Python scripts through Python (CLI-WINDOWS F4) | Constraints (FIX-BATCH-THREE-AC10) |
| plugin/cli/tests/test_ci_fast.py | rename helper `test_step` (CI-FAST F1) | Constraints (FIX-BATCH-THREE-AC10) |
| plugin/cli/tests/test_codex_simple.py | stronger test (CODEX-SIMPLE F1) | Constraints (FIX-BATCH-THREE-AC09) |
| plugin/cli/tests/test_legacy_specs.py | cleaner test (LEGACY-SPECS F7) | Constraints (FIX-BATCH-THREE-AC06) |
| plugin/cli/tests/test_step_knowledge.py | stronger test (STEP-KNOWLEDGE F3) | Constraints (FIX-BATCH-THREE-AC09) |
| plugin/cli/tests/test_no_behavior_change.py | cleaner test (NO-BEHAVIOR-CHANGE F19) | Constraints (FIX-BATCH-THREE-AC06) |
| specs/features/findings-close/spec.md | History line (outside rule first; a folder is not gone) | FIX-BATCH-THREE-AC01, AC03 |
| specs/features/ci-fast/spec.md | Constraints line (CI-FAST F2) | Constraints (FIX-BATCH-THREE-AC10) |
| specs/features/proof-inputs/spec.md | Constraints name `test_field_hashes` (F30) | Constraints (FIX-BATCH-THREE-AC06) |
| specs/features/release-guard/design.md | lines 12, 52: right CONTRIBUTING section (F1) | Constraints (FIX-BATCH-THREE-AC10) |
| specs/features/cli-windows/spec.md | `code:` list (F7) | Constraints (FIX-BATCH-THREE-AC10) |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib: `re`, `dataclasses.replace`, `pathlib.Path.resolve`/`stat`, `subprocess.Popen` (ValueError on a NUL argument), `shutil.which` | python >=3.11 | stack.md |
| `AppStack.dependencies` (tuple field) | repo code | code in plugin/cli/src/specone/stack/model.py |
| git CLI (`log`, `ls-files -z`, `rev-list`, `hash-object`) through `secrets.git` | system git, not pinned | code in plugin/cli/src/specone/secrets.py |

## New dependencies

None.

## Tasks

### Phase 1: failing tests (plugin/cli/tests/test_fix_batch_three.py)

- [x] 1.1 Write failing tests for AC01, AC02, AC03: outside path (no commit before, not in git), failing/timed-out git calls by patching `secrets.git`, untracked file closes, no-commit repo closes, folder / read error / symlink loop stay open, dangling link closes, unreadable at report time (reuse: `CloseCase` (plugin/cli/tests/test_findings_close.py:37)) (covers: FIX-BATCH-THREE-AC01, FIX-BATCH-THREE-AC02, FIX-BATCH-THREE-AC03)
- [x] 1.2 Write failing tests for AC04 and AC07: backtick fence with a tilde line and a later `## ` line, unclosed fence, 100,000-space heading under 1 second, three heading forms (reuse: direct calls of `ac_section_text` (plugin/cli/src/specone/findings.py:734)) (covers: FIX-BATCH-THREE-AC04, FIX-BATCH-THREE-AC07)
- [x] 1.3 Write failing tests for AC05 and AC06: `findings scope` with a secret copy plus an unhashable file; `validate --json` and `state set` with a NUL in the approval time, exit codes compared in and outside git (reuse: `ReviewHelpers` (plugin/cli/tests/test_hardening_batch.py:211)) (covers: FIX-BATCH-THREE-AC05, FIX-BATCH-THREE-AC06)
- [x] 1.4 Write failing tests for AC08 and AC09: dependency named `package-manager` and `python`; common and nested `modules/` files for plan, test, implement, review and no role, with `files` and `estimated_tokens` (reuse: `stack_drift` (plugin/cli/src/specone/stack/stackmd.py:263) called directly; context through the CLI as in plugin/cli/tests/test_step_knowledge.py) (covers: FIX-BATCH-THREE-AC08, FIX-BATCH-THREE-AC09)
- [x] 1.5 Write the AC10 test, skipped off Windows with a reason naming FIX-BATCH-THREE-AC10: `.bat`/`.cmd` in any case skipped, `.exe` in the same or a later folder used, then the module, then missing (reuse: `WINDOWS` (plugin/cli/tests/support.py:28); template read as in plugin/cli/tests/test_windows.py:203) (covers: FIX-BATCH-THREE-AC10)

### Phase 2: code

- [x] 2.1 `_file_sha256`: resolve/stat/read inside try (OSError, RuntimeError); return `UNREADABLE` for exists-but-unreadable, None only when nothing exists (reuse: `OUTSIDE` marker (plugin/cli/src/specone/findings.py:1204)) (covers: FIX-BATCH-THREE-AC03)
- [x] 2.2 `_older_changed`: path check before the commit lookup; `unknown` for `OUTSIDE`/`UNREADABLE`; raw `secrets.git` for `log` and `ls-files -z -- rel` (None = unknown, empty = no commit / not tracked); no-commit repo closes (reuse: `.git` walk (plugin/cli/src/specone/context.py:1206); new pattern: `git_text` cannot tell empty output from a failure) (covers: FIX-BATCH-THREE-AC01, FIX-BATCH-THREE-AC02, FIX-BATCH-THREE-AC03)
- [x] 2.3 `ac_section_text`: keep the opening fence marker; linear `H2_RE` plus strip of trailing `#` (reuse: fence tracking (plugin/cli/src/specone/spec.py:264)) (covers: FIX-BATCH-THREE-AC04, FIX-BATCH-THREE-AC07)
- [x] 2.4 `_secret_copies`: hash each candidate alone when the batch returns None (reuse: per-file fallback (plugin/cli/src/specone/context.py:1158)) (covers: FIX-BATCH-THREE-AC05)
- [x] 2.5 `run_quietly`: catch `(OSError, ValueError)` around Popen; docstring names the pipe-held case (reuse: the existing except branch (plugin/cli/src/specone/secrets.py:375)) (covers: FIX-BATCH-THREE-AC06)
- [x] 2.6 `stack_drift`: `diff_stack(old, dataclasses.replace(app, dependencies=()))`; `_role_keeps`: for plan, test, implement keep a modules file only under `<app folder>/modules/`, review unchanged (reuse: `diff_stack` (plugin/cli/src/specone/stack/stackmd.py:223), `knowledge_folders` (plugin/cli/src/specone/context.py:295)) (covers: FIX-BATCH-THREE-AC08, FIX-BATCH-THREE-AC09)
- [x] 2.7 `installed_cli`: skip a found path ending `.bat` or `.cmd` (lower-cased) and continue the loop (reuse: the PATH loop (plugin/cli/src/specone/templates/launcher.tmpl:159)) (covers: FIX-BATCH-THREE-AC10)

### Phase 3: no behavior change (spec Constraints)

- [x] 3.1 Add the two FINDINGS-CLOSE tests (F32 outside path under the outside rule only, F33 AC-only finding outside git) and the findings-close History line (reuse: `CloseCase` (plugin/cli/tests/test_findings_close.py:37)) (covers: FIX-BATCH-THREE-AC01, FIX-BATCH-THREE-AC03)
- [x] 3.2 Tests start the CLI through Python on every OS; rename `test_step`; map.py comment; cli-windows `code:` list; ci-fast Constraints line; release-guard design.md lines 12 and 52 (reuse: `script_argv` (plugin/cli/tests/support.py:44), `SPECONE_ARGV` (review/tests/support/real_specone.py:20), helper at plugin/cli/tests/test_ci_fast.py:57, comment at plugin/cli/src/specone/map.py:54) (covers: FIX-BATCH-THREE-AC10)
- [x] 3.3 `validate`: resolve the state path once per spec; proof-inputs Constraints; cli-json move row; cleaner tests in test_legacy_specs.py and test_no_behavior_change.py (reuse: `state_path(..., spec=spec)` (plugin/cli/src/specone/validate.py:573); row at docs/cli-json.md:48) (covers: FIX-BATCH-THREE-AC06)
- [x] 3.4 Stronger tests in test_step_knowledge.py and test_codex_simple.py (reuse: the existing tests in those files) (covers: FIX-BATCH-THREE-AC09)

## Auto-replans

- plugin/cli/src/specone/state.py
