---
id: CLEAN-RUN
title: Verify runs in a clean checkout of HEAD
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/workflow.py, plugin/cli/src/specone/checkout.py, plugin/cli/src/specone/project.py, plugin/cli/src/specone/secrets.py, .specone/config.toml, docs/guide.md, docs/contract.md, docs/cli-json.md, docs/schemas/testrun-1.schema.json, docs/schemas/context-1.schema.json, docs/schemas/handoff-1.schema.json, docs/schemas/state-1.schema.json, docs/schemas/state-list-1.schema.json, docs/schemas/move-1.schema.json]
test: make -C ../.. test-spec SPEC=CLEAN-RUN
tests: [plugin/cli/tests/]
depends_on: [CLI-WORKFLOW, VERIFY-ONCE, GREEN-ONCE, PARALLEL-CHECK, CLI-HARDENING, HARDENING]
last_reviewed: 2026-12-26
---

# Verify runs in a clean checkout of HEAD

## Purpose

`specone testrun` runs the test command in the project's work tree. When several agents build specs in one folder, one agent's uncommitted edits make another agent's verify run `dirty`, so it does not count, and the run must be repeated. Worse, those edits are part of the run: a pass or a failure may come from code that is not in any commit. Two runs in one tree can also clash on shared files, as `make check` did on `.coverage` (PARALLEL-CHECK). This spec lets an app opt in to clean runs: verify runs, and green runs with `--skip-proven` (GREEN-ONCE), run in a temporary `git worktree` checkout of HEAD, which is removed after the run. The run then proves exactly the commit it names. Red and plain green runs stay in the work tree, because test-driven work runs them before the commit.

## Expected outcome

