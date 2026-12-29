# Review pull requests

specone can add three checks to a GitHub repository. Use one or all of them.

| Check | What it finds | Needs an LLM key |
|---|---|---|
| [Pull request check](#pull-request-check) | Broken specs and ACs with no test | No |
| [Review Action](#ai-review-of-each-pull-request) | Code that does not match the ACs | Yes, for the AI part |
| [Weekly dependency check](#weekly-dependency-check) | Packages with known vulnerabilities | No |

If your terminal does not find `specone`, see
[CLI commands](commands.md#cli-commands).

## Pull request check

Run this once in the project, then commit the new file:

```sh
specone init --pr-check
```

It writes `.github/workflows/specone-check.yml`. On each pull request, and
from the "Run workflow" button, it runs `specone validate --require-tests`.
The job fails when a spec is broken or an AC has no test:

<!-- source: docs/examples/tasks-run.txt -->

```text title="CLI output"
specs/features/csvexport/spec.md:25: error untested_ac: CSVEXPORT-AC02 has no test that mentions it
  hint: Add a test whose name or comment contains CSVEXPORT-AC02.
1 error(s), 0 warning(s) in 1 spec(s)
```

- The workflow needs only `contents: read`.
- `/specone:init` also asks about this check, together with the weekly one. A
  no is saved as `[ci] pr_check = false` (`specone init --no-pr-check`).
- An existing file is never changed. To update it, delete it and run
  `specone init --pr-check` again.
- To block a merge, make the job a required check in your GitHub branch rules.

This check also fails for a draft spec, which has no tests yet. If you merge
draft specs, for example in
[a spec pull request](guide.md#in-a-team-someone-else-approves-the-spec-engineers-build),
write your own job that reports untested ACs as errors only from the build on.
The command and a full job are in [Install: CI](install.md#ci).

## AI review of each pull request

The review Action is free and runs in your own GitHub Actions with your own
LLM key. It says which ACs the change touches, whether they are tested, and
where the code and the spec disagree.

It sends the spec with its ACs, the spec's changed code, the linked tests and a
summary of your stack to your LLM provider. Files with secret names are left
out, and values that look like secrets are masked
([what the model sees](https://github.com/visieai/specone/blob/main/review/README.md#what-the-model-sees)).

1. In your repository settings, add the secret `SPECONE_REVIEW_API_KEY` and
   the variable `SPECONE_REVIEW_LLM_MODEL`. The default provider is Anthropic;
   for an OpenAI-compatible one, also set `llm-provider: openai` in the
   workflow.
2. Copy the workflow from the
   [review Action's README](https://github.com/visieai/specone/blob/main/review/README.md#quick-start).
3. Open a pull request.

The Action posts one review with a table of ACs and comments on the lines. For
each comment, fix the code, resolve the thread to accept it, or reply
`/specone waive <reason>`. Accepting and waiving need write access to the
repository. Without a key, it still runs the checks that need
no LLM.

These inputs matter most
([all inputs](https://github.com/visieai/specone/blob/main/review/README.md#inputs)):

| Input | Default | What it does |
|---|---|---|
| `fail-on` | `blocker` | The lowest severity that fails the job, or `never` |
| `min-severity` | `major` | The lowest severity posted as a comment on a line |
| `budget-usd` | `1.00` | The most one run may spend, for a model with a known price. With `llm-provider: openai`, a run may pass it by one call |
| `correctness` | `false` | Also look for likely bugs |

For a model with no known price, only `max-input-tokens` limits the spend.

Pull requests from forks need a setup with two workflow files
([how](https://github.com/visieai/specone/blob/main/review/README.md#fork-pull-requests)).

## Weekly dependency check

```sh
specone init --audit-schedule
```

It writes `.github/workflows/specone-audit.yml`. Every Monday, and from the
"Run workflow" button, it runs `specone audit`. It keeps one open issue labeled
`specone-audit` with the advisories; with none, it closes that issue.

- It needs only the job's `GITHUB_TOKEN` (`contents: read`, `issues: write`).
- It is free in public repositories and uses Actions minutes in private ones.
- GitHub pauses scheduled workflows in a public repository after 60 days
  without activity. Turn it on again on the repository's Actions tab.
- `/specone:init` asks about it once in a GitHub project; the automatic first
  setup does not. A no is saved as
  `[audit] schedule = false` (`specone init --no-audit-schedule`).
- To update the workflow after upgrading specone, delete the file and run
  `specone init --audit-schedule` again.
- A Go project with private modules must add `GOPRIVATE: <patterns>` to the
  `env` of the workflow's "Check dependencies" step. Without it, the private
  module paths are sent to OSV.

To check dependencies on every pull request too, see
[Security](security.md#run-it-on-every-pull-request).
