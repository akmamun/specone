# Change note: Replan guard: sensitive files and a cap ask the owner; replans are remembered (REPLAN-GUARD)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/replan-guard/spec.md`
- Commit range: 51720b6..HEAD (on batch/v021)

## What changed

A full-lane build no longer adds any file to the plan without a question.
The implement skill's Replan guard asks the owner when the file is
sensitive (anything under `.specone/`, `.github/`, `.claude/` or `.agents/`,
the spec's own folder, `Makefile`, `AGENTS.md`, `CLAUDE.md`, a package or
lock file, or a test file), when it was already replanned once, when three
automatic replans are already listed, or when several files are needed at
once. Names are compared without regard to letter case, and a path that is
not plain (absolute, a `.` or `..` part, a colon, or starting with
`owner approved`) is asked. The plan step records each automatic replan
under `## Auto-replans` in `design.md`, which is committed, so the limits
survive a new session; a file the owner approved goes in with the reason
`owner approved: <file>: <answer>` and adds no line. Both automatic replan
routes use the guard. A test file the implementer changed is still undone
and the implementer restarted, without a question.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REPLAN-GUARD-AC01: Sensitive files ask the owner | new | plugin/cli/tests/test_replan_guard.py |
| REPLAN-GUARD-AC02: Once per file and a cap of three | new | plugin/cli/tests/test_replan_guard.py |
| REPLAN-GUARD-AC03: design.md records each automatic replan | new | plugin/cli/tests/test_replan_guard.py |

## Decisions made during the work

- Owner: record replans in `design.md` (the handoff note is rewritten after
  every step); all of `.specone/` sensitive; `Makefile` sensitive, other CI
  systems a non-goal; both replan routes guarded.
- Owner, task review: the spec's own folder and the agent files are
  sensitive (AC01 changed, re-approved); a changed test file keeps
  undo-and-restart.
- Task review fix: a `file` with a colon or starting with `owner approved` is
  asked (Constraints only).
- No waivers and no forced moves.

## Follow-ups

- `test_replan_guard.py` is not in the front matter `tests:` list (added only
  with a new approval).
