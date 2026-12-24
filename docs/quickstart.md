# Quick start

This page takes you from an installed specone to a finished spec. You type
skills in your AI tool; the agent runs the `specone` CLI for you. The
example blocks below show real CLI output from a recorded run on a small
Python app, so you know what to expect.

## Before you start

- Python 3.11 or newer.
- git, and a project folder that is a git repository.
- An AI coding tool, such as Claude Code or Codex.

## 1. Install

Follow [Install specone](install.md) for your AI tool. Then open your
project in that tool.

## 2. Start a feature

Describe the feature in one line:

- Claude Code: `/specone:spec Greet a user by name`
- Codex: `$specone-spec Greet a user by name`
- Other AI tools: the skill `specone-spec`, with the same words

The first `/specone:spec` run sets the project up, so there is no separate
setup step. The agent asks only what the code cannot answer, each question
with a recommended answer, and writes the spec with its acceptance
criteria (ACs). Under the hood it creates the spec with the CLI. The agent
runs it for you, with JSON output; the lines below show the same step run by
hand in the recorded run:

```text
// CLI output, from docs/examples/quickstart-run.txt
$ specone new GREET --title "Greet a user by name" --owner demo
created specs/features/greet/spec.md (draft, full lane)
```

## 3. Answer and approve

Read the ACs the agent shows. They are the contract for the build. When
they are right, approve them:

- Claude Code: `/specone:approve GREET`
- Other AI tools: run `specone approve GREET` in a terminal

Only a person runs it; the agent cannot approve for you. The CLI names
this step when the spec waits for you. In the recorded run, the spec was
moved to review by hand with `specone state set GREET spec_review`; in a
real session the agent's spec review does this. CLI output:

```text
// CLI output, from docs/examples/quickstart-run.txt
$ specone next
approve: the spec waits for review and approval
  you run: .specone/bin/specone approve
```

## 4. Let it build

After you approve, the agent goes on by itself: plan, failing tests, code,
review, verify. It stops only for a question, a finding that needs your
choice, or anything that would install a package or push. Each test names
its AC, such as `GREET-AC01`, so the CLI can trace it. CLI output:

```text
// CLI output, from docs/examples/quickstart-run.txt
GREET: 1/1 tested (specs/features/greet/spec.md)
  GREET-AC01 Greet by name: tests/test_app.py:7
1/1 acceptance criteria tested
```

## 5. Check the result

See your specs and what waits for you:

- Claude Code: `/specone:status`
- Other AI tools: run `specone status` in a terminal

The recorded run stops before approval, so its spec still waits for you.
When a spec is finished, its STATE column says `done`. CLI output:

```text
// CLI output, from docs/examples/quickstart-run.txt
$ specone status
ID     SPEC STATUS  STATE        LANE  TESTED  WAITING FOR
GREET  draft        spec_review  full  1/1     approval
```

A done spec leaves three files in `specs/features/<id>/`: `spec.md` (the
spec and its ACs), `state.json` (approvals and test runs; commit it) and
`pr.md` (the pull request description). The agent then asks before it
pushes and opens the pull request.

## Next steps

- [Concepts](concepts.md): the words specone uses.
- [Use cases](USE_CASES.md): the jobs specone does.
- [Commands](commands.md): every skill and CLI command.
