---
id: DOCS-SITE-TIDY
title: A shorter README and an easier docs site
status: active
owner: akmamun
app: cli
code: [README.md, mkdocs.yml, docs/index.md, docs/quickstart.md, docs/install.md, docs/security.md, docs/commands.md, docs/guide.md, docs/concepts.md, plugin/cli/tests/]
tests: []
depends_on: [DOCS-SITE, DOCS-SITE-MORE, DOCS-PLAIN, README-SECURITY, SECURITY-CLAIMS, OWNER-INPUT]
last_reviewed: 2026-12-29
---

# A shorter README and an easier docs site

## Purpose

The README has 2,500 words. The READMEs of GitHub Spec Kit and OpenSpec
have about 1,000 to 1,300 and send details to their docs site. Ours still
has a stale "What's new in v0.32" section, a long security section with a
sample report, and three small sections on settings, security and
privacy. The docs site (`https://visieai.github.io/specone/`) opens on a
list of links that repeats the sidebar. It has 10 top-level menu items
with long labels and uses none of MkDocs Material's built-in navigation
features. It shows an internal file path inside every Quick start output
block, and its 7-column tools table scrolls sideways on a phone.

This spec trims the README to at most 1,200 words. Details move to the
docs pages that own them. The README keeps what specone is, install,
quick start, a short example, the "Where you type what" table, a short
how-it-works paragraph, security and privacy, and links. It also keeps
the short sections that approved ACs pin. The site takes the shape of the
uv and Material sites. The home page shows what specone is, how to
install it and the first command. A short menu starts with "Get started".
Pages get previous and next links, search highlight, callout boxes,
titled output blocks and an edit link. All of it uses MkDocs Material
9.8.2, already pinned.

## Users and scenarios

- A new user opens the README on GitHub and finds install, quick start
  and the example without scrolling past reference text.
- A visitor opens the docs site home page and learns what specone is, how
  to install it and the first command, without a click.
- A reader goes from Quick start to Concepts to the Guide with the
  "Next" link at the bottom of each page.
- A phone user reads the tools table on the Install page without
  scrolling sideways.
- A reader sees a typo and opens the page source on GitHub with the edit
  button.

## Requirements

- When a person reads the README, the system shall show only the overview,
  the "What you can do" table (one row per task, with its docs page and
  command), install and quick start, a short example, the "Where you type what"
  table, a short how-it-works paragraph, security and privacy, links, and
  the short sections approved ACs pin, each linking the docs page with the
  details.
- When a fact leaves the README, the system shall keep it on the docs page
  that owns it.
- When a person opens the docs site home page, the system shall show what
  specone is, the install line and the first command.
- When a person uses the docs site, the system shall show a short menu
  that starts with "Get started", previous and next links, highlighted
  search terms and an edit link on each page.
- When `install.md` shows the Claude Code-only note or `security.md` shows
  what the hook does not stop, the system shall show it as a callout box.
- When the docs workflow builds the site, the system shall pass
  `mkdocs build --strict`.

## Acceptance criteria

### DOCS-SITE-TIDY-AC01: The README drops "What's new" and merges three small sections

- **Given** `README.md`
- **When** a test reads its `##` headings and links
- **Then** it has no "What's new in v<version>" heading and no
  `#whats-new-in-v...` link; the release notes stay in `CHANGELOG.md`,
  which "Learn more" links
- **And** "Optional settings", "Security and performance" and "Privacy"
  are replaced by one `## Security and privacy` section of at most 8
  non-empty lines that says: the hook is a safety net, not a sandbox;
  specone has no runtime dependencies, pushes only after your yes and
  never merges or deploys; it sends no telemetry; it checks GitHub for a
  release at most once a day, `specone audit` asks OSV and the review
  Action sends the diff to your LLM provider; and it links
  `docs/install.md#secret-files`, `docs/security.md`, `SECURITY.md`,
  `docs/security.md#performance`, `docs/install.md#network-use`,
  `docs/install.md#one-person-uv-or-pipx` for turning the update check
  off (where `SPECONE_NO_UPDATE_CHECK=1` and `[updates] check = false`
  already are) and `docs/guide.md#optional-settings`
