# Comparison

This page compares specone with GitHub Spec Kit, OpenSpec and Kiro, as of
2026-12-25. Facts about the other tools come only from their own docs (see
[Sources](#sources)). Where their docs say nothing, the table says so. For a
short version, read the README section
[How specone fits with other spec tools](https://github.com/visieai/specone#how-specone-fits-with-other-spec-tools).

| | specone | Spec Kit | OpenSpec | Kiro |
|---|---|---|---|---|
| What it is | Python CLI, Claude Code plugin and a GitHub Action for PR review | Open-source CLI (`specify`) plus slash commands in your coding agent | CLI (npm or Homebrew) plus skills in your AI tool | Commercial agentic IDE, plus CLI, web and mobile apps |
| License | MIT | MIT | MIT | Not stated in its docs |
| AI tools supported | Claude Code (verified); Codex and Copilot (integration files verified); other tools that read skills ([list](install.md#supported-ai-tools)) | 41 coding-agent integrations | 30+ AI tools | Its own Auto agent or a chosen model; other external agents not stated in its docs |
| Spec files | `specs/features/<id>/spec.md` with `state.json`; settings in `.specone/` | `.specify/` folders; per-feature paths not stated in its docs | `openspec/changes/<name>/` with proposal, specs, design and tasks; finished changes move to an archive folder | requirements.md (or bugfix.md), design.md, tasks.md; folder not stated in its docs |
| Approval step | A person approves the acceptance criteria; a changed AC needs approval again | Guidance to review each result; no formal gate stated in its docs | You review the plan before code; no formal approval step stated in its docs | A Review step on each document per phase; Quick Spec skips it |
| Test per criterion checked by code | Yes: each AC needs a test that was seen failing, then passing | Not stated in its docs | Not stated in its docs | Not stated in its docs; its docs describe a separate, IDE-only property-based "Correctness" feature |
| PR review | Free review Action that checks each pull request against the specs, with your own LLM key | Not stated in its docs | Not stated in its docs | Not stated in its docs |
| Cost | Free, no paid tier | Free, open source | Free, open source (Stores in beta) | Free tier (50 credits a month); paid Pro tiers from US$20 per user a month |

## What the others do that specone does not

- **Spec Kit:** a project "constitution", a "converge" loop, and extension
  hooks, presets and workflows.
- **OpenSpec:** change proposals that are archived into the specs, an
  explore step before proposing, and cross-repo "Stores" (beta).
- **Kiro:** steering files, hooks, parallel task "waves" and "Analyze
  Requirements".

## Sources

- Spec Kit: https://github.com/github/spec-kit and https://github.github.io/spec-kit/ (read 2026-12-25)
- OpenSpec: https://github.com/Fission-AI/OpenSpec (read 2026-12-25)
- Kiro: https://kiro.dev/docs/specs/ and https://kiro.dev/pricing/ (read 2026-12-25)
- specone: this repository ([README](https://github.com/visieai/specone))
