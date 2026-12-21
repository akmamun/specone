# Change note: The next step is one short command (SIMPLE-NEXT)

- Spec: specs/features/simple-next/spec.md
- Date: 2026-12-22
- Type: feat
- Commits: 3f5b08dd..HEAD on feat/simple-next

## What changed

- AC01: `specone next` text prints the reason and one command line: `you run: <cli_command>` for a human-only step, else `run: <command>`, or `run: <cli_command>` when `command` is null; only the reason when both are null. The `cli:` line and the note on other tools are gone; the claims line and `--json` are unchanged. The HUMAN-NEXT-STEP-AC01 and CLI-CONTEXT-AC03 text tests follow (History lines).
- AC02: the six user-facing skills (and copies) say: "Ask for at most one command per reply, in that `Next:` line; ask for the next one in a later reply. Batched questions (D0023) stay allowed."

## Why

The owner had to read three lines and long commands, and a reply that asked for two commands left Claude Code unable to fill the prompt. Owner decisions in the spec review: keep the launcher, show `/specone:spec <ID>` for AI steps, one command per reply.

## Review

No findings: each track was reviewed (spec-compliance and security) after its build; both lenses recorded per task and for the whole change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SIMPLE-NEXT-AC01 | next prints one command line | plugin/cli/tests/test_simple_next.py |
| SIMPLE-NEXT-AC02 | Skills ask for one command per reply | plugin/cli/tests/test_simple_next_skills.py |

## Runs

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T19:24:19Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T19:28:22Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T19:33:41Z |

Built in two parallel worktree tracks by a workflow (CLI, skills); each track's test commit came before its code commit, and the two were combined test commits first for the recorded red run.