- **And** every README link to `#privacy`, `#optional-settings` or
  `#security-and-performance` now points to `#security-and-privacy`
- **And** the Contents list, from `**Contents:**` to the next blank line,
  is at most 3 source lines and links only headings that exist

### DOCS-SITE-TIDY-AC02: The README Commands section keeps only the table and pinned lines

- **Given** the `## Commands` section of `README.md`
- **When** a test reads it
- **Then** it keeps the `### Where you type what` heading and its table,
  so the `#where-you-type-what` links from `docs/commands.md`,
  `docs/guide.md` and `docs/troubleshooting.md`, and the `#commands` link
  from `docs/contract.md`, still land
- **And** it keeps, as plain paragraphs: the line naming the Codex skills
  `$specone-spec`, `$specone-fix`, `$specone-status`, `$specone-help`,
  `$specone-security` and `$specone-init` (CODEX-COMMAND-DISCOVERY-AC01);
  the `specone --help` groups line with **you use** (`init`, `status`,
  `validate`, `audit`), **you decide** (`approve`) and **used by the
  skills** (COMMAND-CONSISTENCY-AC04, FINISH-TOUCHES-AC03); the sentence
  that `--by "<name>"` approves under another name (APPROVE-BY-DEFAULT-AC01);
  and a link to `docs/commands.md`
- **And** it has no `### In your AI tool` or `### In a terminal and CI`
  heading, no one-row Codex and Claude Code table, and no launcher path
  paragraph; `docs/commands.md` gains one line naming
  `.specone/bin/specone` (Windows `.specone/bin/specone.cmd`) for use
  without `specone` on PATH, and its "Skills" section gains the line that a
  stopped run (a question, your approval) goes on with the same command
- **And** the section is at most 20 non-empty lines

### DOCS-SITE-TIDY-AC03: The README security check is short; its details move to docs/security.md

- **Given** the `## Security check` section of `README.md` and
  `docs/security.md`
- **When** a test reads them
- **Then** the README section still comes after `## Quick start` and
  `## Commands`, is at most 8 source lines from its heading to the next
  `##` heading, and holds: `/specone:security [folder]`,
  `$specone-security` and "ask for the skill `specone-security`"; "whole
  project or one folder" and "dependency check is always project-wide";
  "read-only by tool limits in Claude Code" and "by instruction in Codex"
  (SECURITY-CLAIMS-AC01); that dependencies are checked against OSV; the
  one "What it does not check" bullet SECURITY-COVERAGE-AC04 pins; and a
  link to `docs/security.md#run-the-security-check`
- **And** `docs/security.md` has a new `## Run the security check`
  section, placed before "What the audit checks", that holds the moved
  README text: every fact and required string of README-SECURITY-AC02
  (Code, Dependencies, Fixes, Weekly with its link to
  `https://github.com/visieai/specone#check-every-pull-request`, Limits)
  and the example block of README-SECURITY-AC04, unchanged in meaning
- **And** in the moved section, the links README-SECURITY-AC02 makes to
  `docs/security.md` become links within the same page
  (`#what-the-audit-checks` for the lockfile list, `#known-gaps` for the
  limits), and the test there does not require the string
  "docs/security.md"; the README link
  `docs/security.md#run-the-security-check` is the README-SECURITY-AC01
  link to `docs/security.md`
- **And** neither file holds "every vulnerability", "all vulnerabilities"
  or "fully secure"
- **And** the README-SECURITY tests read the moved facts and the example
  from that `docs/security.md` section

### DOCS-SITE-TIDY-AC04: The README quick start and "Why spec-driven" are shorter

