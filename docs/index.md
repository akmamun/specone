# specone documentation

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

For an overview of what specone is and why it exists, read the
[README on GitHub](https://github.com/visieai/specone#readme).
