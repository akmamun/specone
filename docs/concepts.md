# Concepts

The words specone and its CLI use, one short section each. Each section
links the page with the details.

## Spec

A spec is one Markdown file, `specs/features/<id>/spec.md`, that says what
a feature must do and why. It has front matter (ID, owner, code and test
paths), a purpose, the acceptance criteria, limits, open questions and a
history. A spec has one ID in capital letters, such as `GREET`. Details:
[the spec format](spec-format.md).

## Acceptance criterion (AC)

An AC is one testable behavior, written as Given, When and Then lines
under a heading such as `GREET-AC01`. Every AC needs at least one test that
names its ID. AC IDs are never reused or renumbered. Details:
[acceptance criteria](spec-format.md#acceptance-criteria) and
[how tests cite AC IDs](spec-format.md#how-tests-cite-ac-ids).

## Approval

A person approves the ACs before any code is written; the agent cannot.
specone records who approved and a hash of each AC in the spec's
`state.json`. A later change to an approved AC needs a new approval.
Details: [what you do](guide.md#what-you-do).

## States

Each spec is in one state, kept in its `state.json`. The CLI moves it and
refuses a move whose proof is missing. Details:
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
lane; `specone lane` moves it, and the quick lane has size limits in the
config. Details: [settings](guide.md#optional-settings).

- `full`: spec review, plan, tests, code, two reviewers, verify.
- `quick`: for small changes; it skips the separate spec review, plan and
  `reviewing` state, but you still approve the ACs.

## Red and green runs

The agent first runs the tests and records them failing (red), which shows
the tests check something new. After the code, it records the same tests
passing (green). A test that fails only to import or collect never counts
as red. The runs are kept in `state.json`. Details:
[rules that keep agents honest](guide.md#rules-that-keep-agents-honest).

## Findings

A finding is a problem a reviewer or the security check reports. Open
`blocker` and `major` findings stop the work until they are fixed or a
person waives them with a reason. Details:
[severity levels](security.md#severity-levels).

- `blocker`: must be fixed; the work cannot move on.
- `major`: a real problem that must be fixed or waived.
- `minor`: worth fixing, but it does not stop the work.
- `nit`: a small style or wording point.

## Review

After the code, reviewers check the whole change against the spec: one for
spec compliance and one for security (one reviewer for both in the quick
lane). They record findings, and the agent fixes them. Details:
[what the agent does](guide.md#what-the-agent-does).

## Verify

Verify runs the project's tests, lint and type checks, checks that every
AC has a test, and compares the change with the spec. A spec is done only
after verify passes. Details:
[what the agent does](guide.md#what-the-agent-does).

## Knowledge

Knowledge is what specone knows about your project, in
`.specone/knowledge/`: the stack, conventions, patterns and lessons. Each
fact cites a real file and line, and versions come only from your own
files. Agents read the parts they need. Details:
[rules that keep agents honest](guide.md#rules-that-keep-agents-honest).

## The review Action

A free GitHub Action that reviews each pull request against the ACs in
your specs: which ACs the change touches, whether they are tested, and what
changed that no AC asked for. It runs in your CI with your own model API
key. Details: [the review Action](https://github.com/visieai/specone/blob/main/review/README.md).
