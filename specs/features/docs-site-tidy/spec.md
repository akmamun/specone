---
id: DOCS-SITE-TIDY
title: A shorter README and an easier docs site
status: draft
owner: akmamun
app: cli
code: [README.md, mkdocs.yml, docs/index.md, docs/quickstart.md, docs/install.md, docs/security.md, docs/commands.md, plugin/cli/tests/]
tests: []
depends_on: [DOCS-SITE, DOCS-SITE-MORE, DOCS-PLAIN, README-SECURITY, SECURITY-CLAIMS, OWNER-INPUT]
last_reviewed: 2026-12-27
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
block, and its 7-column tools table scrolls sideways on a phone. This
spec trims the README to at most 1,800 words by moving details to the
docs pages that own them. It makes the site follow the standard shape of
the uv and Material sites: what, install and first command on the home
page, a short menu that starts with "Get started", previous and next
links, search highlight, callout boxes, titled output blocks and an edit
link on every page. All of it uses MkDocs Material 9.8.2, already pinned.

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
  quick start, example and short sections that link the docs page with the
  details.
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
- **And** the Contents list, from the line after `**Contents:**` to the
  next blank line, is at most 3 source lines and links only headings that
  exist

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
  without `specone` on PATH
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

- **Given** `README.md` and `docs/install.md`
- **When** a test reads the "Any other agent" step 2 and the
  `## Why spec-driven` section
- **Then** step 2 keeps the `specone init --tools codex` block and says,
  in at most 2 sentences after it, that a plain `specone init` finds the
  agents and to follow the steps `specone init` prints, then commit what it
  created
- **And** `docs/install.md` holds the moved detail once: "Quick install",
  which already says that init finds the agents and adds its `AGENTS.md`
  section at the end, gains: check the detected stacks and test commands,
  fix warnings, run `specone stack detect --write --confirmed`, fill the
  TODO notes in `.specone/knowledge/`, commit what init created (skills
  folder included), and the absolute GitHub link to
  `plugin/cli/src/specone/templates/AGENTS.md`
- **And** `## Why spec-driven` keeps SMOKE-DOCS-AC04 as approved (right
  before `## How specone fits with other spec tools`, the `**Why:**` link,
  bullets naming its five points) and has at most 5 bullets

### DOCS-SITE-TIDY-AC05: The README is at most 1,800 words and keeps every pinned line

- **Given** `README.md`
- **When** a test counts its words as the DOCS-PLAIN word count does
  (`len(text.split())`, code blocks and tables included)
- **Then** it has at most 1,800 words (2,500 before)
- **And** these lines stay, with the meaning SECURITY-CLAIMS made exact:
  "Only you should approve." with the hook forms and "the pull request
  diff ... is the control"; the "Secrets stay out" bullet with "in the
  tools that have it", "keys, credentials and token files" and "not a
  sandbox"; "CLI refuses to mark a spec done without its proof" and "pull
  request diff shows a changed proof file"; no line says "Only you can
  approve.", "agents never open keys" or "a done guard the agent cannot
  skip"
- **And** the existing README pins outside the cut sections still pass
  (install lines, badges, Requirements, Supported AI tools, Upgrading and
  No AI tool bullets, Check every pull request, the docs site link)

### DOCS-SITE-TIDY-AC06: The site home page shows what, install and first command

- **Given** `docs/index.md`
- **When** a test reads it
- **Then** it has, in this order: one opening paragraph on what specone
  is; a link to `quickstart.md` as the first link after that paragraph; an
  install part with the one Claude Code plugin line, the same as in
  `docs/install.md` and the README, and one sentence that other agents
  install the CLI from `install.md` and run `specone init --tools <name>`;
  one sample `/specone:spec` line; then links to `install.md` and
  `commands.md`, and a separate paragraph that links the README on GitHub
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
  (`concepts.md`), Use cases (`USE_CASES.md`); Guide: Guide (`guide.md`),
  Spec format (`spec-format.md`); Reference: Commands (`commands.md`),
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
- **And** it sets `edit_uri: edit/main/docs/`, and
  `markdown_extensions` adds `admonition` and `pymdownx.details`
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

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by DOCS-SITE-TIDY`
  History line written by the build, with no AC text change (D0034):
  - DOCS-SITE-AC02 and DOCS-SITE-MORE-AC01: "the menu is, in this order:
    Home (`index.md`), Install (`install.md`), Get started ..." becomes
    AC07's menu; "`docs/index.md` links to every menu page" (and
    DOCS-SITE-AC02's "links to every other menu page") becomes: links
    Quick start, Install, Commands and the README (AC06); the sidebar
    lists the rest.
  - DOCS-SITE-MORE-AC02: "one fenced example output block whose first line
    is a comment naming a recorded file" becomes a block titled "CLI
    output" with the source in an HTML comment right before it (AC10).
  - DOCS-PLAIN-AC03: the plugin install line gains one named copy,
    `docs/index.md` (AC06), kept equal to `docs/install.md` by the test.
  - DOCS-PLAIN-AC04: "every heading, link target ... stays, or moves",
    "Every README heading stays, so its anchors keep working" and "these
    sections shrink to a short summary and a link" become: the headings
    AC01 and AC02 remove ("What's new in v<version>", "Optional settings",
    "Security and performance", "Privacy", "In your AI tool", "In a
    terminal and CI") are gone, each README link to them points to
    `#security-and-privacy` or is dropped, and each removal and move (AC01
    to AC04, and the index link list moving to the menu, AC06) is listed in
    `MOVES`; the "What's new" text has its home in `CHANGELOG.md`.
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
- `pymdownx.details` is turned on with `admonition`, as the owner picked;
  this spec adds no folded block.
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

## History

- 2026-12-27: Created, from the v0.34 docs review (README: stale
  "What's new", cut by merging into links, shorter quick start; site: home,
  menu, built-in features, callouts, output titles, tools table, edit
  link); owner picks 2026-12-27: trim the README by
  about half, site "follow others and standard", keep `USE_CASES.md`.
