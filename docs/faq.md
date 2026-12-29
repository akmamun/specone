# FAQ

## Do I need Claude Code?

No. Claude Code gets the full plugin, with hooks and helper agents. Codex,
Copilot and other AI tools that read skills get the same workflow skills.
Approve and waive are Claude Code commands. In other tools, you run the CLI
command in a terminal, such as `specone approve`. See
[supported AI tools](install.md#supported-ai-tools).

## Which AI tools work?

Claude Code is verified end to end. Codex and Copilot have their
integration files verified. Several other tools are compatible. For the full list
and the status of each tool, see [supported AI tools](install.md#supported-ai-tools).

## Does specone send my code anywhere?

specone sends no telemetry. Your code goes only where you send it. For
example, `specone pr` pushes the spec branch to your own remote after you say
yes. The dependency audit sends package names and versions to OSV. The daily
update check sends no project data. The review Action sends the pull request
diff to the LLM provider whose key you give it. See
[network use](install.md#network-use).

## How do I upgrade?

Each install method has its own steps. After you upgrade, run specone's
setup once in each project. See [upgrade](install.md#upgrade).

## Can I use it on an existing project?

Yes, that is the usual case. The first `/specone:spec` or `/specone:fix`
reads your project and records its stack and test commands. You confirm
them. See [existing projects](existing-project.md) and the
[use cases](USE_CASES.md).

## Can I use it with Spec Kit or Superpowers?

Yes. specone works next to them and does not change their files.
`specone adopt` gives their scenarios and plan tasks AC IDs.
`specone validate` then shows which ones have no test. See
[Spec Kit and Superpowers](install.md#spec-kit-and-superpowers).

## What if I disagree with a review finding?

Waive it. Give a reason type (false positive, accepted risk or won't fix)
and your reason. Only a person can waive: use `/specone:waive` in Claude Code
or `specone findings waive` in a terminal. See
[decide on a finding](build-a-feature.md#decide-on-a-finding) and
[commands](commands.md#skills).

## How do I remove specone?

Uninstall the plugin or the CLI. If you want, also remove specone's files
from the project. See [remove](install.md#remove).
