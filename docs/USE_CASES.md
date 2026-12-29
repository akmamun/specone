# specone use cases

specone does seven specific jobs. It also helps with two everyday tasks:
seeing where your specs stand and approving in a team. If a request fits
none of them, it is probably not specone's job (see "Not for" at the end).
Each section says when to use it, the steps, the command and where to read
more.

It works on Linux, macOS and Windows, in Claude Code and in other AI tools
that read skills. See [supported AI tools](install.md#supported-ai-tools)
for the list and the status of each tool.

> **What "verify is green" means:** `specone validate --require-tests`
> passes, `specone testrun <ID> --phase verify` passes, and no review
> blocker is open.

## 1. Set up an AI agent with real facts about my project

**When:** you start using AI agents on an existing repo, or after big
dependency upgrades.

**Steps:**

1. Run your first `/specone:spec` or `/specone:fix`; it sets the project up.
2. specone finds each app and its kind (backend API, frontend web, docs),
   the exact runtime and library versions with the file each came from,
   and the test, lint and typecheck commands (or one `check` command).
3. It drafts short knowledge notes from the real code, with sources.
   Nothing is invented.
4. You confirm the stack in one step. From then on, agents stop using APIs
   that do not exist in your versions.

**Command:** `/specone:init` sets it up again or changes settings.

**More:** [existing projects](existing-project.md) and [what the agent
does](guide.md#what-the-agent-does)

## 2. Add a feature, safely

**When:** you have a feature, small or large, such as "Users can filter
notes by tag."

**Steps:**

1. Run `/specone:spec <idea>`. specone asks only what it cannot find in
   the project and writes a short spec with acceptance criteria (ACs).
2. You approve the ACs. After that, it works on its own until the spec is
   done.
3. A small change takes the quick lane (no plan, one reviewer); a larger
   one gets a plan and a spec review first.
4. You get tests that failed first and pass now, a review and a PR
   description. To link your issue tracker, add `ticket: PROJ-123` to the
   spec.
5. It is done when verify is green (see the note at the top).

**Command:** `/specone:spec <idea>`; `/specone:spec <ID>` resumes a stopped
run.

**More:** [build a feature](build-a-feature.md)

## 3. Check my existing spec workflow's output

**When:** your team already uses Spec Kit or Superpowers, and the AI says
"done". (`specone adopt` reads only these two tools.)

**Steps:**

1. Run `specone adopt` to give their scenarios and plan tasks AC IDs.
2. Run `specone validate --require-tests <ID>`, or let the integration
   run it for you. With Spec Kit, run `/speckit.specone.verify` after
   `/speckit.implement`. With Superpowers, the plugin's hook adopts each
   plan as it is written.
3. Read the answer, which code checked, not the AI. Is every acceptance
   criterion named by a test? Is anything blocking?
4. It is done when `specone validate --require-tests` passes, or it lists
   exactly which AC is untested or which blocker is open. Untested
   Superpowers plan tasks also show in `/specone:status` and in CI.

**Command:** `specone adopt`, then `specone validate --require-tests <ID>`

**More:** [Spec Kit and Superpowers](install.md#spec-kit-and-superpowers)

## 4. Fix a bug so it stays fixed

**When:** you have a bug report, such as "Password reset link still works
after it was used."

**Steps:**

1. Run `/specone:fix <problem>`.
2. specone writes the right behavior as an AC.
3. It writes one test that reproduces the bug and records it failing.
4. It fixes the code. The same test now passes, and from then on it guards
   against the bug.

**Command:** `/specone:fix <problem>`

**More:** [fix a bug](fix-a-bug.md) and [what you do](guide.md#what-you-do)

## 5. Check my project's security, code and dependencies

**When:** before a release, with no spec needed: "Is this project safe to
ship?"

**Steps:**

1. Run `/specone:security`, or name one folder.
2. You get one SARIF report with code issues and known vulnerabilities in
   the exact dependency versions you use (OSV), each with a severity and a
   suggested fix.
3. Pick the ones to fix. They go through the `/specone:fix` flow (spec,
   failing test, fix). If a problem cannot be tested, it is fixed directly
   and marked `Untested`.
4. It is done when you get the counts of found, fixed and waived problems,
   and every waiver has a reason.

**Command:** `/specone:security [folder]`

**More:** [security](security.md)

## 6. Block untested work in CI

**When:** a team lead wants a check on every pull request.

**Steps:**

1. Run `specone init --pr-check`, which writes the workflow. Or add
   `specone validate --require-tests --from-state implementing` to your own
   CI job, which allows draft specs.
2. With Spec Kit or Superpowers, run `specone adopt --check` first, so a
   source change that was never adopted fails the check.
3. The check fails when a spec is malformed, an AC has no test, a test
   cites an AC that does not exist, approved ACs changed without
   re-approval, or adopted files changed without `specone adopt`.
4. It is done when the CI check is green.

**Command:** `specone init --pr-check`

**More:** [pull request check](review-pull-requests.md#pull-request-check) and
[CI setup](install.md#ci)

## 7. Review each pull request against the specs

**When:** your team wants a reviewer that knows the ACs, on every pull
request in GitHub Actions.

**Steps:**

1. Add the free specone review Action with your own LLM API key.
2. On each pull request it says which ACs the change touches, which are
   tested, and where code and spec disagree (likely bugs too, if you turn
   that on).
3. Checks that need no LLM run even without a key. The Action is free,
   with no paid tier.
4. It is done when the review is posted on the pull request and the check
   passes at the severity you set (`fail-on`).

**Command:** none to type; the Action runs on each pull request.

**More:** [review pull requests](review-pull-requests.md) and
[the review Action's README](https://github.com/visieai/specone/blob/main/review/README.md)

## 8. See status

**When:** you want to know where each spec stands and what waits for you.

**Steps:**

1. Run `/specone:status`.
2. Read each spec's state and what it needs next.
3. Fix each problem it lists, using the fix it shows.
4. Run the next step it names, such as resuming a spec with
   `/specone:spec <ID>`.

**Command:** `/specone:status`, or `specone status` in a terminal.

**More:** [read the status table](build-a-feature.md#see-where-you-are) and
[states](concepts.md#states)

## 9. Approve in a team

**When:** another person should confirm the ACs. For example, the
requirements come from a client, or the feature is high risk.

**Steps:**

1. Set `[reviewers] spec = "developer"` in `.specone/config.toml` once.
2. Someone runs `/specone:spec <idea>`, commits the spec folder on a branch
   and opens a spec pull request.
3. A teammate who is not the author reviews the ACs and approves the pull
   request on GitHub.
4. The owner runs `/specone:approve` (or `specone approve` in a terminal),
   commits the changed `state.json`, and the spec pull request is merged.
5. An engineer runs `/specone:spec <ID>` on the updated `main` to build it
   in a second pull request.

**Command:** `specone approve <ID>`; only a person starts it.

**More:** [team workflow](guide.md#in-a-team-someone-else-approves-the-spec-engineers-build)

## Not for

- Big multi-team planning with personas and sprints (use BMAD).
- Splitting work into parallel worktrees (use Spec Kitty).
- Replacing your spec tool: specone works next to it.
- Judging whether a test really checks its AC. The CLI checks that a test
  names each AC and was seen failing, then passing. The review step and you
  judge the rest.
- Deploying or merging: specone never does these. It never pushes without
  your yes (`specone pr`).
