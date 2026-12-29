# Concepts

This page explains the words that specone and its CLI use, one short
section each. Each section links to the page with the details.

## Spec

A spec is one Markdown file, `specs/features/<id>/spec.md`. It says what
a feature must do and why. It has front matter (ID, owner, code and test
paths), a purpose, the acceptance criteria, limits, open questions and a
history. Each spec has one ID in capital letters, such as `GREET`. Details:
[the spec format](spec-format.md).

## Acceptance criterion (AC)

An AC is one testable behavior, written as Given, When and Then lines
under a heading such as `GREET-AC01`. Every AC needs at least one test that
names its ID. AC IDs are never reused or renumbered. Details:
[acceptance criteria](spec-format.md#acceptance-criteria) and
[how tests cite AC IDs](spec-format.md#how-tests-cite-ac-ids).

## Approval

A person approves the ACs before the agent writes any code. The agent
cannot approve. specone records who approved, and a hash of each AC, in the
spec's `state.json`. Approved ACs are frozen by that hash: if one changes
later, it needs a new approval. Details: [what you do](guide.md#what-you-do)
and [human-only commands](troubleshooting.md#is-a-human-only-command-or-written-only-by-the-specone-cli).

## States

Each spec is in one state, kept in its `state.json`. The CLI moves a spec
from state to state. It refuses a move when the proof for it is missing. Details:
[the workflow](guide.md#what-the-agent-does).

- `draft`: the spec is being written.
- `spec_review`: the spec is written and waits for review and approval.
- `approved`: a person approved the ACs.
- `planned`: the plan and its tasks are written (full lane only).
- `implementing`: tests and code are being written.
- `reviewing`: reviewers check the whole change (full lane only).
- `verifying`: the checks run and the change is compared with the spec.
- `done`: the work is finished and the pull request text is written.
- `blocked`: the work stopped and waits for an answer.
- `cancelled`: the spec was dropped.

## Lanes

A lane sets how much process a spec gets. A new spec starts in the full
lane. `specone lane` moves it to another lane. The quick lane has size
limits, set in the config. Details: [settings](guide.md#optional-settings).

- `full`: spec review, plan, tests, code, two reviewers, verify.
- `quick`: for small changes. It skips the separate spec review, the plan
  and the `reviewing` state, but you still approve the ACs.

## Red and green runs

First, the agent runs the tests and records them failing (red). This shows
that the tests check something new. After it writes the code, it records the
same tests passing (green). A test that fails only because it cannot be
imported or collected never counts as red. The runs are kept in
`state.json`. The review and you judge whether a test really checks its AC. Details:
[rules that keep agents honest](guide.md#rules-that-keep-agents-honest).

## Findings

A finding is a problem that a reviewer or the security check reports. An
open `blocker` or `major` finding stops the work until someone fixes it or
a person waives it with a reason. Details:
[severity levels](security.md#severity-levels).

- `blocker`: must be fixed; the work cannot move on.
- `major`: a real problem that must be fixed or waived.
- `minor`: worth fixing, but it does not stop the work.
- `nit`: a small style or wording point.

## Review

After the code is written, reviewers check the whole change against the
spec. One checks spec compliance and one checks security. In the quick
lane, one reviewer does both. They record findings, and the agent fixes
them. Details:
[what the agent does](guide.md#what-the-agent-does).

## Verify

Verify runs the project's tests, lint and type checks, checks that every
AC has a test, and compares the change with the spec. A spec is done only
after verify passes. Details:
[what the agent does](guide.md#what-the-agent-does).

## Knowledge

Knowledge is what specone knows about your project: the stack, conventions,
patterns and lessons. It lives in `.specone/knowledge/`. Each fact cites a
real file and line. Versions come only from your own files. Agents read the
parts they need. Details:
[project knowledge](knowledge.md) and
[rules that keep agents honest](guide.md#rules-that-keep-agents-honest).

## The review Action

The review Action is a free GitHub Action. It reviews each pull request
against the ACs in your specs. It reports which ACs the change touches,
whether they are tested, and what changed that no AC asked for. It runs in
your CI with your own model API key. Details: [the review Action](https://github.com/visieai/specone/blob/main/review/README.md).