- **Given** `README.md`, `docs/install.md` and `docs/quickstart.md`
- **When** a test reads the `## Quick start` and `## Why spec-driven`
  sections
- **Then** `## Quick start` keeps, in this order: the GO-FIXTURE-AC06
  sentence "Python, Node and Go projects are each tested end to end in CI
  on fixture projects"; `### Claude Code` with the one plugin install line,
  one `/specone:spec` sample line and "The first run sets up the project,
  with at most one question"; `### Any other agent` with step 1 (the one
  uv line and the pipx link), step 2 (the `specone init --tools codex`
  block and at most 2 sentences after it: a plain `specone init` finds the
  agents; follow the steps it prints, then commit what it created) and
  step 3 in one sentence naming `$specone-spec Add CSV export for the
  current report` for Codex and "use the skill specone-spec" for other
  agents (CODEX-SIMPLE-AC01); the one "Per-agent notes" paragraph linking
  `docs/install.md#supported-ai-tools` (REMOVE-UNUSED-AC04); the
  `$specone-help all` line (CODEX-COMMAND-DISCOVERY-AC01); the
  "**Upgrading?**" bullet (INSTALL-DIST-AC01, with the
  COMMAND-CONSISTENCY-AC04 upgrade sentence) and the "**No AI tool?**"
  bullet (DOCS-GAPS-AC01), unchanged; and one line linking
  `docs/install.md#team-git-submodule` (team),
  `docs/install.md#pin-a-version` (pinned version),
  `docs/install.md#windows` and `docs/install.md#remove` (uninstall)
- **And** it has no `### Other ways to install` heading, no "A team?" or
  "Stay on one release?" bullet, no step-3 table and no approve-paste
  note, and the section is at most 230 words
- **And** the moved detail has one home each: `docs/install.md` "Quick
  install", which already says that init finds the agents and adds its
  `AGENTS.md` section at the end, gains: check the detected stacks and test
  commands, fix warnings, run `specone stack detect --write --confirmed`,
  fill the TODO notes in `.specone/knowledge/`, commit what init created
  (skills folder included), and the absolute GitHub link to
  `plugin/cli/src/specone/templates/AGENTS.md`; `docs/quickstart.md` "2.
  Start a feature" gains: you can also describe the feature in plain words
  and specone usually picks it up (use `/specone:spec` to be sure), in
  Codex plain words work even for advanced steps, and Codex lists the
  skill under `/skills`; the approve-paste note is the AC11 list line
  "paste the code span starting with `!`"; the plugin marketplace note is
  `docs/install.md#claude-code-plugin`
- **And** `## Why spec-driven` keeps SMOKE-DOCS-AC04 as approved (right
  before `## How specone fits with other spec tools`, the `**Why:**` link,
  bullets naming its five points) and has at most 5 bullets; the dropped
  points ("what" before "how", work in steps, not one prompt) move to
  `docs/guide.md` "The idea" as one sentence

### DOCS-SITE-TIDY-AC05: The README is at most 1,200 words and keeps every pinned line

- **Given** `README.md`
- **When** a test counts its words as the DOCS-PLAIN word count does
  (`len(text.split())`, code blocks and tables included)
- **Then** it has at most 1,200 words (2,500 before; the pinned lines
  below are about 870 of them)
- **And** these lines stay, with the meaning SECURITY-CLAIMS made exact:
  "Only you should approve." with the hook forms and "the pull request
  diff ... is the control"; the `**Secrets stay out:**` line (bullet or
  paragraph) keeping, in one sentence with no period before it, "in the
  tools that have it, a hook refuses agent calls that name keys,
  credentials and token files", then "not a sandbox" and a
  `([details](docs/install.md#secret-files)` link (SECRET-LIST-AC09 too), "keys, credentials and token files" and "not a
  sandbox"; "CLI refuses to mark a spec done without its proof" and "pull
  request diff shows a changed proof file"; no line says "Only you can
  approve.", "agents never open keys" or "a done guard the agent cannot
  skip"
