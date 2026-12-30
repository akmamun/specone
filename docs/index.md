# specone documentation

<img src="assets/logo.png#only-light" alt="specone" width="420">
<img src="assets/logo-dark.png#only-dark" alt="specone" width="420">

specone brings spec-driven development to AI coding agents. You approve a
short spec. Then the CLI, not the AI, checks that every acceptance criterion
has a test that [failed first and passes now](concepts.md#red-and-green-runs).

New here? Start with the [Quick start](quickstart.md). It takes you from
an installed specone to your first done spec.

## Install

In Claude Code, install the plugin once:

```text
/plugin install specone --marketplace visieai/specone#dist
```

Other agents install the CLI as [Install specone](install.md) shows, then
run `specone init --tools <name>` once in the project.

## First command

Describe a feature in one line, and specone takes it from spec to tested
code:

```text
/specone:spec Users can reset their password by email
```

Every install option: [Install](install.md). Every skill and CLI command:
[Commands](commands.md).

## Choose a task

| I want to | Page |
|---|---|
| Build a feature, step by step | [Build a feature](build-a-feature.md) |
| Fix a bug and keep it fixed | [Fix a bug](fix-a-bug.md) |
| Add specone to a project I have | [Existing projects](existing-project.md) |
| Find security problems | [Security](security.md#run-the-security-check) |
| Check each PR on GitHub | [Review pull requests](review-pull-requests.md) |
| Let another person approve | [Team workflow](guide.md#in-a-team-someone-else-approves-the-spec-engineers-build) |
| Teach agents my project's rules | [Project knowledge](knowledge.md) |
| Change a setting | [All settings](guide.md#optional-settings) |
| Upgrade specone | [Upgrade](install.md#upgrade) |

For an overview of what specone is and why it exists, read the
[README on GitHub](https://github.com/visieai/specone#readme).
