# Change note: Build-flow fixes from the v0.30.0 release audit (FIX-BATCH-FOUR)

- Type: feature
- Date: 2026-12-20
- Spec: `specs/features/fix-batch-four/spec.md`
- Commit range: 525e8e8a..HEAD

## What changed

- A build claim moves with `specone branch` and ends at `done` or `cancelled` from any folder or branch, so a finished spec no longer shows "build elsewhere, stalled".
- `metrics add` refuses `--tokens` and `--agents` above 10^15 (exit 2, file unchanged) and masks secrets in `--question` and `--spec-finding` text.
- `map --fill` turns a one-value `code:` or `tests:` field into a list, keeping quotes and a trailing comment; the front matter parser reads `[a, b] # comment` as a list.
- unittest "NO TESTS RAN", jest "No tests found" and vitest "No test files found" are collection errors. A shell "command not found" phrase means the command never ran only with a non-zero exit and no runner summary line.
- `approve --pr` works when the project sits below the git root.
- `specone branch` switches (never resets) a spec branch mid-build, also from a detached HEAD; it recreates the branch only once it is merged into `main` or `master`.
- The `--force` guard refuses only when `specone` is the command word (after assignments, the listed wrappers or `python -m`, including joined flags such as `-Im`); `git -C ../specone push --force` is allowed.
- The done skill reads the spec's branch with `--dry-run` before the move to done; the verify skill names `spec.acs`; the `[models]` comment says where `light` is used.
- No behavior change: shared helpers in place of copies (approve patterns, `bare_line`, `_TEST_TASK_RE`, `git_files`, `today`), `build_parser` removed, cached line counts and file list in `validate`; `validate`, `trace` and `context` output byte-identical. The hook matcher uses `|`; the guard hook stays in shell form.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| FIX-BATCH-FOUR-AC01 | new | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC02 | new | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC03 | new | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC04 | new | `plugin/cli/tests/test_fix_batch_four.py`, `plugin/cli/tests/test_workflow.py` |
| FIX-BATCH-FOUR-AC05 | new | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC06 | new | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC07 | new | `plugin/cli/tests/test_fix_batch_four.py`, `plugin/cli/tests/test_guard.py` |
| FIX-BATCH-FOUR-AC08 | new | `plugin/cli/tests/test_fix_batch_four.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-20 (D0056, "do those standard"): approved the spec; it amends SPEC-CLAIM, CLI-METRICS, CLI-WORKFLOW-AC04, BRANCH-BASE and HUMAN-ONLY (History lines added).
- Review F2: the guard hook stays in shell form. The hooks docs name no minimum Claude Code version for exec-form `args`, and a version without it would run `specone` with no subcommand, which exits 0 and turns the guard off.
- Review F3 (minor): prefixes outside AC07's wrapper list (`eval`, `stdbuf`, `flock`) are not refused; raised as `docs/proposals/2026-12-20-force-guard-unknown-prefix.md`.
- Open minors: F1 (`-R` before `m`), F6 (the done test calls the claim code directly), F7 (`-Imspecone approve` not found as human-only). No waivers and no forced moves.

## Re-run 2026-12-21 (fix)

- Type: fix
- FIX-BATCH-FOUR-AC04: the pytest summary line is found when the output has CRLF line ends (Windows CI); test `test_FIX_BATCH_FOUR_AC04_summary_lines_with_crlf`.
- Commits: 2214e765 (test), 50ef67cf (fix).