- **And** these other README pins still pass: the CI badge on
  `?event=merge_group` (CI-FAST-AC03) and the Python badge (DOCS-PLAIN-AC03);
  the `**Why:**` line (SMOKE-DOCS-AC04); `**Status:** version <x.y.z>,`
  that `scripts/release.py` bumps; one plugin line and one uv line equal to
  `docs/install.md` (DOCS-PLAIN-AC03, INSTALL-DIST-AC01); `## Requirements`
  with "Python 3.11 or newer", the Claude Code `2.1.275 or later` and
  `2.1.287` versions (DOCS-PLAIN-AC03, NEXT-SUGGEST-AC07); the AC04 Quick
  start lines; the "setup turns on prompt suggestions in Claude Code"
  sentence (COMMAND-CONSISTENCY-AC04); `/specone:approve`
  (OWNER-COMMANDS-AC04); the AC02 Commands lines; the AC03 Security check
  lines; `## Supported AI tools` as REMOVE-UNUSED-AC04 pins it, with a README
  link to `#supported-ai-tools`; `## How specone fits with other spec
  tools` with its `docs/comparison.md` link (DOCS-SITE-MORE-AC06);
  `## Check every pull request` with `--audit-schedule`, "60 days" and the
  pause (SCHEDULED-AUDIT-AC04); `## What you can do` with a table of one row
  per task, each with a link to its docs page and its command; `## Versions` that `docs/contract.md`
  links; and the docs site link
- **And** the README headings that docs pages link stay: `#quick-start`,
  `#where-you-type-what`, `#commands`, `#supported-ai-tools`,
  `#check-every-pull-request`, `#how-specone-fits-with-other-spec-tools`
  and `#versions`

### DOCS-SITE-TIDY-AC06: The site home page shows what, install and first command

- **Given** `docs/index.md`
- **When** a test reads it
- **Then** it has, in this order: one opening paragraph on what specone
  is; a link to `quickstart.md` as the first link after that paragraph; an
  install part with the one Claude Code plugin line, the same as in
  `docs/install.md` and the README, and one sentence that other agents
  install the CLI from `install.md` and run `specone init --tools <name>`;
  one sample `/specone:spec` line; then links to `install.md` and
  `commands.md`, a "Choose a task" table (one row per task, with a link to
  its docs page), and a separate paragraph that links the README on GitHub
  for the overview only
- **And** it has no "On this site" list and no sentence about editing
  `docs/` in a pull request (AC08 adds the edit button)
- **And** it is at most 40 non-empty lines and repeats no `##` heading of
  the README

### DOCS-SITE-TIDY-AC07: The menu starts with "Get started", with short labels and 5 top-level items

- **Given** `mkdocs.yml`
- **When** a test reads its `nav:`
- **Then** the menu is, in this order: Home (`index.md`); Get started:
  Quick start (`quickstart.md`), Install (`install.md`), Concepts
  (`concepts.md`), Use cases (`USE_CASES.md`); Guide: Build a
  feature (`build-a-feature.md`), Fix a bug (`fix-a-bug.md`), Existing
  projects (`existing-project.md`), Review pull requests
  (`review-pull-requests.md`), Project knowledge (`knowledge.md`), How it
  works (`guide.md`), Spec format (`spec-format.md`); Reference: Commands (`commands.md`),
  JSON output (`cli-json.md`), Stability (`contract.md`), Changelog (the
  absolute `CHANGELOG.md` URL of DOCS-SITE-AC02); More: Security
  (`security.md`), Troubleshooting (`troubleshooting.md`), FAQ
  (`faq.md`), Comparison (`comparison.md`)
- **And** every page entry has its short label (`- Label: path`), and
  every relative path names a file under `docs/`
- **And** the menu test reads labels and paths, and `NAV` in
  `test_docs_site.py` is this list

### DOCS-SITE-TIDY-AC08: Built-in Material features, callouts and an edit link are on

