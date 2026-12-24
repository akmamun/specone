# FAQ

## Do I need Claude Code?

No. Claude Code gets the full plugin, with hooks and helper agents. Codex,
Copilot and other AI tools that read skills get the same workflow skills.
Approve and waive are Claude Code commands; in other tools you run the CLI
command in a terminal, such as `specone approve`. See
[supported AI tools](install.md#supported-ai-tools).

## Which AI tools work?

Claude Code is verified end to end. Codex and Copilot have their
integration files checked, and several other tools are compatible. The list
and the status of each tool: [supported AI tools](install.md#supported-ai-tools).

## Does specone send my code anywhere?

specone sends no telemetry. Your code goes only where you ask: for example,
`specone pr` pushes the spec branch to your own remote after you say yes.
The dependency audit sends package names and versions to OSV, and the daily
update check sends no project data. The review Action sends the pull request
diff to the LLM provider whose key you give it. Details:
[network use](install.md#network-use).

## How do I upgrade?

Each install method has its own steps, then you run specone's setup once in
each project. See [upgrade](install.md#upgrade).

## Can I use it on an existing project?

Yes. That is the usual case. The first `/specone:spec` or `/specone:fix`
reads your project and records its stack and test commands, and you confirm
them. See the [use cases](USE_CASES.md).

## Can I use it with Spec Kit or Superpowers?

Yes. specone works alongside them and does not change their files.
`specone adopt` gives their scenarios and plan tasks AC IDs, and
`specone validate` shows which have no test. See
[Spec Kit and Superpowers](install.md#spec-kit-and-superpowers).

## What if I disagree with a review finding?

Waive it with a reason type (false positive, accepted risk or won't fix) and
your reason. Only a person can do this: `/specone:waive` in Claude Code, or
`specone findings waive` in a terminal. See [commands](commands.md#skills).

## How do I remove specone?

Uninstall the plugin or the CLI, then, if you want, take specone's files out
of the project. See [remove](install.md#remove).
