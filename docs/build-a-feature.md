# Build a feature

One command takes a feature from an idea to a tested pull request. You answer
a few questions and approve the spec. The agent does the rest.

New to specone? The [Quick start](quickstart.md) shows one short run. This
page explains each step, and what to do when something changes.

| Step | You type | Who does the work |
|---|---|---|
| 1. Describe | `/specone:spec <idea>` | You |
| 2. Answer | `yes`, or an answer for each letter | You |
| 3. Approve | `/specone:approve` | You |
| 4. Build | nothing | The agent |
| 5. Push | `yes` | The agent, after your yes |

The examples use Claude Code. In Codex, type `$specone-spec <idea>`. In other
tools, ask for the skill `specone-spec`.

If your terminal does not find `specone`, use `.specone/bin/specone` from the
project root (Windows `.specone\bin\specone.cmd`). Setup creates it.

## 1. Describe the feature

Say who needs it and what they should see:

```text
/specone:spec Sales staff can export the monthly report as a CSV file
```

- **You are not sure how it should work:** start with `brainstorm:`. The agent
  shows 2 or 3 options with their trade-offs and recommends one.

  ```text
  /specone:spec brainstorm: a way to share reports outside the company
  ```

- **You have a ticket:** after the agent writes `spec.md` (step 2), add
  `ticket: PROJ-123` to its front matter. It is copied into the change note
  and the pull request text.
- **It is the first run in this project:** specone sets the project up first,
  with at most one question. See [Existing projects](existing-project.md).

## 2. Answer the questions

The agent reads your code first and asks only what the code cannot answer.
Questions come with a recommended answer. In Claude Code you pick from a list.
In other tools, reply `yes` to accept all recommendations, or answer by letter:

```text
A: 30 minutes, B: no
```

The agent then writes `specs/features/<id>/spec.md`. It holds the purpose, the
acceptance criteria (ACs) and what is out of scope. In the full lane, a
separate review checks the draft before you approve it.

## 3. Approve the spec

Read the ACs. They say what "done" means:

```text
### CSVEXPORT-AC02: An empty report has only the header

- **Given** a report with no rows
- **When** the user exports it
- **Then** the file has only the header line
```

If an AC is wrong or missing, say so in plain words. The agent changes the
spec and shows it again. When it is right, approve it:

- Claude Code: `/specone:approve`
- The local Codex CLI or Copilot CLI: paste the `Next:` command, which starts
  with `!`
- Any tool: run `specone approve` in a terminal

Add the ID, as in `/specone:approve CSVEXPORT`, when more than one spec waits.
Only you should approve. If another person must approve, see
[the team workflow](guide.md#in-a-team-someone-else-approves-the-spec-engineers-build).

## 4. Let the agent build

In Claude Code the build starts right after you approve. In other tools, send
`continue`. The agent then works through these steps by itself:

1. **Plan** (full lane only): the tasks, in `design.md`.
2. **Tests:** at least one for each AC. They must fail first.
3. **Code:** until those tests pass.
4. **Review:** a check against the spec and a check for security problems.
5. **Verify:** your tests, lint and type checks.
6. **Done:** the change note, new project knowledge and the pull request text.

After each step you see one line with the step, the new state and the next
step. The agent stops only when it needs you: a question, a finding you must
decide on, a test that still fails after several tries, or before it installs
a package.

To check the tests yourself, run `specone trace <ID>`. Here one AC still has
no test:

<!-- source: docs/examples/tasks-run.txt -->

```text title="CLI output"
CSVEXPORT: 1/2 tested (specs/features/csvexport/spec.md)
  CSVEXPORT-AC01 Rows become CSV lines: tests/test_app.py:9
  CSVEXPORT-AC02 An empty report has only the header: no tests
1/2 acceptance criteria tested
```

## 5. Push and open the pull request

At the end the agent asks "Push `<branch>` and open a PR?". It pushes only
after your `yes`. It needs the GitHub CLI (`gh`) to open the pull request.
Without `gh`, it prints the commands for you to run. specone never merges.

## See where you are

Type `/specone:status`, or run `specone status` in a terminal:

<!-- source: docs/examples/tasks-run.txt -->

```text title="CLI output"
ID         STATE  LANE  TESTED  WAITING FOR
CSVEXPORT  draft  full  1/2     none
```

- `STATE`: the step the spec is in ([all states](concepts.md#states)).
- `LANE`: `full` or `quick` ([below](#small-changes-the-quick-lane)).
- `TESTED`: how many ACs a test names.
- `WAITING FOR`: what the spec waits for, such as `approval`.

`specone next` shows only the next step.

## Continue a stopped build

Give the ID to the same command:

```text
/specone:spec CSVEXPORT
```

It goes on at the step where it stopped, also in a new session. To continue on
another computer, commit and push first
([how](troubleshooting.md#continue-on-another-machine)).

## Change a spec you already approved

Approved ACs are frozen. To change one, name the spec and the change in plain
words:

```text
Change the spec CSVEXPORT: the file must also have a total line
```

The agent edits the ACs and shows them, and you approve again. Then it builds
the change, tests first. For a spec that is `done`, you can also type
`/specone:spec CSVEXPORT`; the agent asks what should change.

If you edit an approved AC by hand, `specone validate` reports
`approval_stale` until the spec is approved again. To cancel, rename or split
a spec, see [everyday situations](troubleshooting.md#everyday-situations).

## Small changes: the quick lane

The agent picks a lane for each spec and tells you which:

- **Quick:** no plan and no separate spec review, and one reviewer instead of
  two. You still approve the ACs, and the tests must still fail first. By
  default a quick spec has at most 2 ACs, 1 app and 3 changed files, and adds
  no package.
- **Full:** everything else.

If a quick change grows past the limits, it moves to the full lane. You can
change the limits under `[quick]` in
[the settings](guide.md#optional-settings).

## Decide on a finding

An open `blocker` or `major` review finding stops the work. The agent fixes
what it can. If you decide not to fix one, waive it with a type and a reason:

```text
/specone:waive CSVEXPORT F2 false-positive the value is already escaped
```

The types are `false-positive` (the finding is wrong), `accepted-risk` (it is
real, and you accept the risk) and `wont-fix` (it is real, and you will not fix
it). The reason is saved in `review.sarif` and shows in the pull request text.
Outside Claude Code, waive it in a terminal:

```sh
specone findings waive CSVEXPORT F2 --type false-positive --reason "the value is already escaped"
```

## Work on several features at once

Use one git worktree for each spec. `specone status` and `specone next <ID>`
show the build folder, branch, tool and last activity. A build that looks
stalled may still be running, so check with its owner first. Then take it over:

```sh
specone handoff CSVEXPORT --takeover --by Codex
```

This records the previous owner in local history and writes a handoff note.
Warnings do not stop the work. Separate clones do not share this history.