- **Given** `mkdocs.yml`
- **When** a test reads it as text
- **Then** `theme.features` lists, besides `content.code.copy` and
  `navigation.sections`: `navigation.footer`, `navigation.top`,
  `search.suggest`, `search.highlight`, `toc.follow` and
  `content.action.edit`
- **And** it sets `edit_uri: edit/main/docs/`; `markdown_extensions` adds
  only `admonition`, the existing `toc`, `tables`, `pymdownx.highlight` and
  `pymdownx.superfences` (with the mermaid fence) stay unchanged, and no
  other `pymdownx` extension (such as `pymdownx.details`) is added
- **And** `plugins:` still lists only `search`, `font: false` stays, no
  new host is named, and `docs/requirements.txt` is unchanged

### DOCS-SITE-TIDY-AC09: Existing callouts become admonitions

- **Given** `docs/install.md` and `docs/security.md`
- **When** a test reads them
- **Then** the install.md "**Only in Claude Code:**" paragraph is a
  `!!! note "Only in Claude Code"` block and the security.md "What the
  hook does not stop" paragraph is a `!!! warning "What the hook does not
  stop"` block, each with the same text as before, indented under it
- **And** each admonition body follows its title line with no blank line,
  so the paragraph the SECURITY-HARDEN-AC05 test finds by blank lines
  still holds the title and the text
- **And** no site page has more than 3 admonitions, and no admonition
  adds text that was not on the page before
- **And** tests that read these paragraphs still pass, with layout
  normalized (they read meaning, not indentation)

### DOCS-SITE-TIDY-AC10: Quick start output blocks are titled "CLI output"

- **Given** `docs/quickstart.md`
- **When** a test reads its fenced output blocks in steps 2 to 5
- **Then** each opens with `` ```text title="CLI output" `` and has no
  `// CLI output, from ...` first line, so copying a block copies only the
  output
- **And** right before each block, an HTML comment
  `<!-- source: docs/examples/<file> -->` names the recorded file, and the
  test checks that every line of the block appears in that file
- **And** the DOCS-SITE-MORE-AC02 test reads the source from that comment

### DOCS-SITE-TIDY-AC11: The Install tools table fits a phone

- **Given** the `## Supported AI tools` section of `docs/install.md`
- **When** a test reads it
- **Then** the one tools table has the 6 columns `Tool`, `--tools` name,
  `Skills folder`, `How to start`, `Support` and `Status`, with no "Owner
  steps" column
- **And** "Owner steps and the guard hook" has a list with one line per
  tool that holds the text the column held: Claude Code "slash command or
  `!`, suggested; guarded"; local Codex CLI and Copilot CLI "paste the code
  span starting with `!`"; other surfaces "run the command in a terminal
  without `!`"; "not guarded" where there is no hook; and every other
  OWNER-INPUT-AC07 fact stays on the page
- **And** the OWNER-INPUT-AC07 and REMOVE-UNUSED-AC04 tests read the
  6 columns and the list

### DOCS-SITE-TIDY-AC12: The docs site still builds strictly

- **Given** the changed `mkdocs.yml` and pages
- **When** the docs workflow (`.github/workflows/docs.yml`) runs on the
  pull request
- **Then** its `mkdocs build --strict` job passes, with every relative
  link and `#anchor` valid (DOCS-SITE-AC03)
- **And** `make check` passes with the updated stdlib docs tests, which
  never run `mkdocs`

### DOCS-SITE-TIDY-AC13: The README example and "How it works" are short

- **Given** `README.md`, `docs/quickstart.md`, `docs/guide.md` and
  `docs/concepts.md`
- **When** a test reads the README sections
  `## Example: one feature, from idea to pull request` and
  `## How it works`
