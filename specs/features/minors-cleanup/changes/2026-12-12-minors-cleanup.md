# Change note: Minor follow-ups: one git helper, one head-file helper, a missing test (MINORS-CLEANUP)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/minors-cleanup/spec.md`
- Commit range: 6e893cb..HEAD (on batch/v021)

## What changed

No user-visible behavior changes. The CLI now has one helper for reading a
single text value from git, `secrets.git_text`: `workflow.git` is gone and
the hand-decoded reads in workflow, approve, branch, map, tools, context and
findings use it; listings, diffs and splits still parse raw git output, and
the four `--show-prefix` reads keep it because an empty prefix means the
repository root. A source test fails on any new hand-decoded single value.
The review Action has one helper, `head_file`, for "a regular file inside the
head tree", used by fork, run (two places) and store; it never raises and
never reads the file. A regression test commits a symlink at `specs-path`
and proves the review lists no spec from outside the checkout.
`spec_folder(spec=)` now has a direct test. The review Action got its first
`patterns.md`, the CLI's `patterns.md` names `git_text`, and the
SKILL-UPGRADE design describes the staging folder correctly.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| MINORS-CLEANUP-AC01: A loaded spec never changes the chosen folder | new | plugin/cli/tests/test_minors_cleanup.py |
| MINORS-CLEANUP-AC02: The CLI has one text git helper | new | plugin/cli/tests/test_minors_cleanup.py |
| MINORS-CLEANUP-AC03: One helper checks a file inside the head tree | new | review/tests/test_minors_cleanup.py |

## Decisions made during the work

- Owner, verify spec sync: AC02's "only function" covers single text values;
  listings, diffs and splits parse raw output by design (Constraint).
- `head_file` is stricter than the old checks: any `..` part, a NUL byte or a
  symlink loop gives None (Constraint; no reachable change).
- No waivers and no forced moves.

## Follow-ups

- `approve.py:928` compares raw `rev-parse --is-inside-work-tree` bytes
  (not decoded, so outside AC02; final audit).
- `spec_folder(spec=)` may pick a different folder when a loaded spec's path
  points at another spec's folder (seen by the test-writer; final audit).
