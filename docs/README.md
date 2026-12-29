# specone documentation

## For users

- [Docs site](https://visieai.github.io/specone/): the user pages below,
  built from this folder, with search
- [README](../README.md): what specone is, in short
- [Quick start](quickstart.md): from installed to a done spec
- [Concepts](concepts.md): the terms the CLI shows
- One page for each task: [Build a feature](build-a-feature.md),
  [Fix a bug](fix-a-bug.md), [Existing projects](existing-project.md),
  [Review pull requests](review-pull-requests.md) and
  [Project knowledge](knowledge.md)
- [How it works](guide.md): spec-driven development with AI agents, one page
- [Install](install.md): quick install, then the Claude Code plugin, uv,
  pipx, a team submodule, Windows, each AI tool, CI, Spec Kit and Superpowers
- [Use cases](USE_CASES.md): seven jobs and two everyday tasks
- [CLI package README](../plugin/cli/README.md): how to install the
  `specone` command on its own, and your first commands
- [Review Action](../review/README.md): a free review of each pull request
  against your specs
- [Spec format](spec-format.md): version 1 of the open spec format, its
  [JSON Schema](schemas/spec-format-1.schema.json) and the commit format
- [Commands](commands.md): every `specone` command and skill
- [Stability](contract.md): the public contract, what semver covers
- [Security](security.md): what `specone audit` checks and how to
  run it on every pull request
- [Troubleshooting](troubleshooting.md): common setup problems and fixes
- [FAQ](faq.md): common questions
- [Comparison](comparison.md): specone next to similar tools
- [JSON output](cli-json.md) and the [JSON schemas](schemas/): for
  scripts and CI jobs that read `specone --json`
- [Security policy](../SECURITY.md), [Code of Conduct](../CODE_OF_CONDUCT.md)
  and [Changelog](../CHANGELOG.md)

## For developers

- [Contributing](../CONTRIBUTING.md): setup, `make check`, rules, layout
- [Project brief](PROJECT_BRIEF.md): what specone is and how it works
- [Roadmap](ROADMAP.md): the phases
- [Progress](PROGRESS.md): where we are now and what is next
  (older: [v0.24 to v0.32](archive/PROGRESS-v024-v032.md),
  [history up to 2026-12-11](archive/PROGRESS-history-2026-12.md))
- [Decisions](decisions/README.md): the index of accepted decisions. A newer
  decision overrides older text. The review Action's own early decisions are
  in [decisions/review](decisions/review/). Number 0052 was withdrawn and is
  not used.
- [Proposals](proposals/): changes waiting for the owner (D0034)
- [Research](research/): tools compared, plugin formats, review research
- CLI design: [plugin/cli/ARCHITECTURE.md](../plugin/cli/ARCHITECTURE.md);
  review Action design: [review/ARCHITECTURE.md](../review/ARCHITECTURE.md)
- Plugin layout: [plugin/README.md](../plugin/README.md)
- Review Action history: [brief](review/PROJECT_BRIEF.md),
  [roadmap](review/ROADMAP.md) and [progress](review/PROGRESS.md), written
  before the Action moved into this repo
- [Pilot notes](pilot-notes.md): what we learned on real projects
- [Detailed development log before 0.1.0](history/changelog-before-0.1.0.md):
  the step-by-step log we kept while we built 0.1.0
- Evaluations: [evals/README.md](../evals/README.md)

Some older documents (decisions, research, proposals, history) use the
old name fspec. They also use commands that we later removed or renamed.
specone is the same product under a new name; see
[D0037](decisions/0037-rename-to-specone.md).