- **Then** the example is one `text` block (the `/specone:spec` line, one
  question with its recommended answer, `yes`, the AC count with
  `/specone:approve PWRESET`, the red and green runs, review, verify and
  the push question), then the SECURITY-CLAIMS approval line, then the
  "setup turns on prompt suggestions in Claude Code" sentence and a link to
  `docs/quickstart.md`; it has no step-4 file tree, no AC Markdown sample
  and no review Action step; the section, from its `##` heading to the
  next `##` heading, is at most 170 words, counted as AC05 counts
- **And** `## How it works` has no stage table and no code block: one
  paragraph of at most 50 words (approved ACs are frozen; agents plan and
  build; the CLI checks that each AC has a test seen failing, then
  passing) linking `docs/guide.md#the-idea` and `docs/concepts.md`, then
  the `**Secrets stay out:**` paragraph as AC05 pins it
- **And** each cut fact has its home: `docs/quickstart.md` "5. Check the
  result" says a done spec leaves these files: `spec.md`, `design.md`
  (full lane only), `state.json`, `review.sarif`, `changes/` and `pr.md`,
  replacing "three files"; the stage table is
  `docs/guide.md` "The idea"; the AC format is
  `docs/spec-format.md#acceptance-criteria`; the review Action report is
  the README "Check every pull request" bullet and `review/README.md`;
  accepting `Next:` with Tab is `docs/guide.md#what-you-do`; frozen ACs and
  "only a person approves" are `docs/concepts.md` "Approval", which gains
  the link to `troubleshooting.md#is-a-human-only-command-or-written-only-by-the-specone-cli`;
  `docs/guide.md` "What the agent does" gains: each step runs in a fresh
  agent until it needs your decision; `docs/concepts.md` "Red and green
  runs" gains: the review and you judge whether a test really checks its AC

### DOCS-SITE-TIDY-AC14: The other README sections are short and end in one link list

- **Given** `README.md` and `docs/guide.md`
- **When** a test reads its `##` sections
- **Then** `## Requirements` has at most 4 bullets with the AC05 pins and
  "No other Python packages"; its `gh` line goes (`docs/install.md#network-use`
  names `gh`) and its network line goes (the AC01 section says it)
- **And** `## How specone fits with other spec tools` is at most 6
  non-empty lines with the AC05 pins and links `docs/comparison.md` and
  `docs/install.md`; its layout and spec-format sentences go
  (`docs/comparison.md` "Spec files" row, `docs/spec-format.md` intro, and
  "frozen by hash" in `docs/concepts.md` "Approval")
- **And** `## Check every pull request` keeps three bullets: In CI links
  `docs/install.md#ci` and names `specone init --pr-check` with a link to
  `docs/install.md#pull-request-check`; Free review links
  `review/README.md`; Weekly keeps the SCHEDULED-AUDIT-AC04 words and links
  `docs/install.md#weekly-dependency-check`; the `specone validate
  --require-tests --from-state implementing` command is only in
  `docs/install.md#ci`
- **And** there is no `## In a team`, `## Support`, `## Contributing` or
  `## License` heading; `## Learn more` is the last section and links the
  docs site, `docs/guide.md`, the team workflow
  (`docs/guide.md#in-a-team-someone-else-approves-the-spec-engineers-build`),
  `docs/troubleshooting.md`, `docs/README.md` (every other doc page),
  `CHANGELOG.md`, GitHub issues, `SECURITY.md` for private security reports,
  `CONTRIBUTING.md` and the MIT `LICENSE`