| Measure | Before | After (apps with `clean_run = true`) |
|---|---|---|
| Verify runs that do not count because another agent's edits made them `dirty` | some in every parallel batch | 0 |
| Uncommitted files that take part in a verify run | any in the work tree | 0 |
| Verify runs that share a work tree with another run | every parallel run | 0 |
| Extra time per clean run (checkout of specone's tracked files, then removal) | none | a few seconds |

How measured: CLI tests for AC01 to AC03; in the next batch, count the verify runs with `dirty` true or null in the specs' `state.json` files (target 0) and the `checkout` field of the verify runs.

## Users and scenarios

- Two agents verify two specs in one folder. One has uncommitted edits. The other agent's verify run uses a clean checkout of HEAD, records `dirty: false` and `checkout: "clean"`, and counts.
- A project with git submodules, or outside git: the run falls back to the work tree, as today, and says why.

## Requirements

- When an app sets `clean_run = true` and `testrun` records a verify run, or a green run with `--skip-proven`, the system shall run the command in a temporary checkout of HEAD and remove the checkout after the run.
- If the clean checkout cannot be made, then the system shall run the command in the work tree as today and say why.
- When a run uses a clean checkout, the system shall record `checkout: "clean"` and `dirty` false.
- When an app sets no `clean_run` or sets it to false, the system shall run every command in the work tree as today.

## Acceptance criteria

### CLEAN-RUN-AC01: A verify run uses a clean checkout of HEAD

- **Given** an app with `clean_run = true` in `.specone/config.toml`, a git project with a HEAD commit and no `.gitmodules` at HEAD, and an uncommitted change to a tracked file and a new untracked file in the work tree
- **When** `specone testrun <ID> --phase verify --json` runs (or `--phase green --skip-proven`, when no run is reused)
- **Then** the command runs in the app's folder inside a new checkout of HEAD made with `git worktree add --detach` in the system temp folder, and the run sees neither the uncommitted change nor the untracked file
- **And** each git-ignored folder named `node_modules`, `.venv` or `venv` in the work tree, or a link with that name to a folder (as `git ls-files --others --ignored --directory` lists it, not inside another such folder), is linked into the checkout at the same path, so installed dependencies are found
- **And** the run record has `checkout: "clean"`, `dirty` false (or, when a folder was linked, the work tree's `dirty` as a work-tree run records it, since an editable install in it can load uncommitted work-tree code), `commit` HEAD, and the same `command`, `command_sha256` and `cwd` (the app folder, relative to the project root) as a work-tree run, so VERIFY-ONCE and GREEN-ONCE match it
- **And** the checkout's path is masked in `output_tail` as the project root is (`<project>`, CLI-HARDENING-AC08); the record has no `ignored_loaders` and the text no loader warning, because no git-ignored loader file of the work tree is in the checkout (HARDENING-AC02)
- **And** the text adds a note "ran in a clean checkout of HEAD <short sha>", and, when the work tree has uncommitted feature files, "<n> uncommitted files were not part of the run"
- **And** after the run, also after a timeout or a failure to start, the checkout is removed with `git worktree remove --force`, and `git worktree list` no longer shows it

### CLEAN-RUN-AC02: The work tree is the fallback

- **Given** an app with `clean_run = true`
- **When** a verify run starts and the project is not a git repository, has no HEAD commit, has `.gitmodules` at HEAD, the app folder is not in HEAD, `git worktree add` fails, or a link of AC01 cannot be made (for example on Windows without the right to make links)
- **Then** the command runs in the work tree as today (CLI-WORKFLOW-AC04), the record has no `checkout` field and `dirty` as today, the text has the note "clean checkout not used: <reason>", and any half-made checkout is removed
- **And** exit code and `matched` follow the phase as for any run
- **And** a failure to remove the checkout after the run does not change the run's result; the text has the note "could not remove the clean checkout <path>: <reason>"

### CLEAN-RUN-AC03: The setting is checked and off by default

- **Given** an app in `.specone/config.toml`
- **When** any `testrun` runs
- **Then** with no `clean_run`, or `clean_run = false`, every phase runs in the work tree as today and records no `checkout`
- **And** red runs, and green runs without `--skip-proven`, always run in the work tree, whatever `clean_run` says
- **And** a `clean_run` that is not `true` or `false` is a config error that names `clean_run`, as for `test_spec` (RUN-SCOPE-AC05)
- **And** `checkout` is an optional string in every schema that carries a run record (`specone.testrun/1`, `specone.context/1`, `specone.handoff/1`, `specone.state/1`, `specone.state-list/1`, `specone.move/1`), and `docs/cli-json.md` lists it

### CLEAN-RUN-AC04: The next clean run removes a killed run's checkout

- **Given** `git worktree list` shows worktrees whose folder name starts with `specone-run-` and whose parent folder is the current system temp folder (`tempfile.gettempdir()`; both paths compared after resolving links)
- **When** a testrun tries a clean checkout (AC01) in a git repository with a HEAD commit; the cleanup runs before the `.gitmodules` and app-folder checks of AC02
- **Then** before the run makes its own checkout, each such checkout whose run is gone is removed with `git worktree remove --force`, and its lock file is deleted; `git worktree list` no longer shows it, also when its folder was already deleted
- **And** each run holds an OS lock on its lock file (Glossary). It takes the lock before `git worktree add` and keeps it until its checkout is removed; then it deletes the file while it still holds the lock, and then releases the lock (on Windows, which cannot delete an open file, it releases the lock first and then deletes the file)
- **And** a run is gone when its lock can be taken: the OS frees the lock when the process ends, also after SIGKILL, a crash or a restart. A checkout with no lock file (made by an older specone) is gone when its folder is missing or was last changed more than 24 hours ago
- **And** a lock file whose lock can be taken and whose checkout is not in `git worktree list` is deleted too
- **And** a checkout whose lock is held, a checkout without a lock file that is younger than 24 hours, and every other worktree are never touched; a removal that fails is skipped, and the cleanup adds nothing to the text or the run record
- **And** when the run cannot create or lock its own lock file, it makes no checkout and falls back as in AC02, with the note "clean checkout not used: cannot lock the clean checkout: <reason>"

## Constraints and non-goals

- Proof strength: a clean run tests exactly the commit it records, so `dirty: false` and `commit` are true by construction, not by a check of the tree. Uncommitted edits can neither make it pass nor fail. The done guard is unchanged: the verify run must be at HEAD, and uncommitted feature files still refuse `done` (`done_uncommitted`). So no proof is weaker than today.
- Default off: `clean_run` is opt-in per app. Reason: a fresh checkout has no git-ignored build output, so compiled projects (Rust `target/`, Gradle, .NET) would rebuild on every verify run; local git-ignored settings files are not in the checkout either. specone's own config sets `clean_run = true` for the `cli` and `action` apps (`make check` finds `.venv` through the link). Recommended default, to confirm at approval.
- Only `node_modules`, `.venv` and `venv` are linked (dependency folders that `HEAVY_FOLDERS` already names). Caches and build output are not linked, so two runs never write to the same build folder. Secret files and other git-ignored files are never copied or linked.
- Red runs and plain green runs stay in the work tree. Reason: test-driven work runs them before the commit (the implement skill commits after its green run). Rejected option: clean checkout for every phase (reason: red and green would run without the new tests and code).
- Git submodules: `git worktree add` does not check them out, so a HEAD with `.gitmodules` falls back (AC02). Git LFS files are checked out as `git worktree add` gives them.
- A run killed outright (SIGKILL, a crash, a machine restart) leaves its checkout registered in `git worktree list`. The next clean run in the same repository removes it once its lock is free; a checkout from an older specone, with no lock file, is removed once it is 24 hours old (AC04). With `clean_run` off no cleanup runs; a checkout under another temp folder is not found (`git worktree remove` clears it). When a run cannot remove its own checkout (AC02), it keeps its lock and lock file until its process ends; the OS then frees the lock, and the next clean run removes that checkout as a gone run's (AC04). No cleanup daemon is added. Rejected option: a pid file (reason: a pid can be reused by another process, and a pid check differs on Windows; an OS file lock is freed when the process ends on every platform). The lock files live in the repository's git folder, not in the shared temp folder, so another user cannot hold them.
- The checkout is made from the project's own repository; no clone, no network.
- Standard: CI services and GitHub required checks test a fresh checkout of one commit; Bazel runs tests in a sandbox. `git worktree` is git's own way to have several checkouts of one repository. Spec Kit, Kiro and OpenSpec do not run tests.
- Code: a new module `checkout.py` makes, links and removes the checkout; `run_testrun` picks the folder. No change to `_execute`.
- Amends, each through `specone amend` and the owner's approval once this spec is approved: CLI-WORKFLOW-AC04 (with `clean_run`, the command runs in the app's folder inside a clean checkout, and the record may have `checkout`) and HARDENING-AC02 (a clean run lists no `ignored_loaders`: those files are not in the checkout). Each has a History line now.
- Tests: 1-2 per Then/And clause; no repeated cases; no layout checks. Tests make real temporary git repositories, as the CLI tests do today.
- No new dependency, no new command and no new flag; one new config key, `clean_run`.

## Glossary

- **Clean checkout**: a temporary `git worktree` of the HEAD commit, made for one run and removed after it.
- **Lock file**: `specone/clean-runs/<checkout folder name>.lock` in the repository's git common folder (`git rev-parse --git-common-dir`); a run locks it through the OS while its checkout exists.
- **Work tree**: the project folder the user and agents edit.
- **Linked folder**: a git-ignored dependency folder (`node_modules`, `.venv`, `venv`) that the checkout reaches through a link to the work tree's folder.
- **`dirty`**: true when a run was recorded with uncommitted feature files; null when that was unknown.
- **Feature file**: any file that is not a runtime file (DONE-LEAN).

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-23: Created (owner: all 8 improvements in v0.32).
- 2026-12-23: CLEAN-RUN-AC01 amended: a dependency folder that is itself a link to a folder (common in git worktrees) is linked too; found when the verify round failed in a worktree.
- 2026-12-23: CLEAN-RUN-AC01 amended: v0.32 final audit: a run with a linked dependency folder records the work tree's `dirty`, so an editable install that loads uncommitted code never counts as clean proof at HEAD.
- 2026-12-23: CLEAN-RUN-AC01 amended: v0.32 final audit (2026-12-23): AC text follows the audit fixes and owner decisions; owner re-approval
- 2026-12-24: Done (full lane); change note changes/2026-12-24-clean-run.md.
- 2026-12-25: CLEAN-RUN-AC04 amended: fix: a testrun killed outright (SIGKILL, crash, restart) leaves its specone-run-* clean checkout registered in git worktree list forever
- 2026-12-26: CLEAN-RUN-AC04 amended: CLEAN-RUN-AC04 amended: review finding F5: the lock file is deleted while the lock is still held, then the lock is released (on Windows the lock is released first), so a run that takes the lock after the release finds no file (review fix F3)
- 2026-12-26: Done (quick lane); change note changes/2026-12-26-clean-run.md.
