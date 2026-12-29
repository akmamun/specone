# Quick start

This page takes you from an installed specone to a finished spec. You type
skills in your AI tool, and the agent runs the `specone` CLI for you. The
example blocks show real CLI output from a recorded run on a small Python
app, so you know what to expect.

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

You can also describe the feature in plain words; specone usually picks it
up (use `/specone:spec` to be sure). In Codex, plain words work even for
advanced steps, and Codex lists the skill under `/skills`.

The first `/specone:spec` run sets the project up, so you skip a separate
setup step. The agent asks only what the code cannot answer. Each question
comes with a recommended answer. Then the agent writes the spec and its
acceptance criteria (ACs). It creates the spec with the CLI, using JSON
output. In the recorded run, this step was typed by hand, and the CLI
printed:

<!-- source: docs/examples/quickstart-run.txt -->

```text title="CLI output"
created specs/features/greet/spec.md (draft, full lane)
```

## 3. Answer and approve

Read the ACs the agent shows. They are the contract for the build. If
they are right, approve them:

- Claude Code: `/specone:approve GREET`
- Other AI tools: run `specone approve GREET` in a terminal

Only a person runs it. The agent cannot approve for you. When the spec
waits for you, the CLI names this step. In the recorded run, someone moved
the spec to review by hand. In a real session, the agent's spec review
does that. CLI output:

<!-- source: docs/examples/quickstart-run.txt -->

```text title="CLI output"
approve: the spec waits for review and approval
  you run: .specone/bin/specone approve
```

## 4. Let it build

After you approve, the agent goes on by itself: plan, failing tests, code,
review, verify. It stops only for a question, for a finding you need to
decide on, or before it installs a package or pushes. Each test names its
AC, such as `GREET-AC01`, so the CLI can trace it. CLI output:

<!-- source: docs/examples/quickstart-run.txt -->

```text title="CLI output"
GREET: 1/1 tested (specs/features/greet/spec.md)
  GREET-AC01 Greet by name: tests/test_app.py:7
1/1 acceptance criteria tested
```

## 5. Check the result

See your specs and what waits for you:

- Claude Code: `/specone:status`
- Other AI tools: run `specone status` in a terminal

The recorded run stops before approval, so its spec still waits for
approval. When a spec is finished, its STATE column says `done`. CLI
output:

<!-- source: docs/examples/quickstart-run.txt -->

```text title="CLI output"
$ specone status
ID     STATE        LANE  TESTED  WAITING FOR
GREET  spec_review  full  1/1     approval
```

A done spec leaves these files in `specs/features/<id>/`:

- `spec.md`: the spec and its ACs.
- `design.md`: the plan (full lane only).
- `state.json`: approvals and test runs, which you commit.
- `review.sarif`: the review findings.
- `changes/`: the change note.
- `pr.md`: the pull request description.

Then the agent asks before it pushes and opens the pull request.

## Next steps

- [Build a feature](build-a-feature.md): each step in detail, and how to
  change an approved spec.
- [Fix a bug](fix-a-bug.md): from a report to a tested fix.
- [Concepts](concepts.md): the words specone uses.
- [Use cases](USE_CASES.md): the jobs specone does.
- [Commands](commands.md): every skill and CLI command.