- **And** the dropped "In a team" text already has its home in
  `docs/guide.md` "In a team" (the default `[reviewers] spec = "self"`
  paragraph); guide.md is unchanged for it

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by DOCS-SITE-TIDY`
  History line written by the build, with no AC text change (D0034):
  - DOCS-SITE-AC02 and DOCS-SITE-MORE-AC01: "the menu is, in this order:
    Home (`index.md`), Install (`install.md`), Get started ..." becomes
    AC07's menu; "`docs/index.md` links to every menu page" (and
    DOCS-SITE-AC02's "links to every other menu page") becomes: links
    Quick start, Install, Commands, the pages of the "Choose a task" table
    and the README (AC06); the sidebar lists every page.
  - DOCS-SITE-MORE-AC02: "one fenced example output block whose first line
    is a comment naming a recorded file" becomes a block titled "CLI
    output" with the source in an HTML comment right before it (AC10).
  - DOCS-PLAIN-AC03: the plugin install line gains one named copy,
    `docs/index.md` (AC06), kept equal to `docs/install.md` by the test.
  - DOCS-PLAIN-AC04: "every heading, link target ... stays, or moves",
    "Every README heading stays, so its anchors keep working" and "these
    sections shrink to a short summary and a link" become: the headings
    AC01, AC02, AC04 and AC14 remove ("What's new in v<version>",
    "Optional settings", "Security and performance", "Privacy", "In your
    AI tool", "In a terminal and CI", "Other ways to install", "In a team",
    "Support", "Contributing", "License") are gone, each README link to
    them points to `#security-and-privacy` or `#learn-more` or is dropped,
    and each removed heading and link target (AC01 to AC04, AC13, AC14, and
    the index link list moving to the menu, AC06) is listed in `MOVES` as
    (page, item) -> (home page, phrase); the test passes a move when the
    home page holds the phrase as a heading, a link target or text, for
    example (README.md, "Privacy") -> (docs/install.md, "## Network use")
    and (README.md, "What's new in v<version>") -> (CHANGELOG.md,
    "## [Unreleased]"); README anchors that are only re-pointed map to
    (README.md, "## Security and privacy") or (README.md, "## Learn more").
  - README-SECURITY-AC01: "at most 30 source lines" becomes at most 8;
    "the `/specone:security` row of the command table stays" is dropped
    (the table goes; AC03 keeps the command forms in the section); "the
    section links to `docs/security.md`" is met by the link
    `docs/security.md#run-the-security-check`.
  - README-SECURITY-AC02 and README-SECURITY-AC04: "the section" holding
    the facts, strings and example becomes `docs/security.md` "Run the
    security check" (AC03); README-SECURITY-AC03 stays in the README.
  - OWNER-INPUT-AC07: "the Supported tools table in docs/install.md has an
    'Owner steps' column" becomes a per-tool list under "Owner steps and
    the guard hook" with the same words (AC11).
