# Design: Minor follow-ups: one git helper, one head-file helper, a missing test (MINORS-CLEANUP)

## Host plan

None.

## Approach

- AC01: test only; `spec_folder` (plugin/cli/src/specone/state.py:266) is unchanged.
- AC02: remove `workflow.git` (plugin/cli/src/specone/workflow.py:593); its callers in workflow.py use `secrets.git_text` (plugin/cli/src/specone/secrets.py:245). The other hand-decoded git text reads (approve.py:766, :935; branch.py:170; map.py:175; tools.py:931) use `git_text(...) or ""` where they relied on "", so behaviour stays the same and `git_text` is the only text helper, as AC02's source test requires. `-z` listings stay on `secrets.git` (raw bytes are parsed, not text).
- AC03: `head_file(head, rel) -> Path | None` in review/src/specone_review/workspace.py, next to `materialize`, which writes the head tree. It only checks, never reads.
- Rejected: keeping `workflow.git` as an alias (still two ways); a new module in the Action (workspace.py already owns the head tree); moving the `specone_cli.py`/`mapping.py` checks (spec Constraints keep them).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_minors_cleanup.py | New: AC01 cases, AC02 source and detached/outside-git tests | MINORS-CLEANUP-AC01, MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/workflow.py | drop `git`, callers use `secrets.git_text` | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/approve.py | lines 766, 935 and `_baseline_fields` use `git_text` | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/context.py | `_sparse_checkout` uses `git_text` (task review) | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/findings.py | `_older_changed` uses `git_text` (task review) | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/branch.py | line 170 uses `git_text` | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/map.py | line 175 uses `git_text` | MINORS-CLEANUP-AC02 |
| plugin/cli/src/specone/tools.py | line 931 uses `git_text` | MINORS-CLEANUP-AC02 |
| review/src/specone_review/workspace.py | add `head_file` | MINORS-CLEANUP-AC03 |
| review/src/specone_review/fork.py | `_read_texts` uses `head_file` | MINORS-CLEANUP-AC03 |
| review/src/specone_review/run.py | `_texts`, `_ac_lines` use `head_file` | MINORS-CLEANUP-AC03 |
| review/src/specone_review/store.py | `_code_at_head` uses `head_file` | MINORS-CLEANUP-AC03 |
| review/tests/support/git_repo.py | `make_repo(..., symlinks=)` keyword | MINORS-CLEANUP-AC03 |
| review/tests/test_minors_cleanup.py | New: `head_file` cases, real-git symlink regression | MINORS-CLEANUP-AC03 |
| .specone/knowledge/apps/action/patterns.md | New, seeded (no AC; spec Constraints) | MINORS-CLEANUP-AC03 |
| .specone/knowledge/apps/cli/patterns.md | add `git_text` entry (no AC; spec Constraints) | MINORS-CLEANUP-AC02 |
| specs/features/skill-upgrade/design.md | line 12 staging wording (no AC; spec Constraints) | MINORS-CLEANUP-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `pathlib`, `ast`, `os.symlink`, `unittest` | >=3.11 | stack.md; review/pyproject.toml:7 |
| git CLI (`checkout --detach`, `branch --show-current`) | system git, as in existing tests | code in plugin/cli/tests/test_approve_no_id.py |

## New dependencies

None.

## Tasks

Phase 1: CLI
- [x] 1.1 Write failing tests for MINORS-CLEANUP-AC01: cases (a) to (e) with a matching and a mismatched `spec=`; (d) raises SpeconeError both ways; skip the symlink cases when os.symlink fails (covers: MINORS-CLEANUP-AC01; reuse: make_project (plugin/cli/tests/support.py))
- [x] 1.2 Write failing tests for MINORS-CLEANUP-AC02: `not hasattr(specone.workflow, "git")`; AST scan of plugin/cli/src/specone finds no fsdecode/decode of a `git(...)` result outside `secrets.git_text`; on a detached HEAD and outside git, `context`, `testrun` commit, `done` and `git_user` give the same values as before (covers: MINORS-CLEANUP-AC02; reuse: git, git_env (plugin/cli/tests/git_support.py))
- [x] 2.1 workflow.py: delete `git`; its callers call `secrets.git_text` (covers: MINORS-CLEANUP-AC02; reuse: git_text (plugin/cli/src/specone/secrets.py:245))
- [x] 2.2 approve.py:766, :935, branch.py:170, map.py:175, tools.py:931 use `git_text(...) or ""` (or `or None` as today) (covers: MINORS-CLEANUP-AC02; reuse: git_text (plugin/cli/src/specone/secrets.py:245))

Phase 2: review Action
- [x] 3.1 Write failing tests for MINORS-CLEANUP-AC03 `head_file`: a regular file, an inside symlink and a symlinked head give the resolved path; absolute, empty, `..`, an outward symlink, missing, a folder or a NUL byte give None; no read (covers: MINORS-CLEANUP-AC03)
- [x] 3.2 Write failing regression test for MINORS-CLEANUP-AC03: a real git commit whose specs-path is a symlink to an outside folder; materialize plus build_map list no spec from it; skip if os.symlink fails (covers: MINORS-CLEANUP-AC03; reuse: make_repo (review/tests/support/git_repo.py:85) with a new `symlinks=` keyword, materialize (review/src/specone_review/workspace.py:22), build_map (review/src/specone_review/mapping.py:148))
- [x] 3.3 Add `head_file` to workspace.py (covers: MINORS-CLEANUP-AC03; new pattern: no shared head-file check exists, four copies at fork.py:243, run.py:707, run.py:1118, store.py:269)
- [x] 3.4 fork.py `_read_texts`, run.py `_texts` and `_ac_lines`, store.py `_code_at_head` call `head_file`; each keeps its read (covers: MINORS-CLEANUP-AC03; reuse: head_file (review/src/specone_review/workspace.py))

Phase 3: plain edits (no AC; spec Constraints)
- [x] 4.1 Seed .specone/knowledge/apps/action/patterns.md (Git wrapper review/src/specone_review/gitcmd.py:25, `log_line` review/src/specone_review/errors.py:13, `GitHubClient` review/src/specone_review/github.py:97, `_invalid` review/src/specone_review/inputs.py:103, `head_file`); add a `git_text` entry to .specone/knowledge/apps/cli/patterns.md; fix specs/features/skill-upgrade/design.md:12 (covers: MINORS-CLEANUP-AC02, MINORS-CLEANUP-AC03; reuse: existing entry format (.specone/knowledge/apps/cli/patterns.md:3))