- Not amended, kept as approved: SMOKE-DOCS-AC04 (Why spec-driven stays,
  shorter), SECURITY-COVERAGE-AC04 (its bullet stays in the README),
  SECURITY-CLAIMS-AC01, SECURITY-HARDEN-AC05 (AC09 keeps its paragraph),
  COMMAND-CONSISTENCY-AC04, FINISH-TOUCHES-AC03,
  APPROVE-BY-DEFAULT-AC01, CODEX-COMMAND-DISCOVERY-AC01, REMOVE-UNUSED-AC04
  (its column list is the AC11 table), DOCS-SITE-MORE-AC05 (the "Where you
  type what" link still lands).
- Default: the home page shows only the plugin line, not the uv line.
  `scripts/release.py` does not bump `docs/index.md`, so a versioned uv
  line there would go stale; the README and `install.md` keep it.
- Default: the "Support" cells of the tools table stay as they are;
  REMOVE-UNUSED-AC04 and TOOL-LIVE-AC05 pin their facts.
- No `pymdownx.details`: no page uses a folded block (owner choice
  2026-12-27).
- README cap: the owner asked for about 1,000 words "if possible and
  covered properly". The pinned lines AC05 lists are about 870 words; a
  trial draft with every pin and the AC04, AC13 and AC14 cuts measured
  about 1,180, so the cap is 1,200. Going lower means amending more pins
  or dropping the example.
- Security statements may move but never become absolute again; each
  moved statement keeps the tool that enforces it (SECURITY-CLAIMS).
- Kept: the file name `docs/USE_CASES.md` (owner choice 2026-12-27).
- No new dependency, no new MkDocs plugin, no custom CSS, fonts, logo or
  favicon. Tests are stdlib text tests and check meaning, not layout.
- `mkdocs build --strict` runs only in the docs workflow; it is not run
  locally unless the owner approves installing `docs/requirements.txt`.
- Rejected option: also drop "Why spec-driven" (SMOKE-DOCS-AC04 pins it;
  the owner's rule keeps pinned text).
- Non-goals, from the v0.34 docs review: moving the "Where you type what"
  table to `docs/commands.md`, one home for CI and for uninstall in
  `install.md`, the owner-step wording in `faq.md` and `commands.md`,
  dropping the "Live checks" rows, moving troubleshooting how-tos to the
  guide, and renaming `USE_CASES.md`;
  `navigation.tabs`, `navigation.instant`, versioned docs, analytics.

## Glossary

- **Admonition:** a MkDocs callout box (`!!! note "Title"`), here for
  notes and warnings already on the page.
- **Block title:** the `title="..."` option on a fenced code block, shown
  above the block and not copied with it.
- **Edit link:** the pencil button Material shows on each page; it opens
  the page source on GitHub (`edit_uri`).
- **MOVES:** the list in `test_docs_plain.py` of README and site headings
  and links that DOCS-PLAIN-AC04 allows to move or be removed.
- **Launcher path:** `.specone/bin/specone`, the project copy of the CLI
  that init writes.
- **Pin:** an approved AC, and its test, that requires exact text in a
  file.

## Open questions

## Spec review

- 2026-12-27: Findings applied: README cap set to 1,800 words, measured as
  DOCS-PLAIN counts (code included); DOCS-PLAIN-AC04 amend entry quotes the
  heading clauses; AC01 links where the update-check switch is; AC03 says
  how moved security links point within the page; AC04 adds the init
  detail once, to "Quick install"; AC09 keeps the SECURITY-HARDEN-AC05
  paragraph; AC02 names the real contract.md anchor and the launcher line;
  Requirement narrowed; Contents count defined; Glossary terms.
- 2026-12-27 (changed ACs only): Findings applied: the DOCS-PLAIN-AC04
  amend says how `MOVES` maps an item to a home page and phrase; AC08 keeps
  the existing `pymdownx.highlight` and `superfences` and adds no other
  `pymdownx` extension; AC04 links the four install.md anchors; AC05 quotes
  the exact Secrets sentence; AC13 counts the whole Example section and
  rewrites the quickstart "three files" sentence; AC14 names each CI bullet
  link and relies on guide.md's existing team default; Purpose split.

## History

- 2026-12-27: Created, from the v0.34 docs review (README: stale
  "What's new", cut by merging into links, shorter quick start; site: home,
  menu, built-in features, callouts, output titles, tools table, edit
  link); owner picks 2026-12-27: trim the README by
  about half, site "follow others and standard", keep `USE_CASES.md`.
- 2026-12-27: Revised for the owner's answers: README about 1,000 words
  "if possible and covered properly" (cap 1,200, see Constraints; AC04
  quick start rewritten, AC05 pins listed, new AC13 example and how it
  works, new AC14 other sections and one link list, each cut fact with its
  docs home); `pymdownx.details` dropped from AC08; one spec kept.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-docs-site-tidy.md.
- 2026-12-29: DOCS-SITE-TIDY-AC07 amended: AC07: the Guide menu lists one page per task (build a feature, fix a bug, existing projects, review pull requests, project knowledge)
- 2026-12-29: DOCS-SITE-TIDY-AC06 amended: AC06 and the first requirement name the task tables of the home page and the README (review F6)
- 2026-12-29: The same amendment also changed DOCS-SITE-TIDY-AC05 (the README keeps the "What you can do" table) and the Constraints (the home page links the "Choose a task" pages).
- 2026-12-29: Done (full lane); change note changes/2026-12-29-docs-site-tidy.md.
